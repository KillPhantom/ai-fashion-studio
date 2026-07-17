import json

import pytest

from ai_fashion_studio.services.assets import LocalAssetStore, validate_run_id


@pytest.mark.parametrize("value", ["../escape", "slash/value", "", "space value"])
def test_run_id_rejects_unsafe_paths(value: str) -> None:
    with pytest.raises(ValueError):
        validate_run_id(value)


def test_manifest_write_is_atomic_and_valid_json(tmp_path) -> None:
    store = LocalAssetStore(tmp_path)

    destination = store.write_json_atomic("run-1", "manifest.json", {"status": "completed"})

    assert destination == tmp_path / "run-1" / "manifest.json"
    assert json.loads(destination.read_text()) == {"status": "completed"}
    assert not list(destination.parent.glob("*.tmp"))
