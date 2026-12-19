"""Which disputed spaces did the runs count, which sheets did they zoom into, and what did it cost?

    uv run python scripts/decisions.py

Prints the tables used in README.md. A space is counted when the run's net polygons cover at least
half of it.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shapely.geometry import box  # noqa: E402

from takeoff import config, geometry, grading  # noqa: E402
from takeoff.known_errors import BRIDGE_BOX  # noqa: E402
from takeoff.report import load_answers, model_order  # noqa: E402

COUNTED = 0.5
# name, level, box in normalized sheet coordinates, is the space inside the reference?
SPACES = (
    ("Level 2 bridge", 2, BRIDGE_BOX, True),
    ("Level 2 stair hall, east end", 2, (460, 314.5, 522.5, 408.5), True),
    ("Level 1 hatch", 1, (448, 572.5, 516, 630.5), True),
    ("Basement plunge pool", 0, (522, 481, 679, 533), False),
)


def space(level: int, bounds: tuple, inside: bool):
    """The disputed floor: the part of the box inside the reference, or the whole box."""
    area = box(*bounds)
    return geometry.polygonal(area.intersection(grading.reference_shape(level))) if inside else area


def share(answer: dict, level: int, floor) -> float:
    return grading.answer_shape(answer, level).intersection(floor).area / floor.area


def corrected(answer: dict) -> dict:
    """The same answer with every disputed space decided as in the reference; tracing is untouched."""
    fixed = dict(answer)
    for level in config.LEVELS:
        shape = grading.answer_shape(answer, level)
        before = geometry.area_sqft(shape, level)
        for _, space_level, bounds, inside in SPACES:
            if space_level == level:
                floor = space(level, bounds, inside)
                shape = shape.union(floor) if inside else shape.difference(floor)
        shape = geometry.polygonal(shape)
        stated = grading.number(answer.get(f"floor_{level}_sqft"))
        if stated is not None:
            fixed[f"floor_{level}_sqft"] = stated + geometry.area_sqft(shape, level) - before
        pieces = geometry.parts(shape)
        fixed[f"include_{level}"] = geometry.rings(pieces, digits=9)
        fixed[f"exclude_{level}"] = [geometry.ring_points(hole, 9) for p in pieces for hole in p.interiors]
    return fixed


def crops(run: str) -> Counter:
    """How often a run zoomed into each sheet."""
    counts: Counter = Counter()
    for line in (config.RUNS / run / "transcript.jsonl").read_text().splitlines():
        event = json.loads(line)
        for block in event["message"]["content"] if event.get("type") == "assistant" else ():
            if block.get("type") == "tool_use" and block["name"].endswith("crop_image"):
                counts[block["input"]["image"]] += 1
    return counts


def main() -> int:
    runs = [(result, answer) for result, answer in load_answers() if answer is not None]
    if not runs:
        print("no scored runs in results/runs")
        return 1
    models = model_order({result["model"] for result, _ in runs})
    by_model = {model: [answer for result, answer in runs if result["model"] == model] for model in models}

    print("| Space | Reference | " + " | ".join(models) + " |\n|---|---|" + "---|" * len(models))
    for name, level, bounds, inside in SPACES:
        floor = space(level, bounds, inside)
        counts = [
            f"{sum(share(a, level, floor) >= COUNTED for a in answers)} of {len(answers)}"
            for answers in by_model.values()
        ]
        print(f"| {name}, {geometry.area_sqft(floor, level):.0f} sq ft | {'in' if inside else 'out'} | " + " | ".join(counts) + " |")

    print("\n| Model | Score | With these four spaces decided as in the reference |\n|---|---|---|")
    for model, answers in by_model.items():
        actual = [grading.grade(a)["score"] for a in answers]
        fixed = [grading.grade(corrected(a)) for a in answers]
        levels = ", ".join(
            f"L{level} {sum(g['levels'][str(level)]['points'] for g in fixed) / len(fixed):.1f}" for level in config.LEVELS
        )
        mean = sum(g["score"] for g in fixed) / len(fixed)
        print(f"| {model} | {sum(actual) / len(actual):.1f} | {mean:.1f} ({levels}) |")

    print("\n| Sheet | " + " | ".join(f"{m}, crops" for m in models) + " |\n|---|" + "---|" * len(models))
    zooms = {m: sum((crops(r["run"]) for r, _ in runs if r["model"] == m), Counter()) for m in models}
    for sheet in config.SHEETS:
        print(f"| {sheet} | " + " | ".join(str(zooms[m][sheet]) for m in models) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
