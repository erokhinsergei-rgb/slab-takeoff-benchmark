"""docs/bridge_evidence.png: the four drawings that show the Level 2 bridge is enclosed.

uv run python scripts/bridge_evidence.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from takeoff import config, render  # noqa: E402
from takeoff.images import fit, load_sheet, pixel_box  # noqa: E402

CROPS = [
    (5, (380, 100, 560, 300), "Sheet 5, Level 2 plan: both side walls are cut full height,\nglass wall with a door at the north end"),
    (6, (400, 120, 540, 340), "Sheet 6, Level 3 plan: a paved roof with five skylights\nlies over the bridge"),
    (10, (160, 190, 520, 370), "Sheet 10, section looking east: the bridge sits between\nfloor and roof slabs, side wall and glazing at the north end"),
    (9, (540, 380, 720, 600), "Sheet 9, east elevation (not given to the models):\nsolid concrete side wall from floor to roof"),
]  # fmt: skip
CELL_W, CELL_H, LABEL_H, GAP = 900, 800, 84, 24


def main() -> None:
    canvas = Image.new("RGB", (2 * CELL_W + 3 * GAP, 2 * (CELL_H + LABEL_H) + 3 * GAP), "white")
    draw = ImageDraw.Draw(canvas)
    for index, (number, region, label) in enumerate(CROPS):
        sheet = load_sheet(config.habs_sheet(number))
        crop = sheet.crop(pixel_box(sheet.size, region))
        ratio = min(CELL_W / crop.width, CELL_H / crop.height)
        crop = fit(crop, round(max(crop.size) * ratio))
        x = GAP + (index % 2) * (CELL_W + GAP)
        y = GAP + (index // 2) * (CELL_H + LABEL_H + GAP)
        draw.multiline_text((x, y), label, font=render.font(28), fill="black", spacing=8)
        canvas.paste(crop, (x + (CELL_W - crop.width) // 2, y + LABEL_H + (CELL_H - crop.height) // 2))
        draw.rectangle((x, y + LABEL_H, x + CELL_W - 1, y + LABEL_H + CELL_H - 1), outline=(150, 150, 150), width=2)
    path = config.DOCS / "bridge_evidence.png"
    render.save_png(canvas, path)
    print(f"wrote {path.relative_to(config.ROOT)}")


if __name__ == "__main__":
    main()
