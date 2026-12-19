import json
import re
import subprocess
import sys

import pytest
from PIL import Image

from takeoff import config, grading, images, known_errors, report, run

PROMPT = config.PROMPT_FILE.read_text()


def test_all_sheets_exist():
    assert all(config.habs_sheet(n).exists() for n in range(1, 12))


@pytest.mark.parametrize("level", config.LEVELS)
def test_plan_sizes(level):
    with Image.open(config.plan_path(level)) as image:
        assert image.size == config.PLAN_SIZES[level]


def test_model_sees_exactly_the_seven_sheets():
    content = run.user_message()["message"]["content"]
    labels = [c["text"] for c in content[:-1] if c["type"] == "text"]
    assert labels == [
        f"Drawing: {name} (downscaled overview)"
        for name in (
            "fw_03_Basement Plan.png",
            "fw_04_First Floor Plan.png",
            "fw_05_Second Floor Plan.png",
            "fw_06_Third Floor Plan.png",
            "fw_07_South Elevation.png",
            "fw_10_Sections.png",
            "fw_11_Details.png",
        )
    ]
    assert [c["type"] for c in content] == ["text", "image"] * 7 + ["text"]
    assert content[-1]["text"] == PROMPT
    assert sorted([*config.SHEETS.values(), *config.WITHHELD_SHEETS]) == list(range(1, 12))


@pytest.mark.parametrize("number", config.WITHHELD_SHEETS)
def test_crop_refuses_withheld_sheets(number):
    for name in (config.habs_sheet(number).name, str(config.habs_sheet(number)), f"fw_{number:02d}_Plan.png"):
        with pytest.raises(ValueError, match="unknown image"):
            images.crop(name, 0, 0, 100, 100)


def test_crop_refuses_paths():
    with pytest.raises(ValueError, match="unknown image"):
        images.crop("../task/golden.json", 0, 0, 100, 100)


def test_extraction_matches_the_saved_outlines():
    script = config.ROOT / "scripts" / "extract_golden.py"
    done = subprocess.run([sys.executable, str(script), "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


def test_reference_structure():
    polygons = json.loads(config.GOLDEN_POLYGONS.read_text())
    counts = [[len(polygons[f"include_{n}"]), len(polygons[f"exclude_{n}"])] for n in config.LEVELS]
    assert counts == [[1, 0], [1, 4], [1, 2], [1, 1]]
    for row in grading.grade(grading.reference())["levels"].values():
        assert abs(row["drawn_sqft"] / row["gold_sqft"] - 1) < 0.001


def test_prompt_does_not_contain_the_reference():
    for value in json.loads(config.GOLDEN_AREAS.read_text()).values():
        for text in (f"{value}", f"{value:.1f}", f"{value:.0f}", f"{value:,.0f}", f"{int(value)}"):
            assert not re.search(rf"(?<![\d.]){re.escape(text)}(?!\d)", PROMPT)


def test_prompt_states_the_limits():
    assert f"at most {config.MAX_TURNS} turns" in PROMPT
    assert f"within {grading.MAX_DRAWING_GAP:.0%}, or the level scores zero" in PROMPT
    assert f"at least {grading.MIN_IOU:.0%}" in PROMPT


def test_prompt_wording():
    text = PROMPT.lower()
    assert "enclosed" in text
    for word in ("heated", "envelope"):
        assert word not in text
    for space in ("terrace", "loggia", "balcony", "bridge", "pool", "hatch", "foundation", "fireplace"):
        assert space not in text


def test_known_errors_table_is_the_one_in_the_readme():
    assert known_errors.table() in (config.ROOT / "README.md").read_text()


def test_known_errors_values():
    found = [(r["level"], known_errors.percent(r["error"]), f"{r['iou']:.2f}", f"{r['points']:.1f}") for r in known_errors.rows()]
    assert found == [
        (1, "0%", "1.00", "25.0"),
        (1, "+2.0%", "1.00", "24.9"),
        (1, "+1.6%", "0.98", "25.0"),
        (1, "+4.0%", "0.96", "12.7"),
        (1, "+7.9%", "0.93", "2.6"),
        (1, "0%", "0.84", "0.0"),
        (2, "0%", "1.00", "25.0"),
        (2, "+2.0%", "1.00", "24.9"),
        (2, "+3.8%", "0.96", "13.9"),
        (2, "+6.4%", "0.94", "4.5"),
        (2, "+12.2%", "0.89", "0.0"),
        (2, "0%", "0.77", "0.0"),
        (2, "−11.0%", "0.89", "0.0"),
    ]


def test_readme_tables_match_the_saved_runs():
    """The tables about the disputed spaces come from the script, the scores from the summary."""
    readme = (config.ROOT / "README.md").read_text()
    script = config.ROOT / "scripts" / "decisions.py"
    printed = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True).stdout
    spaces, corrected, crops = printed.strip().split("\n\n")
    assert spaces in readme and corrected in readme
    assert sum(int(cell) for line in crops.splitlines()[2:] for cell in line.split("|")[2:-1]) == 152
    results = [result for result, _ in report.load_answers()]
    for model, _, score, _, _, mape, *levels in report.model_rows(results):
        name = model.split("-")[1].capitalize()  # claude-opus-5-5 is "Opus 5.5" in this table
        row = next(line for line in readme.splitlines() if line.startswith(f"| {name} 5.5 | **"))
        assert f"**{score}**" in row and f"| {mape} | " + " | ".join(levels) + " |" in row
