"""ComfyUI media export helpers with runtime-only heavy imports."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def save_image_tensor(image: Any, destination: Path) -> None:
    import numpy as np
    from PIL import Image

    frame = image[0].detach().cpu().clamp(0.0, 1.0).numpy()
    pixels = (frame * 255.0).round().astype(np.uint8)
    Image.fromarray(pixels, mode="RGB").save(destination, format="PNG")


def save_video(video: Any, destination: Path) -> None:
    video.save_to(str(destination))
