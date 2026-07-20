from ai_fashion_studio.config import Settings
from ai_fashion_studio.diagnostics import build_diagnostics


def test_diagnostics_are_safe_and_versioned() -> None:
    diagnostics = build_diagnostics(Settings.from_env({}))

    assert diagnostics["project"] == "AI Fashion Studio"
    assert diagnostics["milestone"] == 2
    assert diagnostics["comfy_api_version"] == "v0_0_2"
    assert diagnostics["openai_configured"] is False
    assert diagnostics["secrets_included"] is False
    assert diagnostics["status"] == "ready"


def test_diagnostics_do_not_include_environment_credentials(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-secret-value")
    monkeypatch.setenv("FASHN_API_KEY", "fashn-secret-value")

    rendered = str(build_diagnostics())

    assert "openai-secret-value" not in rendered
    assert "fashn-secret-value" not in rendered
