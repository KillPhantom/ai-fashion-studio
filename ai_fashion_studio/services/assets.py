"""Local asset hashing and safe manifest storage."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any


def tensor_sha256(image: Any) -> str:
    array = image.detach().cpu().contiguous().numpy()
    return hashlib.sha256(array.tobytes()).hexdigest()


def validate_run_id(run_id: str) -> str:
    normalized = run_id.strip()
    if not normalized or len(normalized) > 80:
        raise ValueError("run_id must contain 1 to 80 characters")
    if any(character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for character in normalized):
        raise ValueError("run_id may contain only letters, numbers, hyphens, and underscores")
    return normalized


class LocalAssetStore:
    def __init__(self, root: Path):
        self.root = root.expanduser()

    def run_directory(self, run_id: str) -> Path:
        safe_run_id = validate_run_id(run_id)
        return self.root / safe_run_id

    def prepare(self, run_id: str) -> Path:
        run_directory = self.run_directory(run_id)
        (run_directory / "inputs").mkdir(parents=True, exist_ok=True)
        (run_directory / "candidates").mkdir(parents=True, exist_ok=True)
        (run_directory / "final").mkdir(parents=True, exist_ok=True)
        return run_directory

    def write_json_atomic(
        self, run_id: str, filename: str, payload: dict[str, Any]
    ) -> Path:
        run_directory = self.prepare(run_id)
        destination = run_directory / filename
        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{filename}.", suffix=".tmp", dir=run_directory
        )
        try:
            with os.fdopen(file_descriptor, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(temporary_name, destination)
        except BaseException:
            Path(temporary_name).unlink(missing_ok=True)
            raise
        return destination
