"""Provider cost estimation and per-run budget enforcement.

Prices are USD per one million tokens, verified against the official OpenAI
pricing on 2026-07-19. The table lives here (not in workflow nodes) so cost
logic can move behind a gateway later without changing node contracts.
"""

from __future__ import annotations

from decimal import Decimal


class BudgetExceededError(RuntimeError):
    """Raised before a run would exceed its configured cost ceiling."""


# USD per 1M tokens: (input, cached_input, output).
_TEXT_PRICE_PER_MILLION: dict[str, tuple[Decimal, Decimal, Decimal]] = {
    "gpt-5.5": (Decimal("5.00"), Decimal("0.50"), Decimal("30.00")),
    "gpt-5.6-sol": (Decimal("5.00"), Decimal("0.50"), Decimal("30.00")),
}

# USD per 1M tokens: (text_input, image_input, image_output).
_IMAGE_PRICE_PER_MILLION: dict[str, tuple[Decimal, Decimal, Decimal]] = {
    "gpt-image-2": (Decimal("5.00"), Decimal("8.00"), Decimal("30.00")),
    "gpt-image-1.5": (Decimal("5.00"), Decimal("8.00"), Decimal("30.00")),
}

# Unknown models fall back to the most expensive known schedule so cost
# surprises fail safe rather than silently under-reporting.
_DEFAULT_TEXT_PRICE = _TEXT_PRICE_PER_MILLION["gpt-5.5"]
_DEFAULT_IMAGE_PRICE = _IMAGE_PRICE_PER_MILLION["gpt-image-2"]

_MILLION = Decimal("1000000")


def estimate_text_cost(
    model: str,
    *,
    input_tokens: int,
    cached_input_tokens: int = 0,
    output_tokens: int,
) -> Decimal:
    """Estimate the USD cost of a chat/responses call."""

    input_price, cached_price, output_price = _TEXT_PRICE_PER_MILLION.get(
        model, _DEFAULT_TEXT_PRICE
    )
    billable_input = max(input_tokens - cached_input_tokens, 0)
    return (
        Decimal(billable_input) * input_price
        + Decimal(cached_input_tokens) * cached_price
        + Decimal(output_tokens) * output_price
    ) / _MILLION


def estimate_image_edit_cost(
    model: str,
    *,
    text_input_tokens: int,
    image_input_tokens: int,
    image_output_tokens: int,
) -> Decimal:
    """Estimate the USD cost of an images.edit call."""

    text_price, image_in_price, image_out_price = _IMAGE_PRICE_PER_MILLION.get(
        model, _DEFAULT_IMAGE_PRICE
    )
    return (
        Decimal(text_input_tokens) * text_price
        + Decimal(image_input_tokens) * image_in_price
        + Decimal(image_output_tokens) * image_out_price
    ) / _MILLION


class CostTracker:
    """Accumulate per-run spend and stop before the ceiling is exceeded."""

    def __init__(self, limit_usd: Decimal):
        if limit_usd < 0:
            raise ValueError("cost limit cannot be negative")
        self.limit_usd = limit_usd
        self._spent = Decimal("0")

    @property
    def spent_usd(self) -> Decimal:
        return self._spent

    @property
    def remaining_usd(self) -> Decimal:
        return self.limit_usd - self._spent

    def charge(self, amount_usd: Decimal, *, description: str) -> Decimal:
        """Record spend, raising before the run crosses its ceiling."""

        if amount_usd < 0:
            raise ValueError("charge amount cannot be negative")
        if self._spent + amount_usd > self.limit_usd:
            raise BudgetExceededError(
                f"{description} would raise run cost to "
                f"{self._spent + amount_usd} USD, above the {self.limit_usd} USD ceiling"
            )
        self._spent += amount_usd
        return self._spent
