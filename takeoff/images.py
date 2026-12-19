"""Crops of the scans, fitted to the size the model can read without hidden shrinking."""

from __future__ import annotations

import io
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image

from .config import GREY_LEVELS, MAX_IMAGE_SIDE, PATCH, SHEETS, habs_sheet

Image.MAX_IMAGE_PIXELS = None  # the scans are about 241 megapixels


@lru_cache(maxsize=1)  # one decoded sheet is about 240 MB
def load_sheet(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("L")


def fit(image: Image.Image, side: int = MAX_IMAGE_SIDE) -> Image.Image:
    """Shrink to at most `side` px on the longest side. Never enlarges."""
    ratio = side / max(image.size)
    if ratio >= 1:
        return image
    size = tuple(max(1, round(v * ratio)) for v in image.size)
    return image.resize(size, Image.Resampling.LANCZOS, reducing_gap=3.0)


def pixel_box(size: tuple[int, int], region: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """Normalized 0..1000 region -> px box inside an image of `size`."""
    width, height = size
    x0, y0, x1, y1 = region
    left = max(0, math.floor(x0 * width / 1000))
    top = max(0, math.floor(y0 * height / 1000))
    return left, top, min(width, math.ceil(x1 * width / 1000)), min(height, math.ceil(y1 * height / 1000))


def png_bytes(image: Image.Image) -> bytes:
    """A 4-bit PNG: small enough to reach the model unchanged, and invisible on line drawings."""
    top = GREY_LEVELS - 1
    indexed = image.convert("L").point([round(v * top / 255) for v in range(256)])
    indexed.putpalette([grey for i in range(GREY_LEVELS) for grey in [round(i * 255 / top)] * 3])
    buffer = io.BytesIO()
    indexed.save(buffer, format="PNG", optimize=True, bits=4)
    return buffer.getvalue()


def patches(size: tuple[int, int]) -> int:
    """Image patches Claude needs for an image of this size."""
    return math.ceil(size[0] / PATCH) * math.ceil(size[1] / PATCH)


def crop(name: str, x0: float, y0: float, x1: float, y1: float) -> tuple[str, Image.Image]:
    """Note and image for a normalized region of one of the seven sheets shown to the model."""
    if name not in SHEETS:
        raise ValueError(f"unknown image {name!r}; available: {', '.join(sorted(SHEETS))}")
    region = (x0, y0, x1, y1)
    if not all(math.isfinite(v) and 0 <= v <= 1000 for v in region) or x1 <= x0 or y1 <= y0:
        raise ValueError("the region must satisfy 0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000")
    sheet = load_sheet(habs_sheet(SHEETS[name]))
    box = pixel_box(sheet.size, region)
    native = sheet.crop(box)
    image = fit(native)
    ratio = image.width / native.width
    note = (
        f"{name}: full sheet {sheet.width} x {sheet.height} px. "
        f"Crop px box: x {box[0]}..{box[2]}, y {box[1]}..{box[3]} ({native.width} x {native.height} px). "
        f"Returned {image.width} x {image.height} px, {ratio:.4f} of native scale"
        + (" (native resolution)." if ratio == 1 else f" (1 image px = {1 / ratio:.3f} sheet px).")
    )
    return note, image
