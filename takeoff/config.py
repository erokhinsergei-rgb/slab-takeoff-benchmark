"""Paths, sheets, scale and run settings. Everything else imports from here."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAWINGS = ROOT / "drawings"
GOLDEN_PDFS = ROOT / "golden"
TASK = ROOT / "task"
RESULTS = ROOT / "results"
RUNS = RESULTS / "runs"
DOCS = ROOT / "docs"

PROMPT_FILE = TASK / "prompt.md"
GOLDEN_AREAS = TASK / "golden.json"
GOLDEN_POLYGONS = TASK / "golden_polygons.json"

SYSTEM_PROMPT = (
    "You are being evaluated on a construction quantity takeoff. Work autonomously with the tools "
    "provided; nobody can answer questions. Your final message must contain the requested json block."
)


def habs_sheet(number: int) -> Path:
    """Original scan of one HABS sheet (1..11)."""
    return DRAWINGS / f"master-pnp-habshaer-pa-pa1600-pa1690-sheet-{number:05d}a.png"


# Name shown to the model -> HABS sheet number. The PNGs are never copied or renamed.
SHEETS: dict[str, int] = {
    "fw_03_Basement Plan.png": 3,
    "fw_04_First Floor Plan.png": 4,
    "fw_05_Second Floor Plan.png": 5,
    "fw_06_Third Floor Plan.png": 6,
    "fw_07_South Elevation.png": 7,
    "fw_10_Sections.png": 10,
    "fw_11_Details.png": 11,
}
WITHHELD_SHEETS = (1, 2, 8, 9)

LEVELS = (0, 1, 2, 3)
PLAN_NAMES = {
    0: "fw_03_Basement Plan.png",
    1: "fw_04_First Floor Plan.png",
    2: "fw_05_Second Floor Plan.png",
    3: "fw_06_Third Floor Plan.png",
}
PLAN_SIZES = {0: (17682, 13632), 1: (17683, 13632), 2: (17685, 13632), 3: (17680, 13632)}

# 1/4" = 1'-0" scans: 106'-9 1/2" on the basement plan spans about 10700 px.
PX_PER_FOOT = 100.2

# Longest side of every image the model sees. Claude silently shrinks an image that needs more
# than 4784 patches of 28x28 px, which would make coordinates read from crops too small.
MAX_IMAGE_SIDE = 1900
PATCH = 28
MAX_PATCHES = 4784
# The CLI turns a PNG above about 500 kB into a lossy JPEG. 16 grey levels keep every crop below that.
MAX_IMAGE_BYTES = 500_000
GREY_LEVELS = 16

MODELS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5")
RUNS_PER_MODEL = 5
EFFORT = "high"
MAX_TURNS = 30
MAX_BUDGET_USD = 15
RUN_TIMEOUT_S = 3600
SERVER_NAME = "takeoff"
TOOLS = ("mcp__takeoff__crop_image", "mcp__takeoff__run_python")


def plan_path(level: int) -> Path:
    return habs_sheet(SHEETS[PLAN_NAMES[level]])


def feet_per_unit(level: int) -> tuple[float, float]:
    """Feet per normalized unit (0..1000) along x and y on the plan of `level`."""
    width, height = PLAN_SIZES[level]
    return width / 1000 / PX_PER_FOOT, height / 1000 / PX_PER_FOOT


def sqft_per_square_unit(level: int) -> float:
    fx, fy = feet_per_unit(level)
    return fx * fy
