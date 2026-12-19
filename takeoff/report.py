"""results/summary.md from the graded runs."""

from __future__ import annotations

import json
import statistics

from . import config, transcript
from .grading import parse_answer, reference
from .known_errors import percent

SUMMARY = config.RESULTS / "summary.md"


def model_order(models: set[str]) -> list[str]:
    known = [m for m in config.MODELS if m in models]
    return known + sorted(models - set(known))


def load_answers() -> list[tuple[dict, dict | None]]:
    """(result, parsed answer or None) of every scored run on disk."""
    runs = []
    for path in sorted(config.RUNS.glob("*/result.json")):
        result = json.loads(path.read_text())
        if result["status"] == transcript.SCORED:
            answer = parse_answer((path.parent / "answer.md").read_text()) if result["answered"] else None
            runs.append((result, answer))
    return runs


def level_cell(level: dict) -> str:
    pred = "missing" if level["pred_sqft"] is None else f"{level['pred_sqft']:.1f} ({percent(level['error'])})"
    flag = "" if level["consistent"] or level["pred_sqft"] is None else " (area ≠ drawing)"
    return f"{pred}, {level['iou']:.2f} → {level['points']:.1f}{flag}"


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    return [_row(header), "|" + "---|" * len(header), *map(_row, rows)]


def model_rows(scored: list[dict]) -> list[list[str]]:
    rows = []
    for model in model_order({r["model"] for r in scored}):
        runs = [r for r in scored if r["model"] == model]
        scores = [r["score"] for r in runs]
        spread = f"{statistics.stdev(scores):.1f}" if len(scores) > 1 else "–"
        by_level = [f"{statistics.mean(r['levels'][str(n)]['points'] for r in runs):.1f}" for n in config.LEVELS]
        rows.append(
            [
                model,
                str(len(runs)),
                f"{statistics.mean(scores):.1f}",
                spread,
                f"{statistics.mean(r['area_score'] for r in runs):.1f}",
                f"{statistics.mean(r['mape'] for r in runs) * 100:.1f}%",
                *by_level,
            ]
        )
    return rows


def run_rows(scored: list[dict]) -> list[list[str]]:
    rows = []
    order = model_order({r["model"] for r in scored})
    for r in sorted(scored, key=lambda r: (order.index(r["model"]), r["number"])):
        cells = [level_cell(r["levels"][str(n)]) for n in config.LEVELS] if r["answered"] else ["no answer"] * 4
        rows.append(
            [
                f"{r['model']} #{r['number']}",
                f"{r['score']:.1f}",
                f"{r['area_score']:.1f}",
                f"{r['mape'] * 100:.1f}%",
                *cells,
                f"{r['mean_iou']:.2f}",
                str(r["turns"]),
                f"{r['minutes']:.1f}",
                f"{r['cost_usd']:.2f}",
                r["outcome"],
            ]
        )
    gold = [f"{reference()[f'floor_{n}_sqft']:.2f}" for n in config.LEVELS]
    rows.append(["**Reference**", "100.0", "100.0", "0.0%", *gold, "1.00", "", "", "", ""])
    return rows


def render_summary(results: list[dict]) -> str:
    scored = [r for r in results if r.get("status") == transcript.SCORED]
    failed = [r for r in results if r.get("status") != transcript.SCORED]
    levels = [f"Level {n}" for n in config.LEVELS]
    lines = [
        "# Results",
        "",
        "Written by `python -m takeoff.run`; do not edit by hand. 100 points, 25 per level.",
        "",
        "## By model",
        "",
        "Score is the mean over runs, SD is the sample standard deviation. *Area only* is what the stated",
        "numbers alone would have earned, without the outline and consistency rules. Level columns are",
        "mean points of 25.",
        "",
        *_table(["Model", "Runs", "Score", "SD", "Area only", "MAPE", *levels], model_rows(scored)),
        "",
        "## By run",
        "",
        "Level cells: stated sq ft (signed error), IoU with the reference outline → points. `(area ≠ drawing)`:",
        "the stated area is more than 5% off the area of the model's own polygons, so the level scores 0.",
        "USD is the API-equivalent cost reported by the CLI; the runs used a subscription.",
        "",
        *_table(
            ["Run", "Score", "Area only", "MAPE", *levels, "Mean IoU", "Turns", "Minutes", "USD", "Outcome"],
            run_rows(scored),
        ),
    ]
    if failed:
        lines += [
            "",
            "## Not scored",
            "",
            "Harness failures and subscription limits. They say nothing about the model and are rerun.",
            "",
            *_table(["Run", "Status", "Reason"], [[r["run"], r["status"], r["outcome"]] for r in failed]),
        ]
    return "\n".join(lines) + "\n"


def write(results: list[dict]) -> None:
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(render_summary([r for r in results if r]))
