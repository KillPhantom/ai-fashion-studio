"""Paid OpenAI smoke test. Skipped unless explicitly gated on.

Run with:

    AIFS_ENABLE_PAID_TESTS=1 OPENAI_API_KEY=sk-... \\
        python -m pytest tests/paid -m paid

This test spends real credits (bounded well under $1) and requires network
access. It never runs in the default suite.
"""

from __future__ import annotations

from decimal import Decimal
import os

import pytest

_ENABLED = os.environ.get("AIFS_ENABLE_PAID_TESTS") == "1"
_HAS_KEY = bool(os.environ.get("OPENAI_API_KEY", "").strip())
_PAID_BUDGET_USD = Decimal("1.00")

pytestmark = [
    pytest.mark.paid,
    pytest.mark.skipif(
        not (_ENABLED and _HAS_KEY),
        reason="paid tests require AIFS_ENABLE_PAID_TESTS=1 and OPENAI_API_KEY",
    ),
]


def _product_image():
    torch = pytest.importorskip("torch")
    # Deterministic dark garment-like block on a neutral background.
    image = torch.full((1, 512, 512, 3), 0.82)
    image[0, 128:384, 160:352, :] = 0.08
    return image


def test_openai_analysis_smoke() -> None:
    from ai_fashion_studio.config import Settings
    from ai_fashion_studio.models import AssetRef, ProductAssetBundle
    from ai_fashion_studio.providers.openai import OpenAIProvider

    provider = OpenAIProvider(Settings.from_env())
    bundle = ProductAssetBundle(
        run_id="paid-smoke",
        product_name="Black cropped jacket",
        product_description="Black cropped jacket with long sleeves and six buttons.",
        front=AssetRef("paid-smoke-front", "product_front", "0" * 64),
        model_reference=AssetRef("paid-smoke-model", "model_reference", "1" * 64),
    )

    specification = provider.analyze(bundle, _product_image())

    assert specification.analyzer.startswith("openai:")
    assert specification.category
    assert specification.must_preserve
    assert provider.spent_usd < _PAID_BUDGET_USD


def test_openai_scene_edit_smoke() -> None:
    from ai_fashion_studio.config import Settings
    from ai_fashion_studio.models import ProductSpecification, RankingResult
    from ai_fashion_studio.providers.openai import OpenAIProvider

    provider = OpenAIProvider(Settings.from_env())
    specification = ProductSpecification(
        category="jacket",
        primary_color="black",
        fit="cropped",
        sleeve="long",
        must_preserve=("solid black garment color", "six front buttons"),
        forbidden_changes=("do not change the product color",),
    )
    ranking = RankingResult(
        run_id="paid-smoke",
        selected_candidate_id="paid-smoke-candidate-1",
        selected_index=0,
        selected_score=90.0,
        ordered_candidate_ids=("paid-smoke-candidate-1",),
    )

    edited, record = provider.edit_scene(
        _product_image(),
        instruction="Place the garment on a neutral light grey studio backdrop.",
        specification=specification,
        ranking=ranking,
    )

    assert edited.shape[0] == 1 and edited.shape[-1] == 3
    assert record.model == Settings.from_env().openai_edit_model
    assert provider.spent_usd < _PAID_BUDGET_USD
