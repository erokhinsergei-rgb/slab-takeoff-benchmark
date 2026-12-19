"""Grade the reference with typical takeoff mistakes injected, to show what the rubric does.

uv run python -m takeoff.known_errors     prints the table used in README.md
"""

from __future__ import annotations

from shapely.affinity import translate
from shapely.geometry import box

from . import geometry
from .grading import grade_level, reference, reference_shape

BRIDGE_BOX = (420, 147, 465, 316)  # normalized, Level 2 sheet
HEADER = "| Level | Mistake | Area error | IoU | Points of 25 |\n|---|---|---|---|---|"


def _answer(level: int, shape, area: float | None = None) -> dict:
    """An answer that draws `shape` and states its area, unless another area is given.

    The area is the printed reference times the ratio of the drawn areas, so that the gap of under
    0.1% between my printed and drawn reference does not leak into the table.
    """
    if area is None:
        area = reference()[f"floor_{level}_sqft"] * shape.area / reference_shape(level).area
    pieces = geometry.parts(shape)
    return {
        f"floor_{level}_sqft": area,
        f"include_{level}": geometry.rings(pieces, digits=9),
        f"exclude_{level}": [geometry.ring_points(hole, 9) for p in pieces for hole in p.interiors],
    }


def _outward(level: int, feet: float):
    """The outer outline moved outwards; piers and partitions are still cut out correctly."""
    outer = geometry.union(reference()[f"include_{level}"])
    moved = geometry.to_feet(outer, level).buffer(feet, join_style="mitre")
    return geometry.from_feet(moved, level).difference(geometry.union(reference()[f"exclude_{level}"]))


def _cases(level: int) -> list[tuple[str, dict]]:
    ref = reference()
    gold = ref[f"floor_{level}_sqft"]
    shape = reference_shape(level)
    sideways = translate(geometry.to_feet(shape, level), xoff=2)
    cases = [
        ("Nothing", _answer(level, shape, gold)),
        ("Scale read 1% too large", _answer(level, shape, gold * 1.01**2)),
        ("Piers and partitions not cut out", _answer(level, geometry.union(ref[f"include_{level}"]))),
        ("Outline 3 in outside the inner wall face" if level == 1 else "Outline 3 in outside", _answer(level, _outward(level, 0.25))),
        ("Outline 6 in outside", _answer(level, _outward(level, 0.5))),
        ("Right number, outline 2 ft to the side", _answer(level, geometry.from_feet(sideways, level), gold)),
    ]
    if level == 2:
        cases.append(("Bridge left out as not enclosed", _answer(level, shape.difference(box(*BRIDGE_BOX)))))
    return cases


def rows() -> list[dict]:
    out = []
    for level in (1, 2):
        for name, answer in _cases(level):
            out.append({"level": level, "mistake": name, **grade_level(answer, level)})
    return out


def percent(error: float, digits: int = 1) -> str:
    text = f"{error * 100:+.{digits}f}%".replace("-", "−")
    return "0%" if float(text.replace("−", "-").rstrip("%")) == 0 else text


def table() -> str:
    lines = [
        f"| {r['level']} | {r['mistake']} | {percent(r['error'])} | {r['iou']:.2f} | {r['points']:.1f} |" for r in rows()
    ]
    return "\n".join([HEADER, *lines])


if __name__ == "__main__":
    print(table())
