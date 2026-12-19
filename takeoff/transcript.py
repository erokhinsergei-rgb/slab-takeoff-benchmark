"""Read a saved CLI transcript and decide what it means. Grading happens elsewhere.

Status of a run:
- scored         finished, or stopped by the turn, budget or time limit (which scores 0)
- limit          the subscription limit got in the way; rerun after the reset
- harness_error  the CLI or the tools failed; says nothing about the model
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from .config import TOOLS
from .grading import JSON_BLOCK

SCORED, LIMIT, HARNESS_ERROR = "scored", "limit", "harness_error"

RUN_LIMITS = {
    "error_max_turns": "turn limit",
    "error_max_budget_usd": "budget limit",
    "error_timeout": "time limit",
}
LIMIT_WORDING = re.compile(
    r"(?:hit|reached|exceeded) your (?:[\w-]+ ){0,3}limit"
    r"|(?:usage|session|weekly|5-hour|rate) limit (?:reached|exceeded|hit)"
    r"|out of (?:extra )?usage",
    re.IGNORECASE,
)


def load(path: Path) -> list[dict]:
    events = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue  # a line cut short by a kill
        if isinstance(event, dict):
            events.append(event)
    return events


def _last(events: Iterable[dict], kind: str) -> dict | None:
    return next((e for e in reversed(list(events)) if e.get("type") == kind), None)


def assistant_messages(events: list[dict]) -> dict[str, list[dict]]:
    """Content blocks by message id. The CLI sends one event per block, so ids repeat."""
    messages: dict[str, list[dict]] = {}
    for event in events:
        message = event.get("message")
        if event.get("type") == "assistant" and isinstance(message, dict):
            if message.get("model") == "<synthetic>":  # text made up by the CLI, such as error notes
                continue
            content = message.get("content")
            messages.setdefault(message.get("id"), []).extend(content if isinstance(content, list) else [])
    return messages


def final_text(events: list[dict]) -> str:
    result = _last(events, "result") or {}
    text = result.get("result") or ""
    if JSON_BLOCK.search(text):
        return text
    # `result` holds only the last text block; the json may sit in an earlier block of that message.
    messages = list(assistant_messages(events).values())
    joined = "\n\n".join(b.get("text", "") for b in messages[-1] if b.get("type") == "text") if messages else ""
    return joined if JSON_BLOCK.search(joined) else text or joined


def rejection(events: list[dict]) -> dict | None:
    for event in reversed(events):
        info = event.get("rate_limit_info")
        if event.get("type") == "rate_limit_event" and isinstance(info, dict) and info.get("status") == "rejected":
            return info
    return None


def classify(events: list[dict], model: str | None = None) -> dict:
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
    result = _last(events, "result")
    messages = assistant_messages(events)
    text = final_text(events)
    subtype = (result or {}).get("subtype")
    rejected = rejection(events)
    models = sorted(
        {e["message"].get("model") for e in events if e.get("type") == "assistant" and isinstance(e.get("message"), dict)}
        - {None, "<synthetic>"}
    )
    info = {
        "status": HARNESS_ERROR,
        "outcome": "",
        "turns": len(messages),
        "minutes": round((result or {}).get("duration_ms", 0) / 60000, 2),
        "cost_usd": round((result or {}).get("total_cost_usd") or 0, 4),
        "models": models,
        "cli_version": (init or {}).get("claude_code_version"),
    }

    def decided(status: str, outcome: str, **extra) -> dict:
        return {**info, "status": status, "outcome": outcome, **extra}

    def limited() -> dict:
        reset = (rejected or {}).get("resetsAt")
        return decided(LIMIT, "subscription limit", resets_at=reset, limit_type=(rejected or {}).get("rateLimitType"))

    if init is None:
        return limited() if rejected else decided(HARNESS_ERROR, "no init event")
    if set(init.get("tools") or []) != set(TOOLS):
        return decided(HARNESS_ERROR, f"wrong tool set: {sorted(init.get('tools') or [])}")
    if model and any(not m.startswith(model) for m in models):
        return decided(HARNESS_ERROR, f"answered by another model: {models}")

    finished = subtype == "success" and not (result or {}).get("is_error")
    if finished and JSON_BLOCK.search(text):
        return decided(SCORED, "finished")
    if rejected or (subtype not in RUN_LIMITS and LIMIT_WORDING.search(text)):
        return limited()
    if subtype in RUN_LIMITS:
        return decided(SCORED, RUN_LIMITS[subtype])
    if finished:
        return decided(SCORED, "no json block")
    return decided(HARNESS_ERROR, f"CLI error: {subtype or 'no result event'} {text[:200]}".strip())
