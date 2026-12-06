# WorkflowWeaver

An AI agent that turns a plain-English business process into actions across Notion, Google Drive and
Microsoft Teams, with live progress, automatic retries, rollback on failure, and full Langfuse tracing.

## Project Overview

A user types something like *"Take today's meeting notes, create a Notion project page with action items,
save the notes to Drive, and post a summary to Teams"*. WorkflowWeaver plans the steps with an LLM, runs
them through a LangGraph agent, and streams every step to the browser as it happens.

**Required features**

- Natural-language workflow creation (LLM turns text into a validated multi-step plan)
- Multi-tool execution: Notion (MCP), Google Drive (MCP), Microsoft Teams (Workflows webhook)
- Real-time execution log over Server-Sent Events
- Three templates: Meeting to Tasks, Sprint Planning, Incident Response
- Failure recovery: each step retries up to 3 times with exponential backoff (1s, 2s)
- Action rollback: on a critical failure, created Notion pages are archived and Drive files deleted, in
  reverse order, and a failure notice is posted to Teams
- Execution report (JSON and UI view, downloadable)
- Langfuse tracing of every run, graph node, LLM call and tool call

**Extras**

- **Plan preview:** review the plan visually and edit step details before anything runs
- **Scheduling:** run a workflow once, every N minutes, or daily; pause, resume, run now, delete
- Notion MCP with automatic REST fallback if the MCP server cannot start
- Optional steps (such as the Teams notice) are skipped, not rolled back, if they fail

## Architecture Description

![Architecture](docs/architecture.png)

| Layer | Technology | Role |
|---|---|---|
| UI | React, Vite, Tailwind CSS 3 | Composer, plan preview, live log, reports, schedules, history |
| API | FastAPI, Uvicorn | REST endpoints, SSE streaming, run manager, scheduler loop |
| Orchestration | LangGraph | Stateful graph with conditional routing, retries and rollback |
| LLM | Google Gemini (AI Studio) | Plans the workflow as structured JSON |
| Tools | MCP servers over stdio, plus an HTTPS webhook | Notion, Google Drive, Microsoft Teams |
| Observability | Langfuse | Traces, spans, generations with token usage |

**Agent graph:** `planner -> executor -> verifier -> reporter`. If the executor fails a step, a conditional
edge routes to `backoff` (and back to `executor`) until 3 attempts are used. A critical step that still fails
routes to `rollback`, then `reporter`. An optional step that fails is skipped.

**State:** the plan, current step index, attempt count, error, per-step results, created resources (used for
rollback), and the final status.

**Placeholders:** a step can use an earlier step's output, for example `{{s1.url}}` in the Teams message.

**Run flow:** `POST /workflows/run` returns a `run_id` immediately and the graph runs in the background.
The browser opens `GET /workflows/{run_id}/events` (SSE), which replays past events and then follows new
ones, so a page refresh does not lose the log. Reports are saved to `backend/data/reports/`.

## Setup Instructions

**Prerequisites:** Python 3.10+, Node.js 18+ (also provides `npx`, used to start the MCP servers).

1. **Get the code** and open a terminal in the project folder.
2. **Create `.env`:** copy `.env.example` to `.env` and fill in every value (see Environment Variables).
3. **Notion:** create an integration at https://www.notion.so/my-integrations, copy its token, open the
   target page, choose `...` -> Connections -> add your integration, and copy the page ID from its URL.
4. **Google Drive:** in Google Cloud Console create a project, enable the Google Drive API, configure the
   OAuth consent screen (External; add your Google account as a test user), create an OAuth client of type
   **Desktop app**, and download it as `credentials.json` in the project root. Create a Drive folder and put
   its ID in `GOOGLE_DRIVE_FOLDER_ID`. Authorize once:
   ```
   # PowerShell
   $env:GOOGLE_DRIVE_OAUTH_CREDENTIALS = (Resolve-Path .\credentials.json).Path
   npx -y "@piotr-agier/google-drive-mcp" auth
   # macOS / Linux
   GOOGLE_DRIVE_OAUTH_CREDENTIALS=$(pwd)/credentials.json npx -y @piotr-agier/google-drive-mcp auth
   ```
   Approve access in the browser (the "unverified app" warning is expected for a test app).
5. **Teams:** in the target channel choose `...` -> Workflows -> "Post to a channel when a webhook request
   is received", and copy the URL into `TEAMS_WEBHOOK_URL`.
6. **Langfuse:** create a project at https://cloud.langfuse.com and copy the public key, secret key and host.
7. **LLM:** create a Gemini API key in Google AI Studio and set `LLM_API_KEY`. Set `LLM_MODEL` to a model
   your key can use (`python smoke_llm.py` lists them).

**Optional smoke tests** (from `backend/`, with the virtual environment active): `smoke_teams.py`,
`smoke_langfuse.py`, `smoke_notion.py`, `smoke_drive.py`, `smoke_llm.py`, and `smoke_agent.py`
(`python smoke_agent.py fail` simulates a Drive outage to demonstrate retry and rollback).

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `LLM_PROVIDER` | no | `gemini` (the implemented provider) |
| `LLM_MODEL` | no | Gemini model name, default `gemini-2.5-flash` |
| `LLM_API_KEY` | yes | Google AI Studio API key |
| `NOTION_TOKEN` | yes | Notion internal integration token |
| `NOTION_PAGE_ID` | yes | Parent page, shared with the integration, where pages are created |
| `GOOGLE_CREDENTIALS_PATH` | yes | Path to the OAuth `credentials.json` (default `./credentials.json`) |
| `GOOGLE_DRIVE_FOLDER_ID` | yes | Drive folder that receives created files |
| `TEAMS_WEBHOOK_URL` | yes | Teams Workflows webhook URL |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` | yes | Langfuse project keys |
| `LANGFUSE_HOST` | no | Default `https://cloud.langfuse.com` (use the `us.` host for US projects) |
| `VITE_API_URL` | no | Frontend only. Backend URL, default `http://localhost:8000` |

## Backend Run Instructions

```
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

Do not use `--reload` on Windows (it can break the MCP subprocesses). Check
http://localhost:8000/health (`missing_config` should be empty) and the interactive API docs at
http://localhost:8000/docs.

## Frontend Run Instructions

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (the backend allows this origin for CORS).

## Sample Workflow Examples

1. **Free text.** Describe it -> Use an example -> Run workflow. Result: a Notion page with a summary and
   action items, a Markdown file in Drive, and a Teams message containing the Notion link.
2. **Template: Meeting to Tasks.** Start from a template -> Meeting to Tasks, fill in the title and notes.
3. **Template: Sprint Planning.** Sprint name, goals and backlog become a Notion plan, a Drive backlog file
   and a Teams kickoff message.
4. **Template: Incident Response.** An incident report in Notion, a postmortem draft in Drive, an alert in Teams.
5. **Plan preview.** Click Preview plan, expand a step, edit the title or message, then Run this plan.
6. **Failure and rollback.** `python smoke_agent.py fail` (or break the Drive configuration): the Drive step
   retries 3 times, the Notion page is archived, Teams receives a failure notice, and the report shows
   `rolled_back`.
7. **Scheduling.** Run this on a schedule instead -> Every few minutes -> Save, then use Run now.

**Reading the Langfuse traces:** each run is a `workflow-run` trace with child observations `planner`
(containing `plan-request` and an `llm-call` generation with token usage), `executor` (one per attempt),
`backoff`, `rollback`, `verifier` and `reporter`. Plan previews appear as separate `plan-request` traces.

## Known Limitations

- Every Notion or Drive call starts its own MCP server process, which adds a few seconds per step.
- Teams messages cannot be recalled. On failure, a notice is posted instead.
- Notion pages are archived (the API cannot hard-delete them). The Drive server's `deleteItem` may move
  files to Trash rather than delete them permanently.
- Run event logs live in memory: after a backend restart, finished runs open from their saved report, but
  their live stream is gone. Reports and schedules persist on disk.
- The scheduler only runs while the backend is running. A slot missed for more than an hour (server off) is
  skipped. Daily times use the server's local time.
- Single user, no authentication. Intended for local use.
- Only three actions exist (create Notion page, save Drive file, post to Teams). Plans using anything else are rejected.
- Gemini models without a Langfuse price entry show tokens but no cost.
- Gemini is the only implemented LLM provider.
- The Drive MCP server needs a one-time interactive OAuth step on each new machine.
