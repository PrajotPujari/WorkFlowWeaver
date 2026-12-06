"""LangGraph agent: plan -> execute (retry/backoff) -> verify -> report, with rollback on failure."""
import asyncio
import re
import time
import uuid
from typing import Any, TypedDict

from langfuse import get_client, observe
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from app import llm
from app.events import current_events, emit, start_run
from app.tools import gdrive, notion, teams

MAX_ATTEMPTS = 3
BACKOFF_BASE_SECONDS = 1.0  # waits 1s, 2s, 4s ...

# action name -> required params
ACTIONS = {
    "notion_create_page": ("title", "content"),
    "drive_create_file": ("name", "content"),
    "teams_post_message": ("title", "text"),
}

PLANNER_SYSTEM = """You are the planner for WorkflowWeaver, a business workflow automation agent.
Turn the user's request into an ordered list of steps. Use ONLY these actions:

- notion_create_page: params {"title": str, "content": str}   (content is plain text, one paragraph per line)
- drive_create_file:  params {"name": str, "content": str}    (a Markdown file stored in Google Drive)
- teams_post_message: params {"title": str, "text": str}       (a channel notification)

Rules:
- Write the real content yourself (summaries, action items, etc.) from the user's text. Never leave placeholders like "TODO".
- A later step can reference an earlier step's output with {{<step id>.url}} (for notion_create_page / drive_create_file).
- Teams notification steps are usually "critical": false. Steps that create documents are "critical": true.
- Only include actions the user asked for or clearly implied.

Return ONLY JSON:
{"steps": [{"id": "s1", "action": "...", "description": "short human-readable summary", "params": {...}, "critical": true}]}
"""


class Step(BaseModel):
    id: str
    action: str
    description: str = ""
    params: dict[str, Any] = {}
    critical: bool = True


class WorkflowState(TypedDict, total=False):
    run_id: str
    request: str
    started: float
    plan: list[dict]
    index: int            # which step is running
    attempts: int         # attempts made on the current step
    error: str | None     # failure reason of the current step
    results: dict         # step id -> {status, attempts, output | error}
    resources: list[dict] # created resources, kept for rollback
    rolled_back: list[dict]
    status: str           # success | failed | rolled_back
    report: dict


# ---------- helpers ----------

_PLACEHOLDER = re.compile(r"\{\{(\w+)\.(\w+)\}\}")


def resolve(value: Any, results: dict) -> Any:
    """Replace {{s1.url}}-style placeholders with outputs of earlier steps."""
    if isinstance(value, str):
        def sub(m):
            step_id, key = m.group(1), m.group(2)
            output = results.get(step_id, {}).get("output") or {}
            if key not in output:
                raise ValueError(f"Placeholder {m.group(0)} refers to a missing output")
            return str(output[key])
        return _PLACEHOLDER.sub(sub, value)
    if isinstance(value, dict):
        return {k: resolve(v, results) for k, v in value.items()}
    return value


async def run_action(action: str, p: dict) -> tuple[dict, dict | None]:
    """Execute one tool call. Returns (output, resource-to-track-for-rollback or None)."""
    if action == "notion_create_page":
        out = await notion.create_page(p["title"], p["content"])
        return out, {"type": "notion_page", "id": out["id"], "url": out.get("url")}
    if action == "drive_create_file":
        out = await gdrive.create_text_file(p["name"], p["content"])
        return out, {"type": "drive_file", "id": out["id"], "url": out.get("url")}
    if action == "teams_post_message":
        out = await teams.post_message(p["title"], str(p["text"])[:20000])
        return out, None  # Teams messages can't be recalled
    raise ValueError(f"Unknown action: {action}")

def validate_plan(raw_steps: list) -> list[dict]:
    """Check a plan (from the LLM or from the user's approved preview) before anything runs."""
    steps = [Step(**s) for s in raw_steps]
    if not steps:
        raise ValueError("The plan has no steps")
    ids = [s.id for s in steps]
    if len(set(ids)) != len(ids):
        raise ValueError("Step ids must be unique")
    for s in steps:
        if s.action not in ACTIONS:
            raise ValueError(f"Step {s.id}: unknown action '{s.action}'")
        missing = [k for k in ACTIONS[s.action] if k not in s.params]
        if missing:
            raise ValueError(f"Step {s.id}: missing params {missing}")
    return [s.model_dump() for s in steps]


@observe(name="plan-request")
async def make_plan(request: str) -> list[dict]:
    """Ask the LLM for a plan and validate it. Used by the planner node and the plan-preview endpoint."""
    raw = await asyncio.to_thread(llm.generate_json, request, PLANNER_SYSTEM)
    return validate_plan(raw["steps"])
# ---------- nodes ----------

@observe(name="planner")
async def planner(state: WorkflowState) -> dict:
    if state.get("plan"):  # the user already reviewed and approved a plan in the preview
        emit("plan", f"Running the approved plan ({len(state['plan'])} steps)", steps=state["plan"])
        return {"index": 0, "attempts": 0, "error": None}

    emit("plan", "Planning the workflow...")
    try:
        plan = await make_plan(state["request"])
    except Exception as exc:
        emit("error", f"Planning failed: {exc}")
        return {"status": "failed", "error": f"Planning failed: {exc}", "plan": []}
    emit("plan", f"Plan ready with {len(plan)} steps", steps=plan)
    return {"plan": plan, "index": 0, "attempts": 0, "error": None}

@observe(name="executor")
async def executor(state: WorkflowState) -> dict:
    step = state["plan"][state["index"]]
    attempt = state["attempts"] + 1
    emit("step_start", f"{step['description'] or step['action']} (attempt {attempt}/{MAX_ATTEMPTS})",
         step_id=step["id"], attempt=attempt)
    try:
        params = resolve(step["params"], state["results"])
        output, resource = await run_action(step["action"], params)
    except Exception as exc:
        reason = f"{type(exc).__name__}: {exc}"
        emit("step_error", f"Step {step['id']} failed: {reason}", step_id=step["id"], attempt=attempt)
        if attempt >= MAX_ATTEMPTS and not step["critical"]:
            emit("step_skipped", f"Non-critical step {step['id']} skipped", step_id=step["id"])
            results = {**state["results"], step["id"]: {"status": "skipped", "attempts": attempt, "error": reason}}
            return {"results": results, "index": state["index"] + 1, "attempts": 0, "error": None}
        return {"error": reason, "attempts": attempt}

    emit("step_done", f"Step {step['id']} completed", step_id=step["id"], output=output)
    results = {**state["results"], step["id"]: {"status": "success", "attempts": attempt, "output": output}}
    resources = state["resources"] + ([resource] if resource else [])
    return {"results": results, "resources": resources, "index": state["index"] + 1,
            "attempts": 0, "error": None}


@observe(name="backoff")
async def backoff(state: WorkflowState) -> dict:
    delay = BACKOFF_BASE_SECONDS * (2 ** (state["attempts"] - 1))
    emit("retry", f"Retrying in {delay:.0f}s...", delay=delay)
    await asyncio.sleep(delay)
    return {}


@observe(name="rollback")
async def rollback(state: WorkflowState) -> dict:
    failed = state["plan"][state["index"]]
    results = {**state["results"], failed["id"]: {
        "status": "failed", "attempts": state["attempts"], "error": state["error"]}}
    emit("rollback_start", f"Step {failed['id']} failed after {state['attempts']} attempts; rolling back")

    done = []
    for res in reversed(state["resources"]):
        try:
            if res["type"] == "notion_page":
                await notion.archive_page(res["id"])
            elif res["type"] == "drive_file":
                await gdrive.delete_item(res["id"])
            done.append({**res, "rollback": "reversed"})
            emit("rollback_step", f"Reversed {res['type']} {res['id']}")
        except Exception as exc:
            done.append({**res, "rollback": "failed", "error": str(exc)})
            emit("rollback_error", f"Could not reverse {res['type']} {res['id']}: {exc}")

    try:  # Teams can't be recalled, so tell people what happened
        await teams.post_message(
            "WorkflowWeaver: workflow failed",
            f"Step '{failed['description'] or failed['action']}' failed: {state['error']}. "
            f"{len(done)} created item(s) were rolled back.")
    except Exception as exc:
        emit("warning", f"Could not post failure notice to Teams: {exc}")

    return {"results": results, "rolled_back": done, "status": "rolled_back" if done else "failed"}


@observe(name="verifier")
async def verifier(state: WorkflowState) -> dict:
    ok = all(state["results"].get(s["id"], {}).get("status") in ("success", "skipped") for s in state["plan"])
    emit("verify", "All steps verified" if ok else "Verification found incomplete steps")
    return {"status": "success" if ok else "failed"}


@observe(name="reporter")
async def reporter(state: WorkflowState) -> dict:
    status = state.get("status", "failed")
    steps = []
    for s in state.get("plan", []):
        r = state.get("results", {}).get(s["id"], {"status": "not_run"})
        steps.append({"id": s["id"], "action": s["action"], "description": s["description"], **r})
    emit("done", f"Workflow finished with status: {status}", status=status)
    report = {
        "run_id": state["run_id"],
        "status": status,
        "request": state["request"],
        "duration_seconds": round(time.time() - state["started"], 2),
        "error": state.get("error"),
        "steps": steps,
        "rolled_back": state.get("rolled_back", []),
        "events": current_events(),
    }
    return {"report": report}


# ---------- routing ----------

def route_after_plan(state: WorkflowState) -> str:
    return "reporter" if state.get("status") == "failed" else "executor"


def route_after_execute(state: WorkflowState) -> str:
    if state.get("error"):
        return "backoff" if state["attempts"] < MAX_ATTEMPTS else "rollback"
    return "verifier" if state["index"] >= len(state["plan"]) else "executor"


def build_graph():
    g = StateGraph(WorkflowState)
    g.add_node("planner", planner)
    g.add_node("executor", executor)
    g.add_node("backoff", backoff)
    g.add_node("rollback", rollback)
    g.add_node("verifier", verifier)
    g.add_node("reporter", reporter)

    g.add_edge(START, "planner")
    g.add_conditional_edges("planner", route_after_plan, {"reporter": "reporter", "executor": "executor"})
    g.add_conditional_edges("executor", route_after_execute,
                            {"backoff": "backoff", "rollback": "rollback",
                             "verifier": "verifier", "executor": "executor"})
    g.add_edge("backoff", "executor")
    g.add_edge("rollback", "reporter")
    g.add_edge("verifier", "reporter")
    g.add_edge("reporter", END)
    return g.compile()


GRAPH = build_graph()


@observe(name="workflow-run")
async def run_workflow(request: str, queue: asyncio.Queue | None = None, run_id: str | None = None,
                       log=None, plan: list[dict] | None = None, trigger: str = "manual") -> dict:
    """Entry point used by the API. Pass `plan` to run an already-approved plan instead of re-planning."""
    run_id = run_id or uuid.uuid4().hex[:8]
    start_run(run_id, queue, log)
    lf = get_client()
    lf.update_current_trace(name="workflow-run", input=request,
                            metadata={"run_id": run_id, "trigger": trigger, "approved_plan": bool(plan)})
    final = await GRAPH.ainvoke(
        {"run_id": run_id, "request": request, "started": time.time(),
         "plan": plan or [], "index": 0, "attempts": 0, "error": None,
         "results": {}, "resources": [], "rolled_back": []},
        config={"recursion_limit": 60},
    )
    lf.update_current_trace(output={"status": final["report"]["status"]})
    return final["report"]