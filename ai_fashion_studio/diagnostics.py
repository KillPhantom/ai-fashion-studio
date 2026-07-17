"""Safe diagnostic information shared by tests and the ComfyUI node."""

from __future__ import annotations

from typing import Any

from . import __version__
from .config import Settings

COMFY_API_VERSION = "v0_0_2"


def build_diagnostics(settings: Settings | None = None) -> dict[str, Any]:
    active_settings = Settings.from_env() if settings is None else settings
    return {
        "project": "AI Fashion Studio",
        "package_version": __version__,
        "milestone": 0,
        "comfy_api_version": COMFY_API_VERSION,
        "configuration": active_settings.safe_summary(),
        "secrets_included": False,
        "status": "ready",
    }
