"""WorkflowWeaver API: start workflows, preview plans, stream live logs (SSE), schedules, reports."""
import asyncio
import json
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langfuse import get_client
from pydantic import BaseModel, Field

from app import config, runs, schedules
from app.agent.graph import make_plan, validate_plan
from app.templates import TEMPLATES, get_template, render


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = asyncio.create_task(schedules.loop())  # checks for due schedules in the background
    yield
    scheduler.cancel()


app = FastAPI(title="WorkflowWeaver", version="1.1", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    request: str | None = Field(None, description="Free-text workflow description")
    template_id: str | None = None
    inputs: dict[str, str] = Field(default_factory=dict, description="Template form values")
    plan: list[dict] | None = Field(None, description="A plan the user approved in the preview")


class ScheduleRequest(RunRequest):
    name: str = ""
    kind: Literal["once", "interval", "daily"]
    run_at: float | None = Field(None, description="Epoch seconds, for kind=once")
    interval_minutes: int | None = None
    time_of_day: str | None = Field(None, description="HH:MM in server time, for kind=daily")


class EnabledRequest(BaseModel):
    enabled: bool


def resolve_request(body: RunRequest) -> str:
    """Turn the form (free text or template + inputs) into the natural-language request."""
    if body.template_id:
        template = get_template(body.template_id)
        if not template:
            raise HTTPException(404, f"Unknown template '{body.template_id}'")
        try:
            return render(template, body.inputs)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
    text = (body.request or "").strip()
    if len(text) < 10:
        raise HTTPException(422, "Describe the workflow in at least a sentence.")
    return text


def require_config() -> None:
    if config.missing_required():
        raise HTTPException(500, f"Server is missing settings: {config.missing_required()}")


@app.get("/health")
async def health():
    return {"status": "ok", "missing_config": config.missing_required()}


@app.get("/templates")
async def list_templates():
    return [{k: v for k, v in t.items() if k != "prompt"} for t in TEMPLATES]


# ---------- plan preview + run ----------

@app.post("/workflows/plan")
async def preview_plan(body: RunRequest):
    """Plan only: returns the steps for the user to review. Nothing is executed."""
    require_config()
    text = resolve_request(body)
    try:
        steps = await make_plan(text)
    except Exception as exc:
        raise HTTPException(422, f"Couldn't plan this workflow: {exc}")
    get_client().flush()
    return {"request": text, "steps": steps}


@app.post("/workflows/run", status_code=202)
async def run_workflow_endpoint(body: RunRequest):
    require_config()
    plan = None
    if body.plan:
        try:
            plan = validate_plan(body.plan)
        except Exception as exc:
            raise HTTPException(422, f"The plan isn't valid: {exc}")
    text = (body.request or "").strip() if plan and not body.template_id else resolve_request(body)
    if plan and not text:
        text = "Approved plan"
    run = runs.start(text, body.template_id, plan=plan)
    return {"run_id": run.id}


@app.get("/workflows/{run_id}/events")
async def stream_events(run_id: str):
    """Server-Sent Events: replays events emitted so far, then follows new ones until the run ends."""
    run = runs.get_run(run_id)
    if not run:
        raise HTTPException(404, "Unknown or expired run (it may have finished before a restart)")

    async def generator():
        sent = 0
        last_beat = time.time()
        while True:
            events = run.log.events
            while sent < len(events):
                yield f"data: {json.dumps(events[sent], default=str)}\n\n"
                sent += 1
                last_beat = time.time()
            if run.report is not None and sent >= len(run.log.events):
                yield f"data: {json.dumps({'type': 'stream_end', 'status': run.report['status']})}\n\n"
                return
            if time.time() - last_beat > 15:
                yield ": keep-alive\n\n"
                last_beat = time.time()
            await asyncio.sleep(0.25)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/workflows")
async def workflow_history():
    return runs.history()


@app.get("/reports/{run_id}")
async def get_report(run_id: str):
    report = runs.load_report(run_id)
    if not report:
        if runs.get_run(run_id):
            raise HTTPException(409, "The workflow is still running")
        raise HTTPException(404, "Report not found")
    return report


# ---------- schedules ----------

@app.get("/schedules")
async def list_schedules():
    return schedules.list_all()


@app.post("/schedules", status_code=201)
async def create_schedule(body: ScheduleRequest):
    text = resolve_request(body)
    try:
        s = schedules.create(body.name, text, body.kind, run_at=body.run_at,
                             interval_minutes=body.interval_minutes, time_of_day=body.time_of_day,
                             template_id=body.template_id)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return schedules.view(s)


@app.patch("/schedules/{schedule_id}")
async def update_schedule(schedule_id: str, body: EnabledRequest):
    try:
        return schedules.view(schedules.set_enabled(schedule_id, body.enabled))
    except KeyError:
        raise HTTPException(404, "Schedule not found")
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@app.delete("/schedules/{schedule_id}")
async def delete_schedule(schedule_id: str):
    try:
        schedules.delete(schedule_id)
    except KeyError:
        raise HTTPException(404, "Schedule not found")
    return {"deleted": schedule_id}


@app.post("/schedules/{schedule_id}/run", status_code=202)
async def run_schedule_now(schedule_id: str):
    require_config()
    try:
        run = schedules.run_now(schedule_id)
    except KeyError:
        raise HTTPException(404, "Schedule not found")
    return {"run_id": run.id}