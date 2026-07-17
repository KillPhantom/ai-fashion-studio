import json

from scripts.validate_workflows import validate_api_workflow, validate_ui_workflow


def test_mock_api_workflow_is_valid() -> None:
    assert validate_api_workflow("workflows/api/mock_vertical_slice.json") == []


def test_mock_ui_workflow_is_valid() -> None:
    assert validate_ui_workflow("workflows/ui/mock_vertical_slice.json") == []


def test_validator_rejects_secret_and_missing_link(tmp_path) -> None:
    workflow = {
        "1": {
            "class_type": "AFS_ExportRun",
            "inputs": {"value": ["missing", 0], "api_key": "sk-abcdefghijklmnop"},
        }
    }
    path = tmp_path / "unsafe.json"
    path.write_text(json.dumps(workflow), encoding="utf-8")

    errors = validate_api_workflow(path)

    assert "possible embedded secret" in errors
    assert any("references missing node" in error for error in errors)
