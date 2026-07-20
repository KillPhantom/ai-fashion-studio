import asyncio
import importlib
import json
import sys
from types import ModuleType, SimpleNamespace


class FakeComfyNode:
    pass


class FakeComfyExtension:
    pass


class FakeSchema:
    def __init__(self, **values):
        self.__dict__.update(values)


class FakeNodeOutput:
    def __init__(self, *values, **kwargs):
        self.values = values
        self.ui = kwargs.get("ui")


class FakeString:
    @staticmethod
    def Output(**values):
        return values

    @staticmethod
    def Input(*args, **values):
        return values


def fake_custom(_name):
    return FakeString


def test_diagnostic_node_loads_with_versioned_comfy_contract(monkeypatch) -> None:
    fake_comfy_api = ModuleType("comfy_api")
    fake_version = ModuleType("comfy_api.v0_0_2")
    fake_version.ComfyExtension = FakeComfyExtension
    fake_version.io = SimpleNamespace(
        ComfyNode=FakeComfyNode,
        Schema=FakeSchema,
        NodeOutput=FakeNodeOutput,
        String=FakeString,
        Image=FakeString,
        Int=FakeString,
        Video=FakeString,
        Custom=fake_custom,
    )
    fake_version.InputImpl = SimpleNamespace()
    fake_version.Types = SimpleNamespace()
    fake_version.ui = SimpleNamespace()
    monkeypatch.setitem(sys.modules, "comfy_api", fake_comfy_api)
    monkeypatch.setitem(sys.modules, "comfy_api.v0_0_2", fake_version)
    sys.modules.pop("ai_fashion_studio.extension", None)

    extension_module = importlib.import_module("ai_fashion_studio.extension")
    schema = extension_module.AFSDiagnostics.define_schema()
    output = extension_module.AFSDiagnostics.execute()
    extension = asyncio.run(extension_module.comfy_entrypoint())
    node_list = asyncio.run(extension.get_node_list())

    assert schema.node_id == "AFS_Diagnostics"
    assert node_list[0] is extension_module.AFSDiagnostics
    assert len(node_list) == 12
    assert json.loads(output.values[0])["secrets_included"] is False
