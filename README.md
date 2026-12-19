<h1 align="center">Fallingwater takeoff</h1>

<p align="center"><b>Can Claude measure a house from scanned drawings?</b></p>

<p align="center">
  by <b>Sergei Erokhin</b> · <a href="https://www.linkedin.com/in/sergei-erokhin-ai-aec/">LinkedIn</a><br>
  <sub>Civil &amp; Structural &amp; Architectural Designer | AI for AEC</sub>
</p>

<p align="center">
  <a href="#results">Results</a> ·
  <a href="#the-task">Task</a> ·
  <a href="#typical-errors-per-model">Typical errors</a> ·
  <a href="#scoring">Scoring</a> ·
  <a href="#the-reference">Reference</a> ·
  <a href="#limitations">Limitations</a> ·
  <a href="#how-to-run">How to run</a>
</p>

<p align="center">
  <img src="results/compare/typical.png" width="100%" alt="Level 2 as drawn by Opus, Sonnet and Haiku, compared with my outline">
  <br>
  <sub>Level 2 in the median run of each model. The blue strip at the top is the bridge that Opus and Sonnet left out.</sub>
</p>

I design buildings and work on AI for AEC. Net floor area is one of the first numbers anyone takes off a
plan set. This benchmark gives Claude Haiku, Sonnet and Opus seven scanned survey sheets of Fallingwater
(Edgar J. Kaufmann House, Frank Lloyd Wright) and asks one question: what is the net enclosed floor area
of each level? I measured the house myself, in two different ways that agree within 1%. Every answer is
graded against my outlines by plain geometry, and no model judges another model.

## Results

| Model | Score | Range | Area error | Level 0 | Level 1 | Level 2 | Level 3 |
|:---|---:|:---:|---:|---:|---:|---:|---:|
| Opus 5.5 | **57.5** | 46.9 to 75.0 | 4.6% | 25.0 | 8.8 | 2.6 | 21.1 |
| Sonnet 5.5 | **15.1** | 4.9 to 31.2 | 18.3% | 2.7 | 0.6 | 0.0 | 11.7 |
| Haiku 5.5 | **0.0** | 0.0 to 0.0 | 37.9% | 0.0 | 0.0 | 0.0 | 0.0 |

<sub>Mean of five runs per model, December 18, 2026. Score is out of 100, level columns out of 25. Range is
the lowest and highest run. Area error is the mean over levels, ignoring the sign.</sub>

- **Opus traces well but misjudges what counts as inside.** That costs it about 27 points. In four of
  five runs it left out the enclosed Level 2 bridge.
- **Sonnet drops whole pieces** of a level.
- **Haiku draws boxes** instead of tracing rooms.

> [!IMPORTANT]
> No run zoomed into the sections or the details, the sheets where an estimator would check what is
> enclosed. All 152 crops in the 15 runs went to the four floor plans.

## The task

The model gets four floor plans, the south elevation, the sections and the details. It has two tools:
`crop_image` to zoom in and `run_python` for geometry. Within 30 turns it must return the area of each
level in square feet and the polygons it measured. The full prompt is in
[`task/prompt.md`](task/prompt.md).

The task asks for enclosed area, not heated area, because HABS drawings do not show what is heated.

Measuring is the easy half. The hard half is deciding **what is enclosed**:

- A terrace and a room look alike on these plans. Both have flagstone floors and both are bounded by
  solid lines. The difference is in wall hatching, glazing lines and the sections.
- Stone piers stand free inside rooms and must be cut out. Built-in desks, hearths and stairs must not.
- The Level 2 **bridge** is the trap. The name suggests something open, and the Level 1 bridge over the
  drive is open. This one has full-height walls, a roof with skylights and a glass wall with a door at
  its end. Leaving it out costs 11% of the level, which is all 25 points.

![Four drawings that show the Level 2 bridge is enclosed](docs/bridge_evidence.png)

<sub>The first three crops come from sheets the models have. The fourth is from a withheld elevation and
only confirms them.</sub>

I withhold four sheets: the title sheet, the site plan, the north and west elevations and the east
elevation. The seven that remain are enough to settle every case.

## Results in detail

I ran `claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-opus-5-5` at effort high with Claude Code CLI
2.1.294, all on December 18, 2026.

All 15 runs finished with a readable answer and used 5 to 11 of the 30 turns. One run took about 5 to
7 minutes. A run cost about $1.23 for Opus, $0.88 for Sonnet and $0.19 for Haiku; these are the CLI's
API-equivalent estimates, since the runs used a subscription. Errors mostly go one way: 51 of the 60
level areas are too small.

Every run is listed in [`results/summary.md`](results/summary.md). Comparison sheets with all 15 runs:
[Level 0](results/compare/level_0.png) · [Level 1](results/compare/level_1.png) ·
[Level 2](results/compare/level_2.png) · [Level 3](results/compare/level_3.png)

<details>
<summary><b>All levels and all runs in one image</b></summary>

![Every run on every level against my outline](results/compare/all_levels.png)

</details>

### Most of Opus's lost points are decisions, not tracing

Four spaces decide much of the result. A space is counted when the run's outline covers at least half
of it:

| Space | Reference | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
|---|---|---|---|---|
| Level 2 bridge, 143 sq ft | in | 3 of 5 | 0 of 5 | 1 of 5 |
| Level 2 stair hall, east end, 128 sq ft | in | 3 of 5 | 1 of 5 | 5 of 5 |
| Level 1 hatch, 92 sq ft | in | 2 of 5 | 3 of 5 | 1 of 5 |
| Basement plunge pool, 196 sq ft | out | 3 of 5 | 1 of 5 | 0 of 5 |

I then corrected only these four decisions in every answer and left the rest of the tracing alone:

| Model | Score | With these four spaces decided as in the reference |
|---|---|---|
| claude-haiku-5-5 | 0.0 | 0.0 (L0 0.0, L1 0.0, L2 0.0, L3 0.0) |
| claude-sonnet-5-5 | 15.1 | 19.2 (L0 2.7, L1 3.4, L2 1.4, L3 11.7) |
| claude-opus-5-5 | 57.5 | 84.3 (L0 25.0, L1 19.5, L2 18.7, L3 21.1) |

> [!NOTE]
> This is a diagnosis after the fact, not a score. `uv run python scripts/decisions.py` prints both
> tables.

For Sonnet and Haiku the outlines themselves are the problem.

The evidence was there. Each model got the sections and the details as downscaled overviews and could
zoom into them, but none did. On a real job I would
not decide whether a bridge is enclosed from the plan alone.

### Typical errors per model

#### Opus

Opus gets full points for the basement every time and is within 5% on Level 3 in all five runs.

- It left out the bridge in four runs; three of them called it open to the outside. The one run that
  counted it gave the right reasons: walls on both sides, a glass door at the end, a roof on the plan
  above.
- It left out the Level 1 hatch in four runs. The details sheet shows glazing around it: on Level 1 it
  is inside, and only the stair below it is outside.
- Smaller misses: the glazed bay south of the kitchen, and a wall between two baths that was not cut
  out in one run.

#### Sonnet

Sonnet follows walls fairly well but drops whole pieces of a level.

- It never counted the bridge. In four runs it also ended the Level 2 hall at the curved stair and
  lost the stair hall behind it. Together that is about a fifth of the level.
- It took built-ins for masonry or stopped at their front edge: the basement closets, the wardrobes
  on Level 2, the seat along the east wall of the living room.
- On Level 1 it left out the entry and coat closet in two runs, and all or part of the servants'
  stair in four.
- One run counted the basement plunge pool, which is open to the stream, and more than doubled the
  level.

#### Haiku

Haiku finds the rooms but does not trace them.

- 86 of its 110 outlines are plain four-corner boxes, so bays, halls and stairs between the rooms are
  lost. None of its 20 level outlines reached the required overlap.
- It counted the bridge in three runs, more often than the other two models, but it also counted the
  plunge pool in three.
- Run 3 shows why I check outlines. Its Level 1 area is off by only 0.9%, but it leaves out the dining
  area and counts the [whole east terrace](results/overlays/claude-haiku-5-5_run3_level_1.png). By the
  number alone it would have earned all 25 points.

## Scoring

100 points, 25 per level. Each level goes through three checks:

1. **Outline.** The model's net polygon must overlap mine with an intersection over union (IoU) of at
   least 0.85. Otherwise the level scores 0: a right number from a wrong outline is luck.
2. **Area error** against my measurement:

   | Error | Points | Why this limit |
   |---|---|---|
   | up to 2% | 25 | BOMA guidance reportedly accepts 2% between two independent measurements of one building, so here I cannot say who is right |
   | 2% to 5% | linear from 25 down to 6.25 | 5% is the low side of a Class 1 estimate in AACE 56R-08 (−3% to −5%). An analogy: that range is about cost, not area |
   | 5% to 10% | linear from 6.25 down to 0 | 10% is the high side of the same Class 1 range (up to +10%) |
   | over 10%, or missing | 0 | Outside that range. No US code sets a takeoff tolerance |

3. **Consistency.** The stated area must be within 5% of the area of the model's own polygons.
   Otherwise the level scores 0.

A run that hits the turn, budget or time limit scores 0. A run broken by the CLI, the tools or a
subscription limit is not scored and is run again.

To see what the rubric does, I graded my own reference with typical mistakes injected. Forgetting the
piers costs nothing on Level 1, where they are 1.6% of the floor, but almost half the points on
Level 2, where they are 3.8%. Tracing 6 inches outside the inner wall face loses nearly everything.

<details>
<summary><b>What typical mistakes cost</b></summary>

`uv run python -m takeoff.known_errors` prints this table, and a test keeps it equal to the code.

| Level | Mistake | Area error | IoU | Points of 25 |
|---|---|---|---|---|
| 1 | Nothing | 0% | 1.00 | 25.0 |
| 1 | Scale read 1% too large | +2.0% | 1.00 | 24.9 |
| 1 | Piers and partitions not cut out | +1.6% | 0.98 | 25.0 |
| 1 | Outline 3 in outside the inner wall face | +4.0% | 0.96 | 12.7 |
| 1 | Outline 6 in outside | +7.9% | 0.93 | 2.6 |
| 1 | Right number, outline 2 ft to the side | 0% | 0.84 | 0.0 |
| 2 | Nothing | 0% | 1.00 | 25.0 |
| 2 | Scale read 1% too large | +2.0% | 1.00 | 24.9 |
| 2 | Piers and partitions not cut out | +3.8% | 0.96 | 13.9 |
| 2 | Outline 3 in outside | +6.4% | 0.94 | 4.5 |
| 2 | Outline 6 in outside | +12.2% | 0.89 | 0.0 |
| 2 | Right number, outline 2 ft to the side | 0% | 0.77 | 0.0 |
| 2 | Bridge left out as not enclosed | −11.0% | 0.89 | 0.0 |

</details>

## The reference

| Level | Reference (ArchiCAD), sq ft | Check by hand, sq ft | Difference |
|:---|---:|---:|---:|
| 0 (basement) | 286.83 | 284 | −1.0% |
| 1 | 1881.72 | 1875 | −0.4% |
| 2 | 1294.14 | 1291 | −0.2% |
| 3 | 429.08 | 430 | +0.2% |

I measured every level in two different ways, with the same decisions on what is enclosed. The reference
is traced in ArchiCAD over the sheets, after scaling them precisely. The check is done by hand, as a sum
of rectangular areas. No level differs by more than 1%, half of the 2% that still earns full points.

The outlines are extracted from the printed PDFs, not redrawn, and the extraction is checked in four
ways:

- the sheet inside each PDF is identical, pixel for pixel, to the scan the models see;
- the scale implied by each outline is 100.17 to 100.23 px/ft, against 100.2 from the dimension strings;
- the area of each outline is within 0.1% of the area ArchiCAD printed;
- drawn over the plans, the outlines follow the inner wall faces and the glazing line.

Every judgement call, with its evidence, is in [`task/NOTES.md`](task/NOTES.md).

## Limitations

- One building and five runs per model. Runs of the same model differ by up to 28 points. The order of
  the three models is clear here, because their ranges do not overlap, but the exact scores are rough.
- One person made the reference. Two different methods agree within 1% on every level, but both use my
  decisions on what is enclosed. They are documented, and another designer or estimator could argue with
  some.
- The reference is public in this repository, so later models may have seen it; the runs here had no
  access to it or to the web.
- The runs go through the Claude Code CLI on a subscription, not through the bare API. The CLI may add
  context of its own around my prompts.

## How to run

You need Linux with `bwrap` (bubblewrap), [`uv`](https://docs.astral.sh/uv/) and a logged-in `claude`
CLI.

```bash
uv sync
uv run pytest
```

Regrade the saved transcripts and redraw the comparison sheets, without calling any model:

```bash
uv run python -m takeoff.run --report-only
uv run python scripts/compare_runs.py
```

To run the models again, first move `results/runs` away, because finished runs are kept. One run of one
model:

```bash
uv run python -m takeoff.run --models claude-haiku-5-5 --runs 1
```

The full benchmark, detached. It waits out subscription limits and repeats broken runs until all 15
are scored:

```bash
setsid nohup uv run python -m takeoff.until_done > results/until_done.log 2>&1 &
```

The runner refuses to mix runs made with a different prompt or effort. Transcripts are saved without
the images: each crop can be made again from the coordinates in the tool call.

## What is in the repo

| Path | Content |
|---|---|
| `drawings/` | 11 HABS sheets, 1-bit scans of about 17680 x 13632 px |
| `golden/` | my measurements, one PDF per level |
| `task/` | the prompt, the reference areas and outlines, and [my notes](task/NOTES.md) |
| `takeoff/` | tools, sandbox, grading, runner, report |
| `scripts/` | reference extraction, comparison sheets, disputed spaces, bridge evidence |
| `results/` | [summary](results/summary.md), overlays, comparison sheets, transcripts |
| `tests/` | rubric, task and harness tests |

## Credits

The task, the reference takeoff and the scoring tolerances are by Sergei Erokhin. The code and tests were
written with Claude Code.

Drawings: Historic American Buildings Survey, National Park Service, "Fallingwater - Edgar J. Kaufmann
House", HABS PA-5346 (Library of Congress item pa1690), Kent State University CAED, 2010. Drawn by
John Fritsch, Eric Jenior, Andrew Lallathin, Brent Schrieffer, Adam Smith, Sara Vandenbark, Nicole Zuber.

## License

© 2026 Sergei Erokhin. All rights reserved. This repository is a portfolio sample. You may
download and run it for review and evaluation purposes; see [LICENSE](LICENSE). The HABS drawings are not
mine and are not covered by it.
