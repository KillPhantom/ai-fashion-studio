"""OpenAI adapter for product analysis, candidate QA, and scene editing.

All OpenAI request and response shapes stay inside this module. Nodes only
see normalized contracts; tests inject a fake client so no unit test ever
touches the network or spends credits.

Models (verified against the official catalog on 2026-07-19):
- Analysis and QA: ``gpt-5.5`` with structured outputs (JSON schema).
- Scene edit: ``gpt-image-2`` through ``images.edit``.

The API key is read from the process environment at construction time and is
never stored on settings, logged, or serialized into workflows or manifests.
"""

from __future__ import annotations

import base64
from decimal import Decimal
import json
import os
import time
from typing import Any, Mapping

from ..config import ConfigurationError, Settings
from ..models import (
    CandidateSet,
    EvaluationSet,
    ImageEvaluation,
    ProductAssetBundle,
    ProductSpecification,
    RankingResult,
    SceneEditRecord,
)
from ..services.cost import (
    CostTracker,
    estimate_image_edit_cost,
    estimate_text_cost,
)
from ..services.media import png_bytes_to_tensor, tensor_to_png_bytes
from ..services.retry import call_with_retries
from .registry import ProviderRegistry

PRODUCT_SPEC_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string"},
        "primary_color": {"type": "string"},
        "fit": {"type": "string"},
        "sleeve": {"type": "string"},
        "must_preserve": {"type": "array", "items": {"type": "string"}},
        "forbidden_changes": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "category",
        "primary_color",
        "fit",
        "sleeve",
        "must_preserve",
        "forbidden_changes",
    ],
    "additionalProperties": False,
}

IMAGE_EVALUATION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "garment_fidelity": {"type": "number"},
        "anatomy_quality": {"type": "number"},
        "model_identity": {"type": "number"},
        "aesthetic_quality": {"type": "number"},
        "technical_image_quality": {"type": "number"},
        "issues": {"type": "array", "items": {"type": "string"}},
        "decision": {"type": "string", "enum": ["pass", "manual_review", "reject"]},
    },
    "required": [
        "garment_fidelity",
        "anatomy_quality",
        "model_identity",
        "aesthetic_quality",
        "technical_image_quality",
        "issues",
        "decision",
    ],
    "additionalProperties": False,
}

_ANALYSIS_PROMPT = """You are a fashion product analyst. Examine the product image and the
supplied product text, then describe the garment for a virtual try-on
pipeline. Fill every field of the schema:
- category: garment type (e.g. jacket, dress, shirt, pants, skirt, top).
- primary_color: dominant garment color.
- fit: silhouette (e.g. cropped, oversized, slim, relaxed, fitted).
- sleeve: sleeve length (long, short, sleeveless, or unspecified).
- must_preserve: concrete visual details try-on must keep (color, logos,
  buttons, patterns, closures, trims). Be specific and countable.
- forbidden_changes: things try-on must never alter (e.g. do not mirror
  logos or text, do not change the product color).
Product name: {name}
Product description: {description}"""

_EVALUATION_PROMPT = """You are a garment-fidelity QA judge for virtual try-on. Score the
candidate on-model image against the product specification. Product fidelity
matters more than creative quality. Scores are 0-100:
- garment_fidelity: how exactly the rendered garment matches the product
  (color, logos, closures, structure). Deduct for every violated
  must_preserve item or forbidden change.
- anatomy_quality: body, hands, and pose plausibility.
- model_identity: how well the model's identity is preserved.
- aesthetic_quality: lighting, composition, styling.
- technical_image_quality: sharpness, artifacts, resolution.
List concrete issues found; empty list if none. Decision is pass only when
garment fidelity is high and no must_preserve item is violated.

Product specification:
{specification}"""


def _format_usd(amount: Decimal) -> str:
    return str(amount.quantize(Decimal("0.0001")))


def _clamp_score(value: Any) -> float:
    return max(0.0, min(100.0, float(value)))


def _string_tuple(value: Any) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(item) for item in value)


def _cached_input_tokens(usage: Any) -> int:
    details = getattr(usage, "input_tokens_details", None)
    return int(getattr(details, "cached_tokens", 0) or 0)


class OpenAIProvider:
    """Product analysis, image QA, and scene editing through OpenAI."""

    name = "openai"

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: Any = None,
        cost_tracker: CostTracker | None = None,
        environment: Mapping[str, str] | None = None,
    ):
        self.settings = settings if settings is not None else Settings.from_env()
        env = os.environ if environment is None else environment
        api_key = env.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise ConfigurationError(
                "OPENAI_API_KEY is required for the openai provider; "
                "set it in the ComfyUI process environment"
            )
        if client is None:
            from openai import OpenAI

            client = OpenAI(
                api_key=api_key,
                timeout=self.settings.openai_timeout_seconds,
                max_retries=0,
            )
        self._client = client
        self._cost_tracker = cost_tracker or CostTracker(
            self.settings.max_run_cost_usd
        )

    @property
    def analysis_model(self) -> str:
        return self.settings.openai_analysis_model

    @property
    def edit_model(self) -> str:
        return self.settings.openai_edit_model

    @property
    def spent_usd(self) -> Decimal:
        return self._cost_tracker.spent_usd

    def _call(self, operation: Any, description: str) -> Any:
        return call_with_retries(
            operation,
            max_retries=self.settings.openai_max_retries,
        )

    def _create_structured_response(
        self, *, prompt: str, image: Any, schema_name: str, schema: dict[str, Any]
    ) -> tuple[dict[str, Any], Decimal]:
        image_url = "data:image/png;base64," + base64.b64encode(
            tensor_to_png_bytes(image)
        ).decode("ascii")

        def operation() -> Any:
            return self._client.responses.create(
                model=self.analysis_model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {"type": "input_image", "image_url": image_url},
                        ],
                    }
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": schema_name,
                        "schema": schema,
                        "strict": True,
                    }
                },
            )

        response = self._call(operation, schema_name)
        usage = response.usage
        cost = estimate_text_cost(
            self.analysis_model,
            input_tokens=int(getattr(usage, "input_tokens", 0) or 0),
            cached_input_tokens=_cached_input_tokens(usage),
            output_tokens=int(getattr(usage, "output_tokens", 0) or 0),
        )
        self._cost_tracker.charge(cost, description=f"openai {schema_name}")
        return json.loads(response.output_text), cost

    def analyze(
        self, bundle: ProductAssetBundle, product_image: Any = None
    ) -> ProductSpecification:
        if product_image is None:
            raise ValueError("openai analysis requires the product image tensor")
        prompt = _ANALYSIS_PROMPT.format(
            name=bundle.product_name, description=bundle.product_description
        )
        payload, cost = self._create_structured_response(
            prompt=prompt,
            image=product_image,
            schema_name="product_specification",
            schema=PRODUCT_SPEC_SCHEMA,
        )
        return ProductSpecification(
            category=str(payload.get("category", "garment")),
            primary_color=str(payload.get("primary_color", "unspecified")),
            fit=str(payload.get("fit", "unspecified")),
            sleeve=str(payload.get("sleeve", "unspecified")),
            must_preserve=_string_tuple(payload.get("must_preserve")),
            forbidden_changes=_string_tuple(payload.get("forbidden_changes")),
            analyzer=f"openai:{self.analysis_model}",
            estimated_cost_usd=_format_usd(cost),
        )

    def evaluate_candidates(
        self,
        candidates: Any,
        candidate_set: CandidateSet,
        specification: ProductSpecification | None = None,
    ) -> EvaluationSet:
        if specification is None:
            raise ValueError("openai evaluation requires the product specification")
        specification_json = json.dumps(specification.to_dict(), indent=2)
        prompt = _EVALUATION_PROMPT.format(specification=specification_json)
        evaluations = []
        total_cost = Decimal("0")
        for record in candidate_set.candidates:
            frame = candidates[record.index : record.index + 1]
            payload, cost = self._create_structured_response(
                prompt=prompt,
                image=frame,
                schema_name="image_evaluation",
                schema=IMAGE_EVALUATION_SCHEMA,
            )
            total_cost += cost
            evaluations.append(
                ImageEvaluation(
                    candidate_id=record.candidate_id,
                    garment_fidelity=_clamp_score(payload["garment_fidelity"]),
                    anatomy_quality=_clamp_score(payload["anatomy_quality"]),
                    model_identity=_clamp_score(payload["model_identity"]),
                    aesthetic_quality=_clamp_score(payload["aesthetic_quality"]),
                    technical_image_quality=_clamp_score(
                        payload["technical_image_quality"]
                    ),
                    issues=_string_tuple(payload.get("issues")),
                    decision=str(payload.get("decision", "manual_review")),
                )
            )
        return EvaluationSet(
            candidate_set.run_id,
            tuple(evaluations),
            evaluator=f"openai:{self.analysis_model}",
            estimated_cost_usd=_format_usd(total_cost),
        )

    def edit_scene(
        self,
        image: Any,
        *,
        instruction: str,
        specification: ProductSpecification,
        ranking: RankingResult,
    ) -> tuple[Any, SceneEditRecord]:
        cleaned_instruction = instruction.strip()
        if not cleaned_instruction:
            raise ValueError("scene edit instruction cannot be empty")
        guardrails = (
            f"{cleaned_instruction}\n\nGarment constraints that must remain "
            "true after the edit:\n- "
            + "\n- ".join(specification.must_preserve)
            + "\n- "
            + "\n- ".join(specification.forbidden_changes)
        )
        image_bytes = tensor_to_png_bytes(image)
        started = time.perf_counter()

        def operation() -> Any:
            return self._client.images.edit(
                model=self.edit_model,
                image=[("product.png", image_bytes, "image/png")],
                prompt=guardrails,
                size="1024x1024",
                quality="high",
            )

        result = self._call(operation, "scene_edit")
        latency_ms = round((time.perf_counter() - started) * 1000)
        usage = getattr(result, "usage", None)
        input_details = getattr(usage, "input_tokens_details", None)
        cost = estimate_image_edit_cost(
            self.edit_model,
            text_input_tokens=int(getattr(input_details, "text_tokens", 0) or 0),
            image_input_tokens=int(getattr(input_details, "image_tokens", 0) or 0),
            image_output_tokens=int(getattr(usage, "output_tokens", 0) or 0),
        )
        self._cost_tracker.charge(cost, description="openai scene_edit")
        encoded = result.data[0].b64_json
        edited_tensor = png_bytes_to_tensor(base64.b64decode(encoded))
        record = SceneEditRecord(
            edit_id=f"{ranking.run_id}-scene-edit-1",
            run_id=ranking.run_id,
            source_candidate_id=ranking.selected_candidate_id,
            provider=self.name,
            model=self.edit_model,
            instruction=cleaned_instruction,
            latency_ms=latency_ms,
            estimated_cost_usd=_format_usd(cost),
        )
        return edited_tensor, record


ProviderRegistry.register("openai", OpenAIProvider)
