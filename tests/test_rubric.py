import copy
import json
import math

import numpy as np
import pytest
from PIL import Image
from shapely.affinity import translate

from takeoff import config, geometry, grading, render


@pytest.fixture
def perfect():
    return copy.deepcopy(grading.reference())


def block(answer):
    return f"```json\n{json.dumps(answer)}\n```"


@pytest.mark.parametrize(
    ("error", "points"),
    [(0, 25), (0.02, 25), (-0.02, 25), (0.035, 15.625), (0.05, 6.25), (-0.05, 6.25), (0.075, 3.125), (0.10, 0), (0.5, 0)],
)
def test_band_values(error, points):
    assert grading.points_for_error(error) == pytest.approx(points)


def test_points_never_rise_with_error():
    points = [grading.points_for_error(e) for e in np.linspace(0, 0.2, 4001)]
    assert all(a >= b for a, b in zip(points, points[1:]))
    assert points[0] == 25 and points[-1] == 0


def test_missing_value_earns_nothing():
    assert grading.points_for_error(None) == 0
    assert grading.points_for_error(math.nan) == 0


def test_reference_scores_100(perfect):
    result = grading.grade(perfect)
    assert result["score"] == 100 and result["area_score"] == 100
    assert result["mape"] == 0 and result["mean_iou"] == pytest.approx(1)


def test_no_answer_scores_0_with_full_mape():
    result = grading.grade(None)
    assert result["score"] == 0 and result["area_score"] == 0 and result["mape"] == 1


@pytest.mark.parametrize("bad", ["1881.72", "1,881 sf", True, None, math.nan, math.inf, [1881.72], {}, 10**400])
def test_bad_values_count_as_missing(perfect, bad):
    perfect["floor_1_sqft"] = bad
    result = grading.grade(perfect)
    assert result["levels"]["1"]["pred_sqft"] is None
    assert result["score"] == 75
    assert result["mape"] == pytest.approx(0.25)


def test_nan_in_json_counts_as_missing():
    assert grading.number(grading.parse_answer('```json\n{"floor_1_sqft": NaN}\n```')["floor_1_sqft"]) is None


def test_last_json_block_is_used():
    text = f"draft {block({'floor_0_sqft': 1})} and final {block({'floor_0_sqft': 2})} done"
    assert grading.parse_answer(text) == {"floor_0_sqft": 2}


@pytest.mark.parametrize("text", ["", None, "no block", "```json\n{broken\n```", "```json\n[1, 2]\n```", "```\n{}\n```"])
def test_unreadable_answers(text):
    assert grading.parse_answer(text) is None


def test_junk_polygons_are_ignored(perfect):
    perfect["include_0"] += ["junk", None, 5, [], [[1, 2]], [[1, 2], [3, 4]], [[1, "a"], [2, 3], [4, 5]], [[0, 0]] * 4]
    perfect["include_0"] += [[[math.nan, 0], [1, 1], [2, 0]], [[True, 0], [1, 1], [2, 0]], {"a": 1}]
    perfect["exclude_0"] = "junk"
    assert grading.grade(perfect)["score"] == 100


def test_bare_polygon_is_accepted(perfect):
    perfect["include_0"] = perfect["include_0"][0]
    assert grading.grade(perfect)["score"] == 100


def test_self_crossing_outline_keeps_its_area():
    bow_tie = [[0, 0], [10, 10], [10, 0], [0, 10]]
    assert geometry.union([bow_tie]).area == pytest.approx(50)


def test_right_number_with_wrong_outline_is_0(perfect):
    for level in config.LEVELS:
        moved = translate(grading.reference_shape(level), xoff=60)
        perfect[f"include_{level}"] = geometry.rings(geometry.parts(moved))
        perfect[f"exclude_{level}"] = []
    result = grading.grade(perfect)
    assert result["area_score"] == 100
    assert result["score"] == 0


def test_missing_outline_is_0(perfect):
    del perfect["include_2"]
    level = grading.grade(perfect)["levels"]["2"]
    assert level["points"] == 0 and level["area_points"] == 25


def test_stated_area_must_match_own_polygons(perfect):
    # An outline 8% too large that still overlaps well, next to a number that is exactly right.
    level = 1
    feet = geometry.to_feet(grading.reference_shape(level), level).buffer(0.5, join_style="mitre")
    grown = geometry.parts(geometry.from_feet(feet, level))
    perfect["include_1"] = geometry.rings(grown)
    perfect["exclude_1"] = [geometry.ring_points(hole) for part in grown for hole in part.interiors]
    row = grading.grade(perfect)["levels"]["1"]
    assert row["outline_ok"] and not row["consistent"]
    assert row["area_points"] == 25 and row["points"] == 0


def test_forgetting_to_draw_the_exclusions_breaks_consistency(perfect):
    fx, fy = config.feet_per_unit(3)
    ring = [[0, 0], [20 / fx, 0], [20 / fx, 20 / fy], [0, 20 / fy]]  # 400 sq ft
    assert grading.grade_level({"floor_3_sqft": 421, "include_3": [ring]}, 3)["consistent"] is False
    assert grading.grade_level({"floor_3_sqft": 419, "include_3": [ring]}, 3)["consistent"] is True


def test_level_1_outline_submitted_as_level_2_is_0(perfect):
    perfect["include_2"], perfect["exclude_2"] = perfect["include_1"], perfect["exclude_1"]
    assert grading.grade(perfect)["levels"]["2"]["points"] == 0


def test_overlay_colours():
    # Two blank-ish squares over the plan: include around, exclude inside.
    answer = {
        "include_0": [[[260, 300], [320, 300], [320, 380], [260, 380]]],
        "exclude_0": [[[280, 320], [300, 320], [300, 350], [280, 350]]],
    }
    image = np.asarray(render.overlay(answer, 0)).astype(int)
    x0, y0, x1, y1 = render.REGIONS[0]

    def patch(x, y):
        col = round((x - x0) / (x1 - x0) * image.shape[1])
        row = round((y - y0) / (y1 - y0) * image.shape[0])
        return np.median(image[row - 12 : row + 12, col - 12 : col + 12].reshape(-1, 3), axis=0)

    def is_light(pixel, colour):
        return np.abs(pixel - np.array(render.LIGHT[colour])).max() <= 2

    assert is_light(patch(312, 372), render.GREEN) or is_light(patch(268, 372), render.GREEN)
    assert is_light(patch(290, 345), render.RED) or is_light(patch(285, 325), render.RED)
    assert np.ptp(patch(180, 430)) <= 2  # untouched paper stays grey or white


def test_overlay_view_grows_to_hold_the_drawing():
    region = render.widen(render.REGIONS[0], geometry.union([[[100, 300], [900, 300], [900, 400], [100, 400]]]))
    assert region[0] < 100 and region[2] > 900
    assert region[1] == render.REGIONS[0][1] and region[3] == render.REGIONS[0][3]


def test_saved_colours_are_exact(tmp_path):
    colours = [(255, 255, 255), (0, 0, 0), *render.LIGHT.values(), render.MAGENTA]
    image = Image.fromarray(np.array([colours], dtype=np.uint8))
    render.save_png(image, tmp_path / "a.png")
    with Image.open(tmp_path / "a.png") as saved:
        assert [tuple(pixel) for pixel in np.asarray(saved.convert("RGB"))[0]] == colours
