"""Polygons: from lists of points to shapely shapes and back."""

from __future__ import annotations

import math
from collections.abc import Iterable

from shapely import make_valid
from shapely.affinity import scale
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from .config import feet_per_unit, sqft_per_square_unit


def polygonal(shape: BaseGeometry) -> BaseGeometry:
    """Keep only the parts of a shape that have area."""
    if isinstance(shape, (Polygon, MultiPolygon)):
        return shape
    return unary_union([g for g in getattr(shape, "geoms", []) if g.area > 0])


def parts(shape: BaseGeometry) -> list[Polygon]:
    shape = polygonal(shape)
    if shape.is_empty:
        return []
    return [shape] if isinstance(shape, Polygon) else list(shape.geoms)


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def to_polygon(points: object) -> BaseGeometry | None:
    """One polygon from a list of [x, y]; None when it is not a usable polygon."""
    if not isinstance(points, (list, tuple)):
        return None
    ring = []
    for point in points:
        if not (isinstance(point, (list, tuple)) and len(point) == 2 and all(map(_number, point))):
            return None
        ring.append((float(point[0]), float(point[1])))
    if len(set(ring)) < 3:
        return None
    # make_valid keeps the area of a self-crossing outline, where buffer(0) can drop a lobe.
    shape = polygonal(make_valid(Polygon(ring)))
    return None if shape.is_empty else shape


def union(polygons: object) -> BaseGeometry:
    """Union of a list of point lists. Entries that are not polygons are ignored."""
    if not isinstance(polygons, (list, tuple)):
        return Polygon()
    single = to_polygon(polygons)  # a bare polygon instead of a list of polygons
    if single is not None:
        return single
    return unary_union([p for p in map(to_polygon, polygons) if p is not None])


def net_shape(include: object, exclude: object) -> BaseGeometry:
    return polygonal(union(include).difference(union(exclude)))


def iou(a: BaseGeometry, b: BaseGeometry) -> float:
    total = a.union(b).area
    return a.intersection(b).area / total if total else 0.0


def area_sqft(shape: BaseGeometry, level: int) -> float:
    return shape.area * sqft_per_square_unit(level)


def to_feet(shape: BaseGeometry, level: int) -> BaseGeometry:
    fx, fy = feet_per_unit(level)
    return scale(shape, fx, fy, origin=(0, 0))


def from_feet(shape: BaseGeometry, level: int) -> BaseGeometry:
    fx, fy = feet_per_unit(level)
    return scale(shape, 1 / fx, 1 / fy, origin=(0, 0))


def rings(shapes: Iterable[Polygon], digits: int = 3) -> list[list[list[float]]]:
    """Exterior rings as rounded open point lists."""
    return [ring_points(p.exterior, digits) for p in shapes]


def ring_points(ring, digits: int = 3) -> list[list[float]]:
    return [[round(x, digits), round(y, digits)] for x, y in list(ring.coords)[:-1]]
