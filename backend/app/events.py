"""Run-scoped event log. Every node calls emit(); Phase 5 will stream these over SSE."""
import asyncio
import contextvars
import time
from dataclasses import dataclass, field

_current: contextvars.ContextVar = contextvars.ContextVar("run_log", default=None)


@dataclass
class RunLog:
    run_id: str
    events: list = field(default_factory=list)
    queue: asyncio.Queue | None = None  # set by the API layer to stream events


def start_run(run_id: str, queue: asyncio.Queue | None = None, log: RunLog | None = None) -> RunLog:
    log = log or RunLog(run_id, queue=queue)
    _current.set(log)
    return log


def emit(event_type: str, message: str, **data) -> dict:
    event = {"ts": time.time(), "type": event_type, "message": message, **data}
    log = _current.get()
    if log:
        log.events.append(event)
        if log.queue:
            log.queue.put_nowait(event)
    print(f"[{event_type}] {message}")
    return event


def current_events() -> list:
    log = _current.get()
    return list(log.events) if log else []