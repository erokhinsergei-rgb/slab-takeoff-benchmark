# Reference notes

How I measured the reference, what I decided, and how the numbers were checked. None of this is in
the prompt the models get.

## Files

- `golden/0.pdf` .. `3.pdf`: my area measurements, one per level (0 = basement), made in ArchiCAD after
  scaling the sheets precisely, and printed with "Microsoft: Print To PDF".
- `task/golden.json`: the areas ArchiCAD printed.
- `task/golden_polygons.json`: the outlines, extracted from the PDFs by `scripts/extract_golden.py`.
  `include_N` and `exclude_N` are lists of polygons in normalized 0..1000 coordinates of the full
  sheet image of level N.

## Decisions

**Enclosed** means walls, glazing (windows and glazed doors) and a roof or floor above on every side.
Use does not matter: a boiler room counts like a living room.

- My outlines follow the inner face of walls and the glazing line. Floor in door openings counts.
- Walls, partitions, freestanding stone piers and masonry masses (hatched as cut) are cut out.
- Built-ins and fixtures count. That includes the boulder hearth and the floor inside the fireplace
  openings. The fireplace openings are about 0.7% of Level 1, inside the 2% full-marks band.
- Interior stairs count on every level where they appear. I deduct no stair opening.
- **Level 1 hatch.** The hatch is enclosed by its own glazing (sheet 11, "Living Room Hatch"
  axonometric), so it is inside, like a glass floor. The stair below it is outside.
- **Level 2 bridge** (20'-8" x 6'-8", about 143 sq ft with its north vestibule). It is an enclosed
  corridor, so it is inside:
  - Sheet 5: both side walls are cut full height. The bridge opens to the hall with no door. At its
    north end a glass wall with a door leads out to the stepped canopy stair, so the enclosure closes
    at that glass wall.
  - Sheet 6: a paved roof lies over the bridge, with five skylights.
  - Sheet 10, section looking east: the bridge sits between the floor and roof slabs, with a concrete
    side wall and glazing at the north end.
  - Sheet 9, east elevation (not given to the models): solid concrete side wall from floor to roof.

  The four crops are in [`docs/bridge_evidence.png`](../docs/bridge_evidence.png).
- **Basement.** The wine cellar, bath, boiler room and stair hall count. The foundation bays are open
  to the stream and the plunge pool is outside, so neither counts.
- **Not enclosed:** terraces, the loggia, the Level 1 bridge over the drive, exterior stairs, the
  canopy stair.
- The task measures enclosed area. Heating cannot be verified from HABS drawings, so the task does not
  ask for it.

Known simplification: on the basement plan two thin partitions stay inside my outline, the stub wall
between the stair flights (about 1.6 sq ft) and the bath partition (about 0.6 sq ft). Together they
are about 0.8% of the level, inside the 2% full-marks band.

## Check by hand

I measured all four levels a second time in a different way: by hand, as a sum of rectangular areas. The
decisions on what is enclosed are the same.

| Level | Reference (ArchiCAD), sq ft | By hand, sq ft | Difference |
|:---|---:|---:|---:|
| 0 (basement) | 286.83 | 284 | −1.0% |
| 1 | 1881.72 | 1875 | −0.4% |
| 2 | 1294.14 | 1291 | −0.2% |
| 3 | 429.08 | 430 | +0.2% |

The benchmark grades against the ArchiCAD measurement, because it has the outlines. The hand check shows
that a different method gives the same areas within 1%.

## Scale

All plans are 1/4" = 1'-0", scanned at 100.2 px per foot: 106'-9 1/2" on the basement plan spans about
10700 px and 2'-11" spans about 292 px.

## How the outlines come out of the PDFs

- The page content stream is the one that contains `/GS1 gs`.
- The sheet is drawn as 111 raster strips. They hold the top 13260 rows of the scan, pixel for pixel.
- The print driver stretched the raster vertically by about 3% but not the vector path. The path is
  therefore mapped with the horizontal scale on both axes. With the strip height as the vertical scale
  the outlines drift off the walls and the implied scale becomes 98.7 px/ft.
- The measured area is one even-odd filled path. Exterior rings go to `include`, holes to `exclude`.

## Checks

| Level | Include / exclude | Implied scale, px/ft | Printed, sq ft | Drawn, sq ft | Gap |
|---|---|---|---|---|---|
| 0 | 1 / 0 | 100.23 | 286.83 | 287.00 | +0.060% |
| 1 | 1 / 4 | 100.20 | 1881.72 | 1881.83 | +0.006% |
| 2 | 1 / 2 | 100.17 | 1294.14 | 1293.25 | −0.068% |
| 3 | 1 / 1 | 100.21 | 429.08 | 429.20 | +0.029% |

- The raster in all four PDFs is identical to the scans, so the outlines sit on the right pixels.
- Graded against itself the reference scores 100.
- Overlays of all four levels show the outlines on the inner wall faces and the glazing line.
- `uv run python scripts/extract_golden.py --check` repeats the extraction and compares it with the
  saved file. The test suite runs it.
