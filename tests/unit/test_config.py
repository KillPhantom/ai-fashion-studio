from decimal import Decimal
from pathlib import Path

import pytest

from ai_fashion_studio.config import ConfigurationError, Settings


def test_defaults_are_bounded_and_non_secret() -> None:
    settings = Settings.from_env({})

    assert settings.provider_mode == "diagnostic"
    assert settings.output_root == Path("output/ai-fashion-studio")
    assert settings.max_candidates == 4
    assert settings.max_run_cost_usd == Decimal("5.00")
    assert "api_key" not in settings.safe_summary()


def test_environment_values_are_normalized() -> None:
    settings = Settings.from_env(
        {
            "AIFS_PROVIDER_MODE": " MOCK ",
            "AIFS_OUTPUT_ROOT": "/tmp/afs-output",
            "AIFS_MAX_CANDIDATES": "3",
            "AIFS_MAX_RUN_COST_USD": "2.50",
            "AIFS_LOG_LEVEL": "warning",
            "OPENAI_API_KEY": "must-not-appear",
        }
    )

    assert settings.provider_mode == "mock"
    assert settings.max_candidates == 3
    assert settings.log_level == "WARNING"
    assert "must-not-appear" not in repr(settings)
    assert "must-not-appear" not in str(settings.safe_summary())


@pytest.mark.parametrize("value", ["0", "5", "not-a-number"])
def test_candidate_limit_rejects_invalid_values(value: str) -> None:
    with pytest.raises(ConfigurationError):
        Settings.from_env({"AIFS_MAX_CANDIDATES": value})


def test_invalid_provider_mode_is_rejected() -> None:
    with pytest.raises(ConfigurationError):
        Settings.from_env({"AIFS_PROVIDER_MODE": "unknown"})
