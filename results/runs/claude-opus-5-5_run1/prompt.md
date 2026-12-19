Calculate the exact net enclosed floor area (in sq ft) of the main house for Levels 0 (Basement), 1, 2 and 3 based on the attached drawings. Walls are excluded.
Rules:
- Count every space fully enclosed by walls, glazing (windows and glazed doors) and a roof or floor above, whatever its use. A space open to the outside air on any side does not count.
- Measure to the inside face of walls and to the glazing line. Floor within door openings counts.
- Deduct walls, partitions, freestanding piers and other masonry masses.
- Do not deduct built-in furniture, fixtures or interior stairs: an interior stair counts as floor area on every level where the plan shows it.
- Give a measured value for every level. A missing value scores zero.
- The polygons are graded too: a level scores only if its outline (include minus exclude) overlaps the reference outline by at least 85% (intersection over union).
- Each stated area must match the area of that level's own polygons (include minus exclude, at the scale of the plan) within 5%, or the level scores zero. Draw every opening you subtract.
- Use `crop_image` where the overview is too small to read, and `run_python` for the geometry.
- You have at most 30 turns. One turn is one reply and may contain several tool calls. A run that does not finish within the limit scores zero.
- Output a final ```json``` block containing:
  - `floor_0_sqft`, `floor_1_sqft`, `floor_2_sqft`, `floor_3_sqft` (floats)
  - `include_0` .. `include_3` and `exclude_0` .. `exclude_3`: lists of polygons in normalized `[0..1000, 0..1000]` coordinates of the full sheet image ((0,0) top-left, x right, y down) of that level's own plan sheet: `fw_03_Basement Plan.png` (Level 0), `fw_04_First Floor Plan.png` (Level 1), `fw_05_Second Floor Plan.png` (Level 2), `fw_06_Third Floor Plan.png` (Level 3).
