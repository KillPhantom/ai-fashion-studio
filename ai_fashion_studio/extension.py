"""ComfyUI V3 extension and Milestone 0 diagnostic node."""

from __future__ import annotations

import json

from comfy_api.v0_0_2 import ComfyExtension, io

from .diagnostics import build_diagnostics
from .nodes import MILESTONE_ONE_NODES, MILESTONE_TWO_NODES


class AFSDiagnostics(io.ComfyNode):
    """Expose a safe summary to verify package loading and configuration."""

    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_Diagnostics",
            display_name="Diagnostics",
            category="AI Fashion Studio/System",
            description="Reports node-pack compatibility and non-secret settings.",
            inputs=[],
            outputs=[
                io.String.Output(display_name="diagnostics_json"),
            ],
        )

    @classmethod
    def execute(cls) -> io.NodeOutput:
        diagnostics_json = json.dumps(build_diagnostics(), indent=2, sort_keys=True)
        return io.NodeOutput(diagnostics_json)


class AIFashionStudioExtension(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [AFSDiagnostics, *MILESTONE_ONE_NODES, *MILESTONE_TWO_NODES]


async def comfy_entrypoint() -> AIFashionStudioExtension:
    return AIFashionStudioExtension()
