from decimal import Decimal
from pathlib import Path

import pytest

from ai_fashion_studio.config import ConfigurationError, Settings


def test_defaults_are_bounded_and_non_secret() -> None:
    settings = Settings.from_env({})

    assert settings.provider_mode == "diagnostic"
    assert settings.output_root == Path("output/ai-fashion-studio")
    assert settings.max_candidates == 4
    assert settings.max_run_cost_usd == Decimal("10.00")
    assert settings.openai_analysis_model == "gpt-5.5"
    assert settings.openai_edit_model == "gpt-image-2"
    assert settings.openai_timeout_seconds == 300
    assert settings.openai_max_retries == 3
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


@pytest.mark.parametrize(
    "environment",
    [
        {"AIFS_OPENAI_ANALYSIS_MODEL": " "},
        {"AIFS_OPENAI_EDIT_MODEL": 'bad "model"'},
        {"AIFS_OPENAI_TIMEOUT_SECONDS": "1"},
        {"AIFS_OPENAI_TIMEOUT_SECONDS": "9999"},
        {"AIFS_OPENAI_MAX_RETRIES": "-1"},
    ],
)
def test_openai_settings_reject_invalid_values(environment: dict[str, str]) -> None:
    with pytest.raises(ConfigurationError):
        Settings.from_env(environment)


def test_openai_models_are_overridable() -> None:
    settings = Settings.from_env(
        {
            "AIFS_OPENAI_ANALYSIS_MODEL": "gpt-5.5-2026-04-23",
            "AIFS_OPENAI_EDIT_MODEL": "gpt-image-2",
            "AIFS_OPENAI_TIMEOUT_SECONDS": "60",
            "AIFS_OPENAI_MAX_RETRIES": "5",
        }
    )

    assert settings.openai_analysis_model == "gpt-5.5-2026-04-23"
    assert settings.openai_timeout_seconds == 60
    assert settings.openai_max_retries == 5
