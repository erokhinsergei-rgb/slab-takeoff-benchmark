"""Deterministic rubric: 100 points, 25 per level. No model judge."""

from __future__ import annotations

import json
import math
import re
from functools import lru_cache

from . import config, geometry

POINTS_PER_LEVEL = 25.0
FULL_MARKS_ERROR = 0.02
MID_ERROR = 0.05
MID_POINTS = 6.25
ZERO_ERROR = 0.10
MIN_IOU = 0.85
MAX_DRAWING_GAP = 0.05  # stated area vs the model's own polygons
EPS = 1e-9

JSON_BLOCK = re.compile(r"```json\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)


def points_for_error(error: float | None) -> float:
    """Points for a relative area error: 25 up to 2%, 6.25 at 5%, 0 from 10%."""
    if error is None or not math.isfinite(error):
        return 0.0
    error = abs(error)
    if error <= FULL_MARKS_ERROR + EPS:
        return POINTS_PER_LEVEL
    if error <= MID_ERROR:
        share = (error - FULL_MARKS_ERROR) / (MID_ERROR - FULL_MARKS_ERROR)
        return POINTS_PER_LEVEL - share * (POINTS_PER_LEVEL - MID_POINTS)
    if error < ZERO_ERROR:
        return MID_POINTS * (ZERO_ERROR - error) / (ZERO_ERROR - MID_ERROR)
    return 0.0


def number(value: object) -> float | None:
    """A finite float, or None. Strings, booleans and NaN count as missing."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) else None


def parse_answer(text: str | None) -> dict | None:
    """The last ```json block of a message, or None when there is no readable one."""
    blocks = JSON_BLOCK.findall(text or "")
    if not blocks:
        return None
    try:
        answer = json.loads(blocks[-1])
    except (json.JSONDecodeError, RecursionError):
        return None
    return answer if isinstance(answer, dict) else None


@lru_cache(maxsize=1)
def reference() -> dict:
    """Reference areas and outlines, merged into the same shape as a model's answer."""
    return {**json.loads(config.GOLDEN_AREAS.read_text()), **json.loads(config.GOLDEN_POLYGONS.read_text())}


@lru_cache(maxsize=None)
def reference_shape(level: int):
    ref = reference()
    return geometry.net_shape(ref[f"include_{level}"], ref[f"exclude_{level}"])


def answer_shape(answer: dict, level: int):
    return geometry.net_shape(answer.get(f"include_{level}"), answer.get(f"exclude_{level}"))


def grade_level(answer: dict, level: int) -> dict:
    gold = reference()[f"floor_{level}_sqft"]
    pred = number(answer.get(f"floor_{level}_sqft"))
    shape = answer_shape(answer, level)
    overlap = geometry.iou(shape, reference_shape(level))
    drawn = geometry.area_sqft(shape, level)
    error = None if pred is None else (pred - gold) / gold
    outline_ok = overlap >= MIN_IOU - EPS
    consistent = pred is not None and drawn > 0 and abs(pred - drawn) / drawn <= MAX_DRAWING_GAP + EPS
    area_points = points_for_error(error)
    return {
        "gold_sqft": gold,
        "pred_sqft": pred,
        "drawn_sqft": round(drawn, 2),
        "error": error,
        "iou": overlap,
        "outline_ok": outline_ok,
        "consistent": consistent,
        "area_points": area_points,  # what the number alone would have earned
        "points": area_points if outline_ok and consistent else 0.0,
    }


def grade(answer: dict | None) -> dict:
    levels = {str(level): grade_level(answer or {}, level) for level in config.LEVELS}
    rows = list(levels.values())
    return {
        "score": sum(r["points"] for r in rows),
        "area_score": sum(r["area_points"] for r in rows),
        "mape": sum(1.0 if r["error"] is None else abs(r["error"]) for r in rows) / len(rows),
        "mean_iou": sum(r["iou"] for r in rows) / len(rows),
        "levels": levels,
    }
