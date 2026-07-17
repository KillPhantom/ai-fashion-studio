import ast
from pathlib import Path


EXTENSION_PATH = Path("ai_fashion_studio/extension.py")


def test_extension_pins_versioned_comfy_api() -> None:
    tree = ast.parse(EXTENSION_PATH.read_text(encoding="utf-8"))
    imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }

    assert "comfy_api.v0_0_2" in imports
    assert "comfy_api.latest" not in imports


def test_extension_exposes_prefixed_diagnostic_node_and_entrypoint() -> None:
    source = EXTENSION_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    function_names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    assert 'node_id="AFS_Diagnostics"' in source
    assert "comfy_entrypoint" in function_names
