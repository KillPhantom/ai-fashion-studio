"""ComfyUI entrypoint for the AI Fashion Studio custom-node pack.

The implementation import is intentionally lazy. This repository-level module
is discovered by ComfyUI, but it can also be imported by packaging and test
tools that do not provide ComfyUI's runtime-only ``comfy_api`` package.
"""


async def comfy_entrypoint():
    from .ai_fashion_studio.extension import comfy_entrypoint as load_extension

    return await load_extension()


__all__ = ["comfy_entrypoint"]
