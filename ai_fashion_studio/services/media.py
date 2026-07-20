"""ComfyUI media export helpers with runtime-only heavy imports."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def tensor_to_png_bytes(image: Any) -> bytes:
    """Encode a single-frame ComfyUI IMAGE tensor as PNG bytes."""

    import io as stdlib_io

    import numpy as np
    from PIL import Image

    frame = image[0].detach().cpu().clamp(0.0, 1.0).numpy()
    pixels = (frame * 255.0).round().astype(np.uint8)
    buffer = stdlib_io.BytesIO()
    Image.fromarray(pixels, mode="RGB").save(buffer, format="PNG")
    return buffer.getvalue()


def png_bytes_to_tensor(payload: bytes) -> Any:
    """Decode PNG bytes into a single-frame ComfyUI IMAGE tensor."""

    import io as stdlib_io

    import numpy as np
    from PIL import Image
    import torch

    decoded = Image.open(stdlib_io.BytesIO(payload)).convert("RGB")
    array = np.asarray(decoded, dtype=np.float32) / 255.0
    return torch.from_numpy(array).unsqueeze(0)


def save_image_tensor(image: Any, destination: Path) -> None:
    import numpy as np
    from PIL import Image

    frame = image[0].detach().cpu().clamp(0.0, 1.0).numpy()
    pixels = (frame * 255.0).round().astype(np.uint8)
    Image.fromarray(pixels, mode="RGB").save(destination, format="PNG")


def save_video(video: Any, destination: Path) -> None:
    video.save_to(str(destination))
