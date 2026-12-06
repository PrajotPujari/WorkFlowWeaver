"""Workflow scheduling: one-time, repeating (every N minutes) and daily runs, saved to disk.

A background loop wakes every few seconds and starts any due schedule through the normal run path,
so scheduled runs get the same live events, retries, rollback, reports and Langfuse traces.
"""
import asyncio
import json
import time
import uuid
from datetime import datetime, timedelta

from app import config, runs

FILE = config.ROOT / "backend" / "data" / "schedules.json"
FILE.parent.mkdir(parents=True, exist_ok=True)

TICK_SECONDS = 10
MISSED_GRACE_SECONDS = 3600  # a slot missed by more than this (server was off) is skipped, not run late
MIN_INTERVAL_MINUTES = 1


def _load() -> list[dict]:
    if FILE.exists():
        try:
            return json.loads(FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


SCHEDULES: list[dict] = _load()


def _save() -> None:
    FILE.write_text(json.dumps(SCHEDULES, indent=2), encoding="utf-8")


def next_daily(time_of_day: str, after: float) -> float:
    """Next occurrence of HH:MM (server local time) strictly after the given moment."""
    hh, mm = (int(x) for x in time_of_day.split(":"))
    candidate = datetime.fromtimestamp(after).replace(hour=hh, minute=mm, second=0, microsecond=0)
    if candidate.timestamp() <= after:
        candidate += timedelta(days=1)
    return candidate.timestamp()


def first_run(kind: str, run_at, interval_minutes, time_of_day, now: float) -> float:
    if kind == "once":
        if not run_at or run_at <= now:
            raise ValueError("Pick a time in the future.")
        return float(run_at)
    if kind == "interval":
        if not interval_minutes or interval_minutes < MIN_INTERVAL_MINUTES:
            raise ValueError("The repeat interval must be at least 1 minute.")
        return now + interval_minutes * 60
    if kind == "daily":
        try:
            return next_daily(time_of_day or "", now)
        except (ValueError, TypeError):
            raise ValueError("Use a time like 09:30.")
    raise ValueError("Unknown schedule type.")


def create(name: str, request: str, kind: str, run_at=None, interval_minutes=None,
           time_of_day=None, template_id: str | None = None) -> dict:
    now = time.time()
    s = {
        "id": uuid.uuid4().hex[:8],
        "name": name.strip() or "Scheduled workflow",
        "request": request,
        "template_id": template_id,
        "kind": kind,
        "run_at": run_at,
        "interval_minutes": interval_minutes,
        "time_of_day": time_of_day,
        "enabled": True,
        "next_run": first_run(kind, run_at, interval_minutes, time_of_day, now),
        "last_run": None,
        "last_run_id": None,
        "created": now,
    }
    SCHEDULES.append(s)
    _save()
    return s


def view(s: dict) -> dict:
    """A schedule plus the status of its most recent run."""
    out = dict(s)
    rid = s.get("last_run_id")
    if rid:
        report = runs.load_report(rid)
        out["last_status"] = report["status"] if report else "running"
    else:
        out["last_status"] = None
    return out


def list_all() -> list[dict]:
    return [view(s) for s in sorted(SCHEDULES, key=lambda x: x["created"], reverse=True)]


def get(schedule_id: str) -> dict:
    for s in SCHEDULES:
        if s["id"] == schedule_id:
            return s
    raise KeyError(schedule_id)


def _advance(s: dict, now: float) -> None:
    """Move a schedule to its next slot (or switch it off if it was one-time)."""
    if s["kind"] == "once":
        s["enabled"] = False
        s["next_run"] = None
    elif s["kind"] == "interval":
        s["next_run"] = now + s["interval_minutes"] * 60
    else:
        s["next_run"] = next_daily(s["time_of_day"], now)


def _trigger(s: dict, now: float):
    run = runs.start(s["request"], s.get("template_id"), trigger="scheduled", schedule_id=s["id"])
    s["last_run"] = now
    s["last_run_id"] = run.id
    return run


def _still_running(s: dict) -> bool:
    run = runs.get_run(s.get("last_run_id") or "")
    return bool(run and run.report is None)


def tick(now: float | None = None) -> None:
    """Start every schedule that is due. Safe to call repeatedly."""
    now = now or time.time()
    changed = False
    for s in SCHEDULES:
        if not s["enabled"] or s["next_run"] is None or s["next_run"] > now:
            continue
        if now - s["next_run"] > MISSED_GRACE_SECONDS:
            _advance(s, now)  # missed while the server was off: skip to the next slot
            changed = True
            continue
        if _still_running(s):
            continue  # never overlap two runs of the same schedule
        _trigger(s, now)
        _advance(s, now)
        changed = True
    if changed:
        _save()


def set_enabled(schedule_id: str, enabled: bool) -> dict:
    s = get(schedule_id)
    now = time.time()
    if enabled:
        if s["kind"] == "once":
            if s["next_run"] is None or s["next_run"] <= now:
                raise ValueError("This one-time schedule has already passed. Create a new one.")
        else:
            _advance(s, now)  # resume from the next slot, not from where it was paused
    s["enabled"] = enabled
    _save()
    return s


def delete(schedule_id: str) -> None:
    s = get(schedule_id)
    SCHEDULES.remove(s)
    _save()


def run_now(schedule_id: str):
    """Start a schedule's workflow immediately without changing its timing."""
    s = get(schedule_id)
    run = _trigger(s, time.time())
    _save()
    return run


async def loop() -> None:
    while True:
        try:
            tick()
        except Exception as exc:  # the scheduler must never die because of one bad tick
            print(f"[scheduler] {type(exc).__name__}: {exc}")
        await asyncio.sleep(TICK_SECONDS)