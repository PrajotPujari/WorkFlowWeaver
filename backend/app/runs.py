"""Run manager: starts workflows in the background, keeps their event logs, persists reports."""
import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass, field

from langfuse import get_client

from app import config
from app.agent.graph import run_workflow
from app.events import RunLog

REPORT_DIR = config.ROOT / "backend" / "data" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
_ID = re.compile(r"^[a-f0-9]{8}$")


@dataclass
class Run:
    id: str
    request: str
    template_id: str | None
    created: float
    log: RunLog
    report: dict | None = None
    task: asyncio.Task | None = field(default=None, repr=False)
    plan: list[dict] | None = None      # an already-approved plan (skips planning)
    trigger: str = "manual"             # "manual" or "scheduled"
    schedule_id: str | None = None


RUNS: dict[str, Run] = {}


def start(request: str, template_id: str | None = None, plan: list[dict] | None = None,
          trigger: str = "manual", schedule_id: str | None = None) -> Run:
    run_id = uuid.uuid4().hex[:8]
    run = Run(run_id, request, template_id, time.time(), RunLog(run_id),
              plan=plan, trigger=trigger, schedule_id=schedule_id)
    RUNS[run_id] = run
    run.task = asyncio.create_task(_execute(run))
    return run


async def _execute(run: Run) -> None:
    try:
        report = await run_workflow(run.request, run_id=run.id, log=run.log,
                                    plan=run.plan, trigger=run.trigger)
    except Exception as exc:  # the graph itself crashed: still produce a report
        event = {"ts": time.time(), "type": "done", "status": "failed",
                 "message": f"Workflow crashed: {type(exc).__name__}: {exc}"}
        run.log.events.append(event)
        report = {"run_id": run.id, "status": "failed", "request": run.request,
                  "error": str(exc), "steps": [], "rolled_back": [], "events": list(run.log.events)}
    report["template_id"] = run.template_id
    report["created"] = run.created
    report["trigger"] = run.trigger
    report["schedule_id"] = run.schedule_id
    run.report = report
    (REPORT_DIR / f"{run.id}.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    get_client().flush()


def get_run(run_id: str) -> Run | None:
    return RUNS.get(run_id)


def load_report(run_id: str) -> dict | None:
    if not _ID.match(run_id):
        return None
    run = RUNS.get(run_id)
    if run and run.report:
        return run.report
    path = REPORT_DIR / f"{run_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def history(limit: int = 30) -> list[dict]:
    items = []
    for path in sorted(REPORT_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        try:
            r = json.loads(path.read_text(encoding="utf-8"))
            items.append({"run_id": r["run_id"], "status": r["status"], "request": r["request"][:140],
                          "duration_seconds": r.get("duration_seconds"), "template_id": r.get("template_id"),
                          "trigger": r.get("trigger", "manual")})
        except (json.JSONDecodeError, KeyError):
            continue
    return items