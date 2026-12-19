"""Extract my reference outlines from golden/0.pdf .. 3.pdf into task/golden_polygons.json.

    uv run python scripts/extract_golden.py           write the file
    uv run python scripts/extract_golden.py --check   compare a fresh extraction with the file

How the PDFs are built ("Microsoft: Print To PDF"):
- the sheet is 111 raster strips, the measured area is one filled vector path after `/GS1 gs`;
- the raster holds the top 13260 rows of the scan, pixel for pixel, but the driver stretched it
  vertically by about 3% and did NOT stretch the path. So the path maps to sheet pixels with the
  horizontal scale on both axes. With the strip height as the Y scale the outlines drift off the
  walls and the implied scale becomes 98.7 px/ft.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shapely import make_valid  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

from takeoff import config, geometry  # noqa: E402

NUM = rb"(-?\d+(?:\.\d+)?)"
FIRST_STRIP = re.compile(rb"%s 0(?:\.0+)? 0(?:\.0+)? %s %s %s cm\s*/Image1 Do" % (NUM, NUM, NUM, NUM))
TRANSLATE = re.compile(rb"1(?:\.0+)? 0(?:\.0+)? 0(?:\.0+)? 1(?:\.0+)? %s %s cm" % (NUM, NUM))
PATH_OP = re.compile(rb"%s %s ([ml])\b" % (NUM, NUM))
MARK = b"/GS1 gs"
TOLERANCE = 0.002  # normalized units; 0.04 px on the scan


def page_content(pdf: bytes) -> bytes:
    """The page content stream, the only one that contains `/GS1 gs`."""
    for match in re.finditer(rb"(?<!end)stream\r?\n", pdf):
        header = pdf[pdf.rfind(b"obj", 0, match.start()) : match.start()]
        if b"/Image" in header or b"/Length1" in header or b"/FlateDecode" not in header:
            continue
        try:
            data = zlib.decompressobj().decompress(pdf[match.end() :])
        except zlib.error:
            continue
        if MARK in data:
            return data
    raise ValueError("no page content stream with /GS1 gs")


def extract_level(level: int) -> dict:
    """Include and exclude rings of one level in normalized coordinates, plus the pixel area."""
    content = page_content((config.GOLDEN_PDFS / f"{level}.pdf").read_bytes())
    strip = FIRST_STRIP.search(content)
    w, minus_h, x, y = (float(v) for v in strip.groups())
    top = y + minus_h  # the strip is drawn upwards from y by h
    before, after = content.split(MARK, 1)
    tx, ty = (float(v) for v in TRANSLATE.findall(before)[-1])
    path = after[: after.index(b"f*")]

    width, height = config.PLAN_SIZES[level]
    px = width / w  # horizontal scale, used on both axes on purpose
    subpaths: list[list[tuple[float, float]]] = []
    for u, v, op in PATH_OP.findall(path):
        point = ((float(u) + tx - x) * px, (float(v) + ty - top) * px)
        if op == b"m":
            subpaths.append([point])
        else:
            subpaths[-1].append(point)

    shape = Polygon()
    for subpath in subpaths:  # even-odd fill
        if len(set(subpath)) >= 3:
            shape = shape.symmetric_difference(make_valid(Polygon(subpath)))
    pieces = geometry.parts(shape)

    def normalized(ring) -> list[list[float]]:
        return [[round(a * 1000 / width, 4), round(b * 1000 / height, 4)] for a, b in list(ring.coords)[:-1]]

    return {
        "include": [normalized(p.exterior) for p in pieces],
        "exclude": [normalized(hole) for p in pieces for hole in p.interiors],
        "area_px": sum(p.area for p in pieces),
    }


def extract() -> dict:
    stated = json.loads(config.GOLDEN_AREAS.read_text())
    out = {}
    for level in config.LEVELS:
        found = extract_level(level)
        out[f"include_{level}"] = found["include"]
        out[f"exclude_{level}"] = found["exclude"]
        area = stated[f"floor_{level}_sqft"]
        drawn = geometry.area_sqft(geometry.net_shape(found["include"], found["exclude"]), level)
        print(
            f"Level {level}: include {len(found['include'])}, exclude {len(found['exclude'])}, "
            f"implied scale {math.sqrt(found['area_px'] / area):.2f} px/ft, "
            f"stated {area:.2f} sf, drawn {drawn:.2f} sf ({drawn / area - 1:+.3%})"
        )
    return out


def same(a: dict, b: dict) -> bool:
    if a.keys() != b.keys():
        return False
    for key in a:
        if [len(ring) for ring in a[key]] != [len(ring) for ring in b[key]]:
            return False
        for ring_a, ring_b in zip(a[key], b[key]):
            for p, q in zip(ring_a, ring_b):
                if max(abs(p[0] - q[0]), abs(p[1] - q[1])) > TOLERANCE:
                    return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="compare with the saved file, write nothing")
    args = parser.parse_args()
    found = extract()
    if args.check:
        ok = same(found, json.loads(config.GOLDEN_POLYGONS.read_text()))
        print("OK: the saved outlines match the PDFs" if ok else "MISMATCH with task/golden_polygons.json")
        return 0 if ok else 1
    lines = [f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in found.items()]
    config.GOLDEN_POLYGONS.write_text("{\n" + ",\n".join(lines) + "\n}\n")
    print(f"wrote {config.GOLDEN_POLYGONS.relative_to(config.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
