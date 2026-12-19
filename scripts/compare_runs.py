"""Comparison sheets: results/compare/level_N.png (models x runs), all_levels.png and typical.png.

    uv run python scripts/compare_runs.py

Green = matches the reference, red = extra, blue = missed, magenta line = reference outline.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402
from shapely.geometry import box  # noqa: E402

from takeoff import config, geometry, grading, render  # noqa: E402
from takeoff.known_errors import percent  # noqa: E402
from takeoff.report import load_answers, model_order  # noqa: E402

CELL, GAP, LABEL_H, HEAD_H, SIDE_W = 520, 16, 58, 96, 190
MARGIN = 12  # normalized units around the reference
OUT = config.RESULTS / "compare"


def view(level: int) -> render.Region:
    x0, y0, x1, y1 = grading.reference_shape(level).bounds
    return x0 - MARGIN, y0 - MARGIN, x1 + MARGIN, y1 + MARGIN


def ascii_percent(error: float) -> str:
    return percent(error).replace("−", "-")  # the built-in font has no minus sign


def cell(result: dict, answer: dict | None, level: int) -> Image.Image:
    region = view(level)
    gold = grading.reference_shape(level)
    plan = render.plan_crop(level, region, CELL)
    canvas = Image.new("RGB", (CELL, plan.height + LABEL_H), "white")
    draw = ImageDraw.Draw(canvas)
    font = render.font(19)
    row = result["levels"][str(level)]
    if answer is None:
        draw.text((4, 2), f"#{result['number']}  no answer ({result['outcome']}) 0.0 pts", font=font, fill=render.RED)
    else:
        shape = grading.answer_shape(answer, level)
        plan = render.tint(plan, geometry.polygonal(shape.intersection(gold)), region, render.GREEN)
        plan = render.tint(plan, geometry.polygonal(shape.difference(gold)), region, render.RED)
        plan = render.tint(plan, geometry.polygonal(gold.difference(shape)), region, render.BLUE)
        area = "missing" if row["pred_sqft"] is None else f"{row['pred_sqft']:,.0f} sf ({ascii_percent(row['error'])})"
        draw.text((4, 2), f"#{result['number']}  {area}", font=font, fill="black")
        second = f"IoU {row['iou']:.2f}, {row['points']:.1f} pts"
        if row["pred_sqft"] is not None and not row["consistent"]:
            second += "  (area != drawing)"
        draw.text((4, 28), second, font=font, fill="black")
        outside = geometry.area_sqft(shape.difference(box(*region)), level)
        if outside >= 0.5:
            note = f"+{outside:,.0f} sf drawn outside this view"
            note_draw = ImageDraw.Draw(plan)
            bounds = note_draw.textbbox((6, plan.height - 28), note, font=font)
            note_draw.rectangle((bounds[0] - 3, bounds[1] - 3, bounds[2] + 3, bounds[3] + 3), fill="white")
            note_draw.text((6, plan.height - 28), note, font=font, fill=render.RED)
    render.outline(plan, gold, region, render.MAGENTA, 2)
    canvas.paste(plan, ((CELL - plan.width) // 2, LABEL_H))
    return canvas


def legend(draw: ImageDraw.ImageDraw, x: int, y: int, size: int = 20) -> None:
    font = render.font(size)
    swatch = round(size * 1.3)
    for colour, text in (
        (render.LIGHT[render.GREEN], "matches the reference"),
        (render.LIGHT[render.RED], "extra"),
        (render.LIGHT[render.BLUE], "missed"),
        (None, "reference outline"),
    ):
        if colour:
            draw.rectangle((x, y + 3, x + swatch, y + size + 1), fill=colour, outline=(120, 120, 120))
        else:
            draw.line((x, y + size * 0.6, x + swatch, y + size * 0.6), fill=render.MAGENTA, width=max(3, size // 8))
        draw.text((x + swatch + 8, y), text, font=font, fill="black")
        x += swatch + 8 + round(draw.textlength(text, font=font)) + round(size * 1.5)


def level_sheet(level: int, runs: list[tuple[dict, dict | None]]) -> Image.Image:
    models = model_order({r["model"] for r, _ in runs})
    columns = max(r["number"] for r, _ in runs)
    sample = render.plan_crop(level, view(level), CELL)
    row_h = sample.height + LABEL_H + GAP
    size = (SIDE_W + columns * (CELL + GAP) + GAP, HEAD_H + len(models) * row_h)
    canvas = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(canvas)
    gold = grading.reference()[f"floor_{level}_sqft"]
    draw.text((GAP, 10), f"Level {level}: reference {gold:,.2f} sq ft", font=render.font(32), fill="black")
    legend(draw, GAP, 56)
    for index, model in enumerate(models):
        y = HEAD_H + index * row_h
        draw.multiline_text(
            (GAP, y + LABEL_H), model.replace("claude-", "").replace("-", "\n", 1), font=render.font(32), fill="black"
        )
        for result, answer in runs:
            if result["model"] == model:
                canvas.paste(cell(result, answer, level), (SIDE_W + (result["number"] - 1) * (CELL + GAP), y))
    return canvas


def typical_run(runs: list[tuple[dict, dict | None]], model: str) -> tuple[dict, dict]:
    """The model's run with the median score; equal scores are ordered by mean IoU."""
    own = [(r, a) for r, a in runs if r["model"] == model and a is not None]
    return sorted(own, key=lambda pair: (pair[0]["score"], pair[0]["mean_iou"]))[len(own) // 2]


def typical_sheet(runs: list[tuple[dict, dict | None]], level: int = 2) -> Image.Image:
    """One level of each model's median run, with text that stays readable at README width."""
    side, head, foot = 800, 130, 70
    region, gold = view(level), grading.reference_shape(level)
    plan = render.plan_crop(level, region, side)
    models = model_order({r["model"] for r, a in runs if a is not None})[::-1]
    size = (len(models) * (plan.width + GAP) + GAP, head + plan.height + foot)
    canvas = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(canvas)
    for index, model in enumerate(models):
        result, answer = typical_run(runs, model)
        row = result["levels"][str(level)]
        shape = grading.answer_shape(answer, level)
        image = render.tint(plan, geometry.polygonal(shape.intersection(gold)), region, render.GREEN)
        image = render.tint(image, geometry.polygonal(shape.difference(gold)), region, render.RED)
        image = render.tint(image, geometry.polygonal(gold.difference(shape)), region, render.BLUE)
        render.outline(image, gold, region, render.MAGENTA, 3)
        x = GAP + index * (plan.width + GAP)
        name = model.split("-")[1].capitalize()
        draw.text((x, 8), f"{name}, run {result['number']}", font=render.font(48), fill="black")
        text = "no area" if row["pred_sqft"] is None else f"{row['pred_sqft']:,.0f} sq ft ({ascii_percent(row['error'])})"
        draw.text((x, 70), text, font=render.font(38), fill="black")
        canvas.paste(image, (x, head))
    legend(draw, GAP, head + plan.height + 14, 38)
    return canvas


def main() -> int:
    runs = load_answers()
    if not runs:
        print("no scored runs in results/runs")
        return 1
    sheets = []
    for level in config.LEVELS:
        sheets.append(level_sheet(level, runs))
        render.save_png(sheets[-1], OUT / f"level_{level}.png")
    collage = Image.new("RGB", (max(s.width for s in sheets), sum(s.height for s in sheets)), "white")
    y = 0
    for sheet in sheets:
        collage.paste(sheet, (0, y))
        y += sheet.height
    render.save_png(collage, OUT / "all_levels.png")
    render.save_png(typical_sheet(runs), OUT / "typical.png")
    print(f"wrote {len(sheets) + 2} sheets to {OUT.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
