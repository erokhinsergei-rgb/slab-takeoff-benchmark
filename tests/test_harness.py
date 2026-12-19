import asyncio
import base64
import io
import json
import sys
import time

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageChops

from takeoff import config, grading, images, report, run, sandbox, transcript, until_done

MODEL = "claude-haiku-5-5"
INIT = {"type": "system", "subtype": "init", "tools": list(config.TOOLS), "model": MODEL}


def assistant(message_id, *blocks, model=MODEL):
    return {"type": "assistant", "message": {"id": message_id, "model": model, "content": list(blocks)}}


def text(value):
    return {"type": "text", "text": value}


def tool_use(number):
    return {"type": "tool_use", "id": f"t{number}", "name": config.TOOLS[0], "input": {}}


def result(subtype="success", body="", **extra):
    return {"type": "result", "subtype": subtype, "is_error": subtype != "success", "result": body, **extra}


def limit_event(status="rejected", resets_at=1_800_000_000):
    info = {"status": status, "resetsAt": resets_at, "rateLimitType": "five_hour"}
    return {"type": "rate_limit_event", "rate_limit_info": info}


def answer_text():
    return f"Here it is.\n```json\n{json.dumps(grading.reference())}\n```"


@pytest.fixture
def results(tmp_path, monkeypatch):
    """Redirect every result file to a temp folder."""
    monkeypatch.setattr(config, "RESULTS", tmp_path)
    monkeypatch.setattr(config, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(report, "SUMMARY", tmp_path / "summary.md")
    return tmp_path


def save_run(events, number=1, model=MODEL, prompt=None, effort=config.EFFORT):
    folder = run.run_dir(model, number)
    folder.mkdir(parents=True)
    (folder / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    (folder / "prompt.md").write_text(config.PROMPT_FILE.read_text() if prompt is None else prompt)
    (folder / "effort.txt").write_text(effort + "\n")
    return folder


# --- sandbox -------------------------------------------------------------------------------------


def test_sandbox_runs_numpy_and_shapely():
    out = sandbox.run_python("import numpy, shapely; print(int(numpy.ones((200, 200)).sum()), shapely.box(0, 0, 2, 3).area)")
    assert out == "40000 6.0"


@pytest.mark.parametrize("path", [config.GOLDEN_AREAS, config.plan_path(0), config.ROOT / "README.md", "/etc/passwd"])
def test_sandbox_has_no_file_access(path):
    assert "FileNotFoundError" in sandbox.run_python(f"print(open({str(path)!r}, 'rb').read(10))")


def test_sandbox_has_no_network():
    out = sandbox.run_python("import socket; socket.create_connection(('1.1.1.1', 80), timeout=3); print('connected')")
    assert "connected" not in out and "unreachable" in out


def test_sandbox_cannot_write_outside_tmp():
    assert "OSError" in sandbox.run_python("open('/usr/x', 'w')")
    assert sandbox.run_python("open('x', 'w').write('ok'); print(open('/tmp/x').read())") == "ok"
    assert "FileNotFoundError" in sandbox.run_python("open('/tmp/x')")  # nothing is kept between calls


def test_sandbox_environment_is_empty(monkeypatch):
    monkeypatch.setenv("SECRET_TOKEN", "hunter2")
    assert "hunter2" not in sandbox.run_python("import os; print(dict(os.environ))")


def test_sandbox_limits():
    assert "time limit" in sandbox.run_python("while True: pass", timeout=1)
    assert "MemoryError" in sandbox.run_python("bytearray(5 * 10**9)")
    out = sandbox.run_python("print('x' * 100_000)")
    assert len(out) < sandbox.MAX_OUTPUT_CHARS + 100 and "output cut" in out


# --- images --------------------------------------------------------------------------------------


def test_small_crop_is_native():
    note, image = images.crop(config.PLAN_NAMES[1], 300, 400, 350, 450)
    sheet = images.load_sheet(config.plan_path(1))
    box = images.pixel_box(sheet.size, (300, 400, 350, 450))
    assert "native resolution" in note
    assert image.tobytes() == sheet.crop(box).tobytes()


def test_large_crop_is_downscaled():
    note, image = images.crop(config.PLAN_NAMES[1], 0, 0, 1000, 1000)
    assert image.size == (1900, 1465)
    assert "17683 x 13632 px" in note and "1 image px = 9.307 sheet px" in note


@pytest.mark.parametrize("region", [(500, 0, 400, 10), (0, 0, 0, 10), (-5, 0, 10, 10), (0, 0, 1001, 10), (0, float("nan"), 1, 1)])
def test_bad_regions_are_refused(region):
    with pytest.raises(ValueError, match="region"):
        images.crop(config.PLAN_NAMES[1], *region)


def test_images_stay_under_the_size_claude_shrinks():
    side = config.MAX_IMAGE_SIDE
    assert images.patches((side, side)) <= config.MAX_PATCHES
    for item in run.user_message()["message"]["content"]:
        if item["type"] == "image":
            size = Image.open(io.BytesIO(base64.b64decode(item["source"]["data"]))).size
            assert max(size) == side and images.patches(size) <= config.MAX_PATCHES


@pytest.mark.parametrize(
    "crop",
    [
        ("fw_07_South Elevation.png", 446, 223, 776, 553),  # the two largest of a 567-crop survey
        ("fw_07_South Elevation.png", 520, 260, 740, 480),
        ("fw_04_First Floor Plan.png", 155, 225, 540, 715),
    ],
)
def test_dense_crops_stay_under_the_size_the_cli_recompresses(crop):
    _, image = images.crop(*crop)
    data = images.png_bytes(image)
    assert len(data) < config.MAX_IMAGE_BYTES
    decoded = Image.open(io.BytesIO(data)).convert("L")
    assert decoded.size == image.size
    assert ImageChops.difference(decoded, image).getextrema()[1] <= 9  # half a step of 16 grey levels


def test_both_tools_work_over_mcp_stdio():
    server = run.mcp_config()["mcpServers"][config.SERVER_NAME]

    async def session():
        params = StdioServerParameters(command=server["command"], args=server["args"], env=server["env"])
        async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            tools = await client.list_tools()
            region = {"image": config.PLAN_NAMES[0], "x0": 200, "y0": 250, "x1": 300, "y1": 350}
            crop = await client.call_tool("crop_image", region)
            refused = await client.call_tool("crop_image", {**region, "image": config.habs_sheet(9).name})
            code = await client.call_tool("run_python", {"code": "print(6 * 7)"})
            return tools, crop, refused, code

    tools, crop, refused, code = asyncio.run(session())
    assert {f"mcp__{config.SERVER_NAME}__{t.name}" for t in tools.tools} == set(config.TOOLS)
    assert [c.type for c in crop.content] == ["text", "image"]
    assert Image.open(io.BytesIO(base64.b64decode(crop.content[1].data))).size == (1769, 1364)
    assert "unknown image" in refused.content[0].text
    assert code.content[0].text == "42"


# --- transcripts ---------------------------------------------------------------------------------


def test_finished_run_is_scored():
    info = transcript.classify([INIT, assistant("a", text(answer_text())), result(body=answer_text())], MODEL)
    assert (info["status"], info["outcome"]) == ("scored", "finished")


def test_turns_are_replies_not_tool_calls():
    events = [INIT, assistant("a", tool_use(1)), assistant("a", tool_use(2)), assistant("a", tool_use(3))]
    events += [assistant("b", text(answer_text())), result(body=answer_text(), num_turns=4)]
    assert transcript.classify(events)["turns"] == 2


@pytest.mark.parametrize(
    "events",
    [
        [],
        [result("error_during_execution")],
        [{**INIT, "tools": []}, result(body=answer_text())],
        [{**INIT, "tools": [*config.TOOLS, "Bash"]}, result(body=answer_text())],
        [INIT, result("error_during_execution")],
        [INIT, assistant("a", tool_use(1))],  # the CLI died
        [INIT, {**result(body="API Error: 500"), "is_error": True}],
        [INIT, assistant("a", text("x"), model="claude-opus-5-5"), result(body=answer_text())],
    ],
)
def test_harness_errors_are_not_scored(events):
    assert transcript.classify(events, MODEL)["status"] == "harness_error"


@pytest.mark.parametrize("subtype", ["error_max_turns", "error_max_budget_usd", "error_timeout"])
def test_run_limits_score_0(results, subtype):
    # Even with a draft answer in an earlier message.
    folder = save_run([INIT, assistant("a", text(answer_text())), assistant("b", tool_use(1)), result(subtype)])
    graded = run.evaluate(folder)
    assert graded["status"] == "scored" and graded["score"] == 0 and graded["mape"] == 1


def test_finished_without_json_scores_0(results):
    graded = run.evaluate(save_run([INIT, assistant("a", text("I cannot.")), result(body="I cannot.")]))
    assert graded["status"] == "scored" and graded["score"] == 0


def test_cli_timeout_becomes_a_time_limit(tmp_path):
    out = tmp_path / "out.jsonl"
    script = f"import time; print({json.dumps(json.dumps(INIT))}, flush=True); time.sleep(60)"
    run.run_cli([sys.executable, "-c", script], b"", out, tmp_path / "err.txt", timeout=2)
    info = transcript.classify(transcript.load(out))
    assert (info["status"], info["outcome"]) == ("scored", "time limit")


def test_json_in_an_earlier_block_of_the_last_message_counts():
    events = [INIT, assistant("a", text(answer_text())), assistant("a", text("Done.")), result(body="Done.")]
    assert transcript.classify(events)["outcome"] == "finished"
    assert grading.parse_answer(transcript.final_text(events)) == grading.reference()


def test_subscription_limit_is_not_scored():
    info = transcript.classify([INIT, limit_event(), result("error_during_execution")])
    assert info["status"] == "limit" and info["resets_at"] == 1_800_000_000
    for wording in ("You've hit your limit · resets 3pm", "Claude usage limit reached.", "You've hit your weekly limit"):
        assert transcript.classify([INIT, {**result(body=wording), "is_error": True}])["status"] == "limit"
        assert transcript.classify([INIT, result(body=wording)])["status"] == "limit"


def test_allowed_events_do_not_matter():
    events = [INIT, limit_event("allowed"), limit_event("allowed_warning"), result("error_max_turns")]
    assert transcript.classify(events)["status"] == "scored"


def test_finished_run_is_scored_even_after_a_rejection():
    assert transcript.classify([INIT, limit_event(), result(body=answer_text())])["status"] == "scored"


# --- runner --------------------------------------------------------------------------------------


def test_cli_gets_the_turn_limit_and_the_effort():
    command = run.cli_command(MODEL)

    def value(flag):
        return command[command.index(flag) + 1]

    assert value("--max-turns") == "30" and value("--effort") == "high" and value("--max-budget-usd") == "15"
    assert value("--model") == MODEL and value("--tools") == "" and value("--setting-sources") == ""
    assert value("--allowedTools") == "mcp__takeoff__crop_image,mcp__takeoff__run_python"


def test_child_environment(monkeypatch):
    monkeypatch.setenv("CLAUDE_EFFORT", "low")
    monkeypatch.setenv("CLAUDECODE", "1")
    env = run.child_env()
    assert {k: v for k, v in env.items() if k.startswith("CLAUDE")} == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    assert env["MAX_MCP_OUTPUT_TOKENS"] == "100000" and env["MCP_TIMEOUT"] == "60000" and "PATH" in env


def test_published_transcripts_hold_no_images_or_private_data():
    from pathlib import Path

    event = {
        "type": "user",
        "session_id": "s",
        "path": f"{Path.home()}/x",
        "source": {"type": "base64", "media_type": "image/png", "data": "A" * 5000},
        "rate_limit_info": {"status": "allowed", "resetsAt": 1, "rateLimitType": "five_hour", "utilization": 0.4},
    }
    clean = json.dumps(run.clean_event(event))
    assert "AAAA" not in clean and "image removed" in clean
    assert str(Path.home()) not in clean and "session_id" not in clean and "utilization" not in clean


def test_report_separates_harness_failures_from_bad_answers(results):
    bad = {**grading.reference(), "floor_1_sqft": 5000.0}
    body = f"```json\n{json.dumps(bad)}\n```"
    runs = [
        run.evaluate(save_run([INIT, assistant("a", text(body)), result(body=body)], 1)),
        run.evaluate(save_run([INIT, result("error_max_turns")], 2)),
        run.evaluate(save_run([INIT, result("error_during_execution")], 3)),
        run.evaluate(save_run([limit_event()], 4)),
    ]
    summary = report.render_summary(runs)
    scored, failed = summary.split("## Not scored")
    assert f"| {MODEL} | 2 | 37.5 |" in scored  # 75 and 0, without the two failures
    assert "(area ≠ drawing)" in scored and "turn limit" in scored
    assert f"{MODEL}_run3 | harness_error" in failed and f"{MODEL}_run4 | limit" in failed
    assert "**Reference**" in scored


@pytest.mark.parametrize("change", [{"prompt": "old prompt"}, {"effort": "medium"}])
def test_stale_runs_are_refused(results, change):
    save_run([INIT, result(body=answer_text())], **change)
    with pytest.raises(SystemExit, match="Refusing to mix runs"):
        run.main(["--report-only"])


def test_report_only_regrades(results):
    save_run([INIT, assistant("a", text(answer_text())), result(body=answer_text())])
    assert run.main(["--report-only"]) == 0
    assert json.loads((run.run_dir(MODEL, 1) / "result.json").read_text())["score"] == 100
    assert len(list((results / "overlays").glob("*.png"))) == 4
    assert "100.0" in report.SUMMARY.read_text()


def fake_runs(monkeypatch, statuses):
    """Replace the CLI by a list of outcomes; returns the list of runs that were started."""
    started = []

    def run_once(model, number, stdin):
        started.append((model, number))
        status = statuses[len(started) - 1]
        folder = run.run_dir(model, number)
        folder.mkdir(parents=True, exist_ok=True)
        outcome = {"status": status, "outcome": status, "score": 0.0, "turns": 1, "minutes": 1.0, "cost_usd": 0.0}
        (folder / "result.json").write_text(json.dumps(outcome))
        return outcome

    monkeypatch.setattr(run, "run_once", run_once)
    monkeypatch.setattr(run, "user_message", dict)
    return started


def test_queue_stops_at_the_subscription_limit(results, monkeypatch):
    started = fake_runs(monkeypatch, ["scored", "limit", "scored"])
    assert run.execute(["m"], 3) == 3
    assert started == [("m", 1), ("m", 2)]


def test_queue_goes_on_after_a_harness_error_and_resumes(results, monkeypatch):
    started = fake_runs(monkeypatch, ["scored", "harness_error", "scored", "scored"])
    assert run.execute(["m"], 3) == 1
    assert run.execute(["m"], 3) == 0
    assert started == [("m", 1), ("m", 2), ("m", 3), ("m", 2)]


def test_only_one_runner_at_a_time(results):
    with run.runner_lock() as first, run.runner_lock() as second:
        assert first and not second


# --- until_done ----------------------------------------------------------------------------------


def test_wake_times():
    assert until_done.wake_time(1000, run.EXIT_LIMIT, 5000) == 5000 + 120
    assert until_done.wake_time(1000, run.EXIT_LIMIT, None) == 1000 + 30 * 60
    assert until_done.wake_time(1000, run.EXIT_UNSCORED, None) == 1000 + 10 * 60
    assert until_done.wake_time(9000, run.EXIT_LIMIT, 5000) == 9000  # the reset has already passed


def test_reset_time_comes_from_the_stopped_run(results):
    run.evaluate(save_run([INIT, limit_event(resets_at=777), result("error_during_execution")]))
    assert until_done.last_reset([MODEL], 2) == 777
    assert until_done.last_reset(["other"], 2) is None


def test_until_done_gives_up_without_progress(results, monkeypatch):
    rounds, naps = [], []

    class Done:
        returncode = 1

    monkeypatch.setattr(until_done.subprocess, "run", lambda *a, **k: rounds.append(a) or Done)
    monkeypatch.setattr(until_done, "sleep_until", lambda wake: naps.append(wake - time.time()))
    assert until_done.main(["--models", "m", "--runs", "1"]) == 1
    assert len(rounds) == until_done.MAX_IDLE_ROUNDS
    assert all(abs(nap - 600) < 5 for nap in naps)


def test_sleep_follows_the_wall_clock(monkeypatch):
    clock, naps = [1000.0], []

    def nap(seconds):  # the machine is suspended for ten minutes during the second nap
        naps.append(seconds)
        clock[0] += seconds + (600 if len(naps) == 2 else 0)

    monkeypatch.setattr(until_done.time, "time", lambda: clock[0])
    monkeypatch.setattr(until_done.time, "sleep", nap)
    until_done.sleep_until(1000 + 630)
    assert naps == [30, 30]


def test_until_done_stops_when_everything_is_scored(results, monkeypatch):
    class Done:
        returncode = 0

    monkeypatch.setattr(until_done.subprocess, "run", lambda *a, **k: Done)
    monkeypatch.setattr(until_done, "scored_count", lambda models, runs: 1)
    assert until_done.main(["--models", "m", "--runs", "1"]) == 0
