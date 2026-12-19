"""Run the benchmark through the Claude Code CLI and grade it.

    uv run python -m takeoff.run                                  all models, 5 runs each
    uv run python -m takeoff.run --models claude-haiku-5-5 --runs 1
    uv run python -m takeoff.run --report-only                    regrade the saved transcripts

Runs that are already scored are kept. Exit codes: 0 every run is scored, 1 some runs failed for
reasons that say nothing about the model, 3 the subscription limit stopped the queue, 4 another
runner is active.
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import fcntl
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from . import config, grading, render, report, transcript
from .images import fit, load_sheet, png_bytes

EXIT_OK, EXIT_UNSCORED, EXIT_LIMIT, EXIT_BUSY = 0, 1, 3, 4


def log(message: str) -> None:
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {message}", flush=True)


# --- what the model gets -------------------------------------------------------------------------


def user_message() -> dict:
    """Seven labelled overviews in sorted order, then the prompt."""
    content: list[dict] = []
    for name in sorted(config.SHEETS):
        overview = fit(load_sheet(config.habs_sheet(config.SHEETS[name])))
        data = base64.b64encode(png_bytes(overview)).decode("ascii")
        content.append({"type": "text", "text": f"Drawing: {name} (downscaled overview)"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}})
    content.append({"type": "text", "text": config.PROMPT_FILE.read_text()})
    return {"type": "user", "message": {"role": "user", "content": content}}


def mcp_config() -> dict:
    return {
        "mcpServers": {
            config.SERVER_NAME: {
                "type": "stdio",
                "command": sys.executable,
                "args": ["-m", "takeoff.server"],
                "env": {"PYTHONPATH": str(config.ROOT)},
            }
        }
    }


def cli_command(model: str, effort: str = config.EFFORT) -> list[str]:
    return [
        "claude", "-p",
        "--model", model,
        "--input-format", "stream-json",
        "--output-format", "stream-json",
        "--verbose",
        "--system-prompt", config.SYSTEM_PROMPT,
        "--tools", "",
        "--setting-sources", "",
        "--disable-slash-commands",
        "--strict-mcp-config",
        "--mcp-config", json.dumps(mcp_config()),
        "--allowedTools", ",".join(config.TOOLS),
        "--no-session-persistence",
        "--max-turns", str(config.MAX_TURNS),
        "--max-budget-usd", str(config.MAX_BUDGET_USD),
        "--effort", effort,
    ]  # fmt: skip


def child_env() -> dict[str, str]:
    """No CLAUDE* variable of the calling shell may leak into a run."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", MAX_MCP_OUTPUT_TOKENS="100000", MCP_TIMEOUT="60000")
    return env


# --- one run -------------------------------------------------------------------------------------


def _without_images(value):
    """Replace base64 images by a hash: the crops can be made again from the tool arguments."""
    if isinstance(value, dict):
        data = value.get("data")
        if isinstance(data, str) and len(data) > 2000 and ("media_type" in value or "mimeType" in value):
            digest = hashlib.sha256(data.encode()).hexdigest()[:16]
            return {**value, "data": f"[image removed, {len(data)} base64 chars, sha256 {digest}]"}
        return {k: _without_images(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_without_images(v) for v in value]
    return value


PRIVATE_KEYS = {
    "session_id", "uuid", "request_id", "messaging_socket_path", "memory_paths", "apiKeySource",
    "account", "email", "organization",
}  # fmt: skip
LIMIT_KEYS = ("status", "resetsAt", "rateLimitType")


def clean_event(event: dict) -> dict:
    """An event fit for publishing: no images, no account details, no local user name."""
    event = {k: v for k, v in _without_images(event).items() if k not in PRIVATE_KEYS}
    if isinstance(event.get("rate_limit_info"), dict):
        event["rate_limit_info"] = {k: v for k, v in event["rate_limit_info"].items() if k in LIMIT_KEYS}
    home = str(Path.home())
    return json.loads(json.dumps(event).replace(home, "~"))


def save_transcript(raw: Path, target: Path) -> None:
    with target.open("w", encoding="utf-8") as out:
        for event in transcript.load(raw):
            out.write(json.dumps(clean_event(event), ensure_ascii=False) + "\n")
    raw.unlink()


def _stop(process: subprocess.Popen) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, sig)
        try:
            process.wait(timeout=10)
            return
        except subprocess.TimeoutExpired:
            continue


def run_cli(
    command: list[str], stdin: bytes, out: Path, err: Path, timeout: float = config.RUN_TIMEOUT_S
) -> None:
    """Run the CLI in an empty temp folder. A timeout is recorded as a result event."""
    started = time.monotonic()
    with (
        tempfile.TemporaryDirectory(prefix="takeoff-") as cwd,
        tempfile.TemporaryFile() as source,
        out.open("wb") as stdout,
        err.open("wb") as stderr,
    ):
        source.write(stdin)
        source.seek(0)
        process = subprocess.Popen(
            command, stdin=source, stdout=stdout, stderr=stderr, cwd=cwd, env=child_env(), start_new_session=True
        )
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            if process.poll() is None:
                _stop(process)
    if timed_out:
        event = {
            "type": "result",
            "subtype": "error_timeout",
            "is_error": True,
            "duration_ms": round((time.monotonic() - started) * 1000),
            "result": "",
        }
        with out.open("ab") as stdout:
            stdout.write(b"\n" + json.dumps(event).encode() + b"\n")


def run_dir(model: str, number: int) -> Path:
    return config.RUNS / f"{model}_run{number}"


def evaluate(folder: Path) -> dict:
    """Classify and grade one saved transcript; rewrites result.json, answer.md and the overlays."""
    model, _, number = folder.name.rpartition("_run")
    events = transcript.load(folder / "transcript.jsonl")
    info = transcript.classify(events, model)
    text = transcript.final_text(events)
    (folder / "answer.md").write_text(text.rstrip() + "\n" if text else "")
    result = {"run": folder.name, "model": model, "number": int(number), **info}
    overlays = {level: config.RESULTS / "overlays" / f"{folder.name}_level_{level}.png" for level in config.LEVELS}
    for path in overlays.values():
        path.unlink(missing_ok=True)
    if info["status"] == transcript.SCORED:
        answer = grading.parse_answer(text) if info["outcome"] == "finished" else None
        result["answered"] = answer is not None
        result.update(grading.grade(answer))
        for level, path in overlays.items():
            if answer is not None:
                render.save_png(render.overlay(answer, level), path)
    (folder / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def run_once(model: str, number: int, stdin: bytes) -> dict:
    folder = run_dir(model, number)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.iterdir():
        old.unlink()
    (folder / "prompt.md").write_text(config.PROMPT_FILE.read_text())
    (folder / "effort.txt").write_text(config.EFFORT + "\n")
    raw = folder / "transcript.raw.jsonl"
    run_cli(cli_command(model), stdin, raw, folder / "stderr.txt")
    save_transcript(raw, folder / "transcript.jsonl")
    errors = folder / "stderr.txt"
    errors.write_text(errors.read_text(errors="replace").replace(str(Path.home()), "~"))
    return evaluate(folder)


# --- the queue -----------------------------------------------------------------------------------


def saved_runs() -> list[Path]:
    if not config.RUNS.exists():
        return []
    return sorted(p for p in config.RUNS.iterdir() if (p / "transcript.jsonl").exists())


def stale_runs(folders: list[Path]) -> list[str]:
    """Saved runs made with another prompt or effort."""
    prompt = config.PROMPT_FILE.read_text()
    out = []
    for folder in folders:
        prompt_file, effort_file = folder / "prompt.md", folder / "effort.txt"
        if not prompt_file.exists() or prompt_file.read_text() != prompt:
            out.append(f"{folder.name}: different prompt")
        elif not effort_file.exists() or effort_file.read_text().strip() != config.EFFORT:
            out.append(f"{folder.name}: different effort")
    return out


def saved_result(folder: Path) -> dict:
    path = folder / "result.json"
    return json.loads(path.read_text()) if path.exists() else {}


def is_scored(model: str, number: int) -> bool:
    return saved_result(run_dir(model, number)).get("status") == transcript.SCORED


def queue(models: list[str], runs: int) -> list[tuple[str, int]]:
    """Round by round, so that an early stop leaves every model with a similar number of runs."""
    return [(model, number) for number in range(1, runs + 1) for model in models]


@contextlib.contextmanager
def runner_lock(wait: bool = False) -> Iterator[bool]:
    """Only one runner at a time. Yields False when another one holds the lock."""
    config.RESULTS.mkdir(parents=True, exist_ok=True)
    with (config.RESULTS / ".runner.lock").open("w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
            return
        yield True


def argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--models", nargs="+", default=list(config.MODELS), metavar="MODEL")
    parser.add_argument("--runs", type=int, default=config.RUNS_PER_MODEL, help="runs per model (default %(default)s)")
    parser.add_argument("--report-only", action="store_true", help="regrade the saved transcripts, run nothing")
    return parser


def execute(models: list[str], runs: int) -> int:
    pending = [(m, n) for m, n in queue(models, runs) if not is_scored(m, n)]
    log(f"{len(pending)} of {len(models) * runs} runs to do")
    if not pending:
        return EXIT_OK
    stdin = json.dumps(user_message()).encode() + b"\n"
    code = EXIT_OK
    for model, number in pending:
        log(f"{model} run {number}: started")
        result = run_once(model, number, stdin)
        if result["status"] == transcript.SCORED:
            log(
                f"{model} run {number}: {result['score']:.1f} points ({result['outcome']}), {result['turns']} turns, "
                f"{result['minutes']:.1f} min, ${result['cost_usd']:.2f}"
            )
            continue
        log(f"{model} run {number}: not scored, {result['outcome']}")
        if result["status"] == transcript.LIMIT:
            return EXIT_LIMIT
        code = EXIT_UNSCORED
    return code


def main(argv: list[str] | None = None) -> int:
    args = argument_parser().parse_args(argv)
    with runner_lock() as free:
        if not free:
            log("another runner is active")
            return EXIT_BUSY
        stale = stale_runs(saved_runs())
        if stale:
            raise SystemExit("Refusing to mix runs. Move these out of results/runs first:\n  " + "\n  ".join(stale))
        code = EXIT_OK
        if args.report_only:
            for folder in saved_runs():
                evaluate(folder)
        else:
            code = execute(args.models, args.runs)
        report.write([saved_result(folder) for folder in saved_runs()])
        log(f"wrote {report.SUMMARY.relative_to(config.ROOT)}")
        return code


if __name__ == "__main__":
    raise SystemExit(main())
