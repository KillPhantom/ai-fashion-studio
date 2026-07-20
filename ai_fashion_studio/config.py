"""Environment-only configuration for AI Fashion Studio."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
from typing import Mapping


class ConfigurationError(ValueError):
    """Raised when an AI Fashion Studio setting is invalid."""


def _read_int(
    environment: Mapping[str, str],
    name: str,
    default: int,
    *,
    minimum: int,
    maximum: int,
) -> int:
    raw_value = environment.get(name, str(default))
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value


def _read_decimal(
    environment: Mapping[str, str],
    name: str,
    default: Decimal,
    *,
    minimum: Decimal,
    maximum: Decimal,
) -> Decimal:
    raw_value = environment.get(name, str(default))
    try:
        value = Decimal(raw_value)
    except InvalidOperation as exc:
        raise ConfigurationError(f"{name} must be a decimal number") from exc
    if not minimum <= value <= maximum:
        raise ConfigurationError(f"{name} must be between {minimum} and {maximum}")
    return value


def _read_model(environment: Mapping[str, str], name: str, default: str) -> str:
    value = environment.get(name, default).strip()
    if not value:
        raise ConfigurationError(f"{name} cannot be empty")
    if any(character in value for character in " \t\n\r\"'"):
        raise ConfigurationError(f"{name} contains invalid characters")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    """Validated non-secret runtime configuration.

    Provider credentials are intentionally not fields on this object. Concrete
    provider adapters will request only their own credential from the process
    environment when that provider is enabled.
    """

    provider_mode: str = "diagnostic"
    output_root: Path = Path("output/ai-fashion-studio")
    max_candidates: int = 4
    max_run_cost_usd: Decimal = Decimal("10.00")
    log_level: str = "INFO"
    openai_analysis_model: str = "gpt-5.5"
    openai_edit_model: str = "gpt-image-2"
    openai_timeout_seconds: int = 300
    openai_max_retries: int = 3

    @classmethod
    def from_env(cls, environment: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if environment is None else environment
        provider_mode = env.get("AIFS_PROVIDER_MODE", "diagnostic").strip().lower()
        if provider_mode not in {"diagnostic", "mock", "live"}:
            raise ConfigurationError(
                "AIFS_PROVIDER_MODE must be diagnostic, mock, or live"
            )

        output_root_value = env.get(
            "AIFS_OUTPUT_ROOT", "output/ai-fashion-studio"
        ).strip()
        if not output_root_value:
            raise ConfigurationError("AIFS_OUTPUT_ROOT cannot be empty")

        log_level = env.get("AIFS_LOG_LEVEL", "INFO").strip().upper()
        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ConfigurationError("AIFS_LOG_LEVEL is not a supported log level")

        return cls(
            provider_mode=provider_mode,
            output_root=Path(output_root_value),
            max_candidates=_read_int(
                env,
                "AIFS_MAX_CANDIDATES",
                4,
                minimum=1,
                maximum=4,
            ),
            max_run_cost_usd=_read_decimal(
                env,
                "AIFS_MAX_RUN_COST_USD",
                Decimal("10.00"),
                minimum=Decimal("0"),
                maximum=Decimal("1000"),
            ),
            log_level=log_level,
            openai_analysis_model=_read_model(
                env, "AIFS_OPENAI_ANALYSIS_MODEL", "gpt-5.5"
            ),
            openai_edit_model=_read_model(
                env, "AIFS_OPENAI_EDIT_MODEL", "gpt-image-2"
            ),
            openai_timeout_seconds=_read_int(
                env,
                "AIFS_OPENAI_TIMEOUT_SECONDS",
                300,
                minimum=5,
                maximum=600,
            ),
            openai_max_retries=_read_int(
                env,
                "AIFS_OPENAI_MAX_RETRIES",
                3,
                minimum=0,
                maximum=10,
            ),
        )

    def safe_summary(self) -> dict[str, object]:
        """Return diagnostics that are safe to display or serialize."""

        return {
            "provider_mode": self.provider_mode,
            "output_root": str(self.output_root),
            "max_candidates": self.max_candidates,
            "max_run_cost_usd": str(self.max_run_cost_usd),
            "log_level": self.log_level,
            "openai_analysis_model": self.openai_analysis_model,
            "openai_edit_model": self.openai_edit_model,
            "openai_timeout_seconds": self.openai_timeout_seconds,
            "openai_max_retries": self.openai_max_retries,
        }
