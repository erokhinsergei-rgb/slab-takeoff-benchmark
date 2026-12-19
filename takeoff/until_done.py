"""Repeat the runner until every run is scored. Takes the same arguments as `takeoff.run`.

    setsid nohup uv run python -m takeoff.until_done > results/until_done.log 2>&1 &

After a subscription limit it sleeps until the reset time plus 2 minutes, or 30 minutes when the
reset time is unknown; after other failures 10 minutes. It gives up after 5 rounds in a row that
scored nothing new.
"""

from __future__ import annotations

import subprocess
import sys
import time

from . import config, run, transcript

MARGIN_S = 120
UNKNOWN_RESET_S = 30 * 60
FAILURE_S = 10 * 60
MAX_IDLE_ROUNDS = 5
NAP_S = 30


def wake_time(now: float, code: int, resets_at: float | None) -> float:
    """Epoch seconds at which to start the next round."""
    if code != run.EXIT_LIMIT:
        return now + FAILURE_S
    if resets_at is None:
        return now + UNKNOWN_RESET_S
    return max(now, resets_at + MARGIN_S)


def sleep_until(wake: float) -> None:
    """Sleep in short naps against the wall clock.

    One long sleep would stop counting while the machine (or the WSL VM) is suspended and wake late.
    """
    while (left := wake - time.time()) > 0:
        time.sleep(min(left, NAP_S))


def scored_count(models: list[str], runs: int) -> int:
    return sum(run.is_scored(m, n) for m, n in run.queue(models, runs))


def last_reset(models: list[str], runs: int) -> float | None:
    """Reset time of the limit that stopped the queue."""
    results = [run.saved_result(run.run_dir(m, n)) for m, n in run.queue(models, runs)]
    times = [r["resets_at"] for r in results if r.get("status") == transcript.LIMIT and r.get("resets_at")]
    return max(times, default=None)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    args = run.argument_parser().parse_args(argv)
    idle = 0
    before = scored_count(args.models, args.runs)
    while True:
        with run.runner_lock(wait=True):
            pass  # a runner that was already going has finished
        code = subprocess.run([sys.executable, "-m", "takeoff.run", *argv], cwd=config.ROOT).returncode
        scored = scored_count(args.models, args.runs)
        total = len(args.models) * args.runs
        run.log(f"round finished with exit code {code}: {scored} of {total} runs scored")
        if scored == total or args.report_only:
            return code
        idle = 0 if scored > before else idle + 1
        before = scored
        if idle >= MAX_IDLE_ROUNDS:
            run.log(f"giving up after {idle} rounds without progress")
            return 1
        if code == run.EXIT_BUSY:
            continue  # wait for that runner, not for the clock
        wake = wake_time(time.time(), code, last_reset(args.models, args.runs) if code == run.EXIT_LIMIT else None)
        run.log(f"sleeping until {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(wake))}")
        sleep_until(wake)


if __name__ == "__main__":
    raise SystemExit(main())
