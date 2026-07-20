"""OpenAI adapter tests using an injected fake client; no network, no credits.

Tensors are replaced by a small numpy-backed shim so these tests run in the
plain unit environment (numpy + PIL, no torch, no ComfyUI), matching the
project testing policy.
"""

from __future__ import annotations

import base64
import io as stdlib_io
import json
from decimal import Decimal
from types import SimpleNamespace

import numpy as np
import pytest

from ai_fashion_studio.config import ConfigurationError, Settings
from ai_fashion_studio.models import (
    AssetRef,
    CandidateRecord,
    CandidateSet,
    ProductAssetBundle,
    ProductSpecification,
    RankingResult,
)
from ai_fashion_studio.providers.openai import OpenAIProvider
from ai_fashion_studio.services.cost import BudgetExceededError, CostTracker


class FakeTensor:
    """Minimal stand-in for the tensor API the adapter relies on."""

    def __init__(self, array):
        self._array = np.asarray(array, dtype=np.float32)

    def __getitem__(self, item):
        return FakeTensor(self._array[item])

    @property
    def shape(self):
        return self._array.shape

    def detach(self):
        return self

    def cpu(self):
        return self

    def clamp(self, low, high):
        return FakeTensor(np.clip(self._array, low, high))

    def numpy(self):
        return self._array


def _image(batch=1, height=64, width=64):
    return FakeTensor(np.zeros((batch, height, width, 3), dtype=np.float32))


def _usage(input_tokens=1000, cached=100, output_tokens=200):
    return SimpleNamespace(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        input_tokens_details=SimpleNamespace(cached_tokens=cached),
    )


class FakeResponses:
    def __init__(self, payloads):
        self._payloads = list(payloads)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        payload = self._payloads.pop(0)
        if isinstance(payload, Exception):
            raise payload
        return SimpleNamespace(output_text=json.dumps(payload), usage=_usage())


class FakeImages:
    def __init__(self, png_bytes):
        self.calls = []
        self._png_bytes = png_bytes

    def edit(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(
            output_tokens=1200,
            input_tokens_details=SimpleNamespace(text_tokens=150, image_tokens=900),
        )
        data = [SimpleNamespace(b64_json=base64.b64encode(self._png_bytes).decode())]
        return SimpleNamespace(data=data, usage=usage)


class FakeClient:
    def __init__(self, payloads, png_bytes=b""):
        self.responses = FakeResponses(payloads)
        self.images = FakeImages(png_bytes)


def _settings(**overrides) -> Settings:
    return Settings.from_env(overrides)


def _bundle() -> ProductAssetBundle:
    return ProductAssetBundle(
        run_id="test-run",
        product_name="Black cropped jacket",
        product_description="Black cropped jacket, six buttons, left chest logo.",
        front=AssetRef("a1", "product_front", "0" * 64),
        model_reference=AssetRef("a2", "model_reference", "1" * 64),
    )


def _specification() -> ProductSpecification:
    return ProductSpecification(
        category="jacket",
        primary_color="black",
        fit="cropped",
        sleeve="long",
        must_preserve=("black primary color", "6 buttons", "logo placement"),
        forbidden_changes=("do not change the product color",),
    )


def _candidate_set() -> CandidateSet:
    return CandidateSet(
        "test-run",
        (
            CandidateRecord("test-run-candidate-1", "mock", "m", 42, 0),
            CandidateRecord("test-run-candidate-2", "mock", "m", 43, 1),
        ),
    )


def _ranking() -> RankingResult:
    return RankingResult(
        run_id="test-run",
        selected_candidate_id="test-run-candidate-1",
        selected_index=0,
        selected_score=88.0,
        ordered_candidate_ids=("test-run-candidate-1", "test-run-candidate-2"),
    )


_SPEC_PAYLOAD = {
    "category": "jacket",
    "primary_color": "black",
    "fit": "cropped",
    "sleeve": "long",
    "must_preserve": ["black primary color", "6 buttons"],
    "forbidden_changes": ["do not mirror logos or text"],
}

_EVALUATION_PAYLOAD = {
    "garment_fidelity": 91,
    "anatomy_quality": 88,
    "model_identity": 90,
    "aesthetic_quality": 84,
    "technical_image_quality": 92,
    "issues": [],
    "decision": "pass",
}


def test_missing_api_key_fails_before_any_call() -> None:
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        OpenAIProvider(_settings(), environment={})


def test_analyze_returns_structured_specification() -> None:
    client = FakeClient([_SPEC_PAYLOAD])
    provider = OpenAIProvider(
        _settings(), client=client, environment={"OPENAI_API_KEY": "sk-test"}
    )

    specification = provider.analyze(_bundle(), _image())

    assert specification.category == "jacket"
    assert specification.must_preserve == ("black primary color", "6 buttons")
    assert specification.analyzer == "openai:gpt-5.5"
    assert Decimal(specification.estimated_cost_usd) > 0

    call = client.responses.calls[0]
    assert call["model"] == "gpt-5.5"
    assert call["text"]["format"]["type"] == "json_schema"
    content = call["input"][0]["content"]
    assert content[1]["type"] == "input_image"
    assert content[1]["image_url"].startswith("data:image/png;base64,")
    assert "Black cropped jacket" in content[0]["text"]


def test_analyze_requires_product_image() -> None:
    provider = OpenAIProvider(
        _settings(), client=FakeClient([]), environment={"OPENAI_API_KEY": "sk-test"}
    )
    with pytest.raises(ValueError, match="product image"):
        provider.analyze(_bundle())


def test_evaluate_scores_each_candidate_against_specification() -> None:
    client = FakeClient(
        [
            _EVALUATION_PAYLOAD,
            dict(
                _EVALUATION_PAYLOAD,
                garment_fidelity=70,
                decision="manual_review",
                issues=["missing button"],
            ),
        ]
    )
    provider = OpenAIProvider(
        _settings(), client=client, environment={"OPENAI_API_KEY": "sk-test"}
    )

    evaluations = provider.evaluate_candidates(
        _image(batch=2), _candidate_set(), _specification()
    )

    assert len(evaluations.evaluations) == 2
    assert evaluations.evaluations[0].decision == "pass"
    assert evaluations.evaluations[1].garment_fidelity == 70.0
    assert evaluations.evaluations[1].issues == ("missing button",)
    assert evaluations.evaluator == "openai:gpt-5.5"
    assert len(client.responses.calls) == 2
    prompt = client.responses.calls[0]["input"][0]["content"][0]["text"]
    assert "black primary color" in prompt


def test_evaluate_clamps_out_of_range_scores() -> None:
    payload = dict(_EVALUATION_PAYLOAD, garment_fidelity=140, anatomy_quality=-5)
    client = FakeClient([payload])
    provider = OpenAIProvider(
        _settings(), client=client, environment={"OPENAI_API_KEY": "sk-test"}
    )
    single = CandidateSet("test-run", (_candidate_set().candidates[0],))

    evaluations = provider.evaluate_candidates(
        _image(), single, _specification()
    )

    assert evaluations.evaluations[0].garment_fidelity == 100.0
    assert evaluations.evaluations[0].anatomy_quality == 0.0


def test_evaluate_requires_specification() -> None:
    provider = OpenAIProvider(
        _settings(), client=FakeClient([]), environment={"OPENAI_API_KEY": "sk-test"}
    )
    with pytest.raises(ValueError, match="specification"):
        provider.evaluate_candidates(_image(), _candidate_set())


def test_scene_edit_applies_guardrails_and_returns_tensor(monkeypatch) -> None:
    from ai_fashion_studio.services.media import tensor_to_png_bytes

    def fake_png_to_tensor(payload):
        from PIL import Image

        array = np.asarray(Image.open(stdlib_io.BytesIO(payload)).convert("RGB"))
        return FakeTensor(array[np.newaxis] / 255.0)

    monkeypatch.setattr(
        "ai_fashion_studio.providers.openai.png_bytes_to_tensor", fake_png_to_tensor
    )
    png = tensor_to_png_bytes(_image())
    client = FakeClient([], png_bytes=png)
    provider = OpenAIProvider(
        _settings(), client=client, environment={"OPENAI_API_KEY": "sk-test"}
    )

    edited, record = provider.edit_scene(
        _image(),
        instruction="Place the model in a sunlit studio.",
        specification=_specification(),
        ranking=_ranking(),
    )

    assert edited.shape == (1, 64, 64, 3)
    assert record.provider == "openai"
    assert record.model == "gpt-image-2"
    assert record.source_candidate_id == "test-run-candidate-1"
    assert Decimal(record.estimated_cost_usd) > 0

    call = client.images.calls[0]
    assert call["model"] == "gpt-image-2"
    assert "sunlit studio" in call["prompt"]
    assert "6 buttons" in call["prompt"]
    assert "do not change the product color" in call["prompt"]


def test_scene_edit_rejects_empty_instruction() -> None:
    provider = OpenAIProvider(
        _settings(), client=FakeClient([]), environment={"OPENAI_API_KEY": "sk-test"}
    )
    with pytest.raises(ValueError, match="instruction"):
        provider.edit_scene(
            _image(),
            instruction="   ",
            specification=_specification(),
            ranking=_ranking(),
        )


def test_budget_ceiling_stops_further_calls() -> None:
    client = FakeClient([_SPEC_PAYLOAD])
    provider = OpenAIProvider(
        _settings(),
        client=client,
        cost_tracker=CostTracker(Decimal("0.0001")),
        environment={"OPENAI_API_KEY": "sk-test"},
    )

    with pytest.raises(BudgetExceededError):
        provider.analyze(_bundle(), _image())


def test_transient_errors_are_retried(monkeypatch) -> None:
    class FakeRateLimit(Exception):
        status_code = 429

    from ai_fashion_studio.services.retry import call_with_retries

    monkeypatch.setattr(
        "ai_fashion_studio.providers.openai.call_with_retries",
        lambda operation, **kwargs: call_with_retries(
            operation, sleep=lambda _: None, **kwargs
        ),
    )
    client = FakeClient([FakeRateLimit("slow down"), _SPEC_PAYLOAD])
    provider = OpenAIProvider(
        _settings(AIFS_OPENAI_MAX_RETRIES="2"),
        client=client,
        environment={"OPENAI_API_KEY": "sk-test"},
    )

    specification = provider.analyze(_bundle(), _image())

    assert specification.category == "jacket"
    assert len(client.responses.calls) == 2
