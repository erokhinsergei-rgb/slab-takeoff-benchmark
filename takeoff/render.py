"""Draw model and reference outlines over the plans."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry.base import BaseGeometry

from . import config, geometry
from .images import fit, load_sheet, pixel_box

Region = tuple[float, float, float, float]

# Crop of each plan in normalized coordinates.
REGIONS: dict[int, Region] = {
    0: (170, 225, 400, 440),
    1: (155, 225, 540, 715),
    2: (215, 120, 550, 555),
    3: (215, 265, 500, 450),
}
GREEN, RED, BLUE, MAGENTA = (0, 150, 60), (215, 40, 40), (40, 90, 220), (200, 0, 200)
LIGHT = {GREEN: (165, 230, 175), RED: (250, 160, 155), BLUE: (165, 195, 255)}
OVERLAY_SIDE = 1400


@lru_cache(maxsize=32)
def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.load_default(size)


@lru_cache(maxsize=16)
def plan_crop(level: int, region: Region, side: int) -> Image.Image:
    sheet = load_sheet(config.plan_path(level))
    return fit(sheet.crop(pixel_box(sheet.size, region)), side).convert("RGB")


def widen(region: Region, shape: BaseGeometry, margin: float = 5) -> Region:
    """Grow a region until it holds the whole shape, within the sheet."""
    if shape.is_empty:
        return region
    x0, y0, x1, y1 = shape.bounds
    grown = (
        region[0] if x0 >= region[0] else x0 - margin,
        region[1] if y0 >= region[1] else y0 - margin,
        region[2] if x1 <= region[2] else x1 + margin,
        region[3] if y1 <= region[3] else y1 + margin,
    )
    return max(0, grown[0]), max(0, grown[1]), min(1000, grown[2]), min(1000, grown[3])


def _rings(shape: BaseGeometry, region: Region, size: tuple[int, int]):
    """(exterior, holes) of every part in image pixels."""
    sx = size[0] / (region[2] - region[0])
    sy = size[1] / (region[3] - region[1])

    def ring(points):
        return [((x - region[0]) * sx, (y - region[1]) * sy) for x, y in points.coords]

    for part in geometry.parts(shape):
        yield ring(part.exterior), [ring(hole) for hole in part.interiors]


def tint(image: Image.Image, shape: BaseGeometry, region: Region, colour: tuple[int, int, int]) -> Image.Image:
    """Multiply the light version of `colour` into the shape, so the linework stays readable."""
    mask = Image.new("1", image.size)
    draw = ImageDraw.Draw(mask)
    for exterior, holes in _rings(shape, region, image.size):
        piece = Image.new("1", image.size)
        piece_draw = ImageDraw.Draw(piece)
        piece_draw.polygon(exterior, fill=1)
        for hole in holes:
            piece_draw.polygon(hole, fill=0)
        draw.bitmap((0, 0), piece, fill=1)
    pixels = np.asarray(image).astype(np.uint16)
    tinted = pixels * np.array(LIGHT[colour], dtype=np.uint16) // 255
    inside = np.asarray(mask)[..., None]
    return Image.fromarray(np.where(inside, tinted, pixels).astype(np.uint8))


def outline(image: Image.Image, shape: BaseGeometry, region: Region, colour: tuple[int, int, int], width: int) -> None:
    draw = ImageDraw.Draw(image)
    for exterior, holes in _rings(shape, region, image.size):
        for ring in (exterior, *holes):
            draw.line(ring, fill=colour, width=width, joint="curve")


def overlay(answer: dict, level: int) -> Image.Image:
    """The model's include (green) and exclude (red) polygons over the plan."""
    include = geometry.union(answer.get(f"include_{level}"))
    exclude = geometry.union(answer.get(f"exclude_{level}"))
    region = widen(widen(REGIONS[level], include), exclude)
    image = plan_crop(level, region, OVERLAY_SIDE)
    image = tint(image, geometry.polygonal(include.difference(exclude)), region, GREEN)
    image = tint(image, exclude, region, RED)
    outline(image, include, region, GREEN, 4)
    outline(image, exclude, region, RED, 4)
    return image


@lru_cache(maxsize=1)
def _palette() -> np.ndarray:
    """Greys, every tint multiplied by greys, and the line colours: all that these images contain."""
    greys = [(v, v, v) for v in range(0, 256, 5)]
    tints = [tuple(c * v // 255 for c in light) for light in LIGHT.values() for v in range(15, 256, 5)]
    return np.array([*greys, *tints, GREEN, RED, BLUE, MAGENTA], dtype=np.int32)


def save_png(image: Image.Image, path: Path) -> None:
    """Save with a fixed palette, so a colour means the same thing in every image.

    The nearest colour is searched here because Pillow's own search is approximate and turns white
    into a light grey.
    """
    pixels = np.asarray(image.convert("RGB")).astype(np.int32)
    packed = pixels[..., 0] << 16 | pixels[..., 1] << 8 | pixels[..., 2]
    used, where = np.unique(packed, return_inverse=True)
    colours = np.stack([used >> 16, used >> 8 & 255, used & 255], axis=1)
    nearest = np.concatenate(
        [((part[:, None] - _palette()[None]) ** 2).sum(axis=2).argmin(axis=1) for part in np.array_split(colours, 1 + len(colours) // 4096)]
    )
    indexed = Image.fromarray(nearest[where].reshape(packed.shape).astype(np.uint8), mode="P")
    indexed.putpalette(_palette().astype(np.uint8).tobytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    indexed.save(path, optimize=True)
