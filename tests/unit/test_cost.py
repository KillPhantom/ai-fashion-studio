from decimal import Decimal

import pytest

from ai_fashion_studio.services.cost import (
    BudgetExceededError,
    CostTracker,
    estimate_image_edit_cost,
    estimate_text_cost,
)


def test_text_cost_uses_verified_gpt55_pricing() -> None:
    cost = estimate_text_cost(
        "gpt-5.5", input_tokens=1_000_000, output_tokens=0
    )
    assert cost == Decimal("5.00")

    cost = estimate_text_cost(
        "gpt-5.5",
        input_tokens=1_000_000,
        cached_input_tokens=1_000_000,
        output_tokens=100_000,
    )
    # Cached input bills at $0.50/M; 100K output at $30/M adds $3.00.
    assert cost == Decimal("3.50")


def test_unknown_models_use_the_conservative_schedule() -> None:
    unknown = estimate_text_cost(
        "future-model", input_tokens=1_000_000, output_tokens=1_000_000
    )
    known = estimate_text_cost(
        "gpt-5.5", input_tokens=1_000_000, output_tokens=1_000_000
    )
    assert unknown == known


def test_image_edit_cost_uses_gpt_image2_pricing() -> None:
    cost = estimate_image_edit_cost(
        "gpt-image-2",
        text_input_tokens=0,
        image_input_tokens=1_000_000,
        image_output_tokens=1_000_000,
    )
    assert cost == Decimal("38.00")


def test_cost_tracker_charges_and_blocks_overrun() -> None:
    tracker = CostTracker(Decimal("1.00"))
    tracker.charge(Decimal("0.75"), description="analysis")
    assert tracker.spent_usd == Decimal("0.75")
    assert tracker.remaining_usd == Decimal("0.25")

    with pytest.raises(BudgetExceededError):
        tracker.charge(Decimal("0.50"), description="edit")
    assert tracker.spent_usd == Decimal("0.75")


def test_cost_tracker_rejects_negative_values() -> None:
    with pytest.raises(ValueError):
        CostTracker(Decimal("-1"))
    tracker = CostTracker(Decimal("1.00"))
    with pytest.raises(ValueError):
        tracker.charge(Decimal("-0.01"), description="refund")
