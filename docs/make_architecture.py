"""Generates docs/architecture.png.   Usage:  pip install matplotlib && python docs/make_architecture.py"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, LINE, BRAND = "#141A2E", "#B9C0D4", "#3347E0"
NOTION, DRIVE, TEAMS = "#2B2F3A", "#0F9D6B", "#6264A7"

fig, ax = plt.subplots(figsize=(16, 9.2), dpi=150)
ax.set_xlim(0, 160)
ax.set_ylim(0, 92)
ax.axis("off")
fig.patch.set_facecolor("#F6F8FC")


def box(x, y, w, h, fill="white", edge=LINE, lw=1.4, r=1.6, ls="-", z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fill, ec=edge, lw=lw, ls=ls, zorder=z))


def text(x, y, s, size=9, weight="normal", color=INK, ha="left", va="center", z=5):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va, zorder=z, linespacing=1.45)


def arrow(p, q, color=INK, ls="-", lw=1.4, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=4))


def chip(x, y, w, h, label, fill, fg="white", size=8.5):
    box(x, y, w, h, fill=fill, edge=fill, r=1.2, z=3)
    text(x + w / 2, y + h / 2, label, size=size, weight="bold", color=fg, ha="center")


text(3, 88.5, "WorkflowWeaver architecture", size=17, weight="bold")
text(3, 84.8, "Plain-English workflows, executed across Notion, Google Drive and Microsoft Teams by a LangGraph agent",
     size=10, color="#4B5470")

# ---- React UI ----
box(3, 50, 35, 31, fill="#FFFFFF")
text(5, 78, "React + Tailwind UI", size=11.5, weight="bold", color=BRAND)
text(5, 65.5, "Describe a workflow or pick a template\nPlan preview: review and edit steps\n"
              "Live execution log (SSE)\nExecution report (JSON + view)\nSchedules and run history", size=8.8)

# ---- FastAPI ----
box(50, 50, 42, 31, fill="#FFFFFF")
text(52, 78, "FastAPI backend", size=11.5, weight="bold", color=BRAND)
text(52, 65, "POST /workflows/plan      plan only, nothing runs\nPOST /workflows/run       run (approved plan)\n"
             "GET  /workflows/{id}/events   SSE stream\nGET  /reports   /schedules   /templates\n"
             "Run manager + event log\nScheduler loop (once / interval / daily)", size=8.5)

# ---- LangGraph agent ----
box(100, 38, 58, 43, fill="#FFFFFF", edge=BRAND, lw=1.8)
text(102, 78, "LangGraph agent (stateful graph)", size=11.5, weight="bold", color=BRAND)
y1 = 66
for i, (label, col) in enumerate([("planner", BRAND), ("executor", BRAND), ("verifier", BRAND), ("reporter", BRAND)]):
    chip(103 + i * 14, y1, 11, 6, label, col)
for i in range(3):
    arrow((114.2 + i * 14, y1 + 3), (116.8 + i * 14, y1 + 3))
chip(117, 52, 11, 6, "backoff", "#8A93B2")
chip(131, 52, 11, 6, "rollback", "#C23B3B")
arrow((122.5, y1), (122.5, 58.3), color="#8A93B2")                      # executor -> backoff
arrow((120.8, 58.3), (120.8, y1 - 0.2), color="#8A93B2", rad=0.0)        # backoff -> executor (retry loop)
arrow((127, y1), (134, 58.3), color="#C23B3B")                           # executor -> rollback
arrow((136.5, 58.3), (148.5, y1 - 0.2), color="#C23B3B")                 # rollback -> reporter
text(103, 61.2, "retry x3,\nexp. backoff", size=7.8, color="#5B6482")
text(143.5, 55, "undo created\nitems", size=7.8, color="#C23B3B")
text(102, 45.5, "State: plan, step index, attempts, results,\ncreated resources (kept for rollback)", size=8.3, color="#4B5470")

# ---- LLM ----
box(50, 38, 42, 9.5, fill="#FFFFFF")
text(52, 44.3, "LLM (Gemini API)", size=10.5, weight="bold")
text(52, 40.5, "Turns the request into a structured JSON plan", size=8.5)

# ---- Local storage ----
box(3, 38, 35, 9.5, fill="#FFFFFF")
text(5, 44.3, "Saved on disk", size=10.5, weight="bold")
text(5, 40.5, "reports/<run>.json    schedules.json", size=8.5)

# ---- Tool layer ----
box(50, 13, 108, 21, fill="#FFFFFF")
text(52, 31.3, "Tool layer: actions run through MCP servers and a webhook", size=10.5, weight="bold", color=BRAND)
for x, w, col, title, sub, ext in [
    (53, 33, NOTION, "Notion MCP server", "npx, stdio  (REST fallback)", "Creates / archives pages"),
    (90, 33, DRIVE, "Google Drive MCP server", "npx, stdio, OAuth 2.0", "Creates / deletes Markdown files"),
    (127, 29, TEAMS, "Teams Workflows webhook", "HTTPS, Adaptive Card", "Posts summaries and alerts"),
]:
    box(x, 15, w, 13.5, fill="white", edge=col, lw=2)
    ax.add_patch(FancyBboxPatch((x, 25.2), w, 3.3, boxstyle="round,pad=0,rounding_size=1.2", fc=col, ec=col, zorder=3))
    text(x + w / 2, 26.85, title, size=8.8, weight="bold", color="white", ha="center")
    text(x + w / 2, 21.6, sub, size=8, color="#4B5470", ha="center")
    text(x + w / 2, 17.6, ext, size=8.2, color=col, ha="center", weight="bold")

# ---- Langfuse ----
box(3, 2, 155, 7, fill="#EEF1FB", edge=BRAND, ls="--")
text(5, 5.5, "Langfuse observability", size=10.5, weight="bold", color=BRAND)
text(34, 5.5, "One trace per run: every graph node, LLM call (tokens, model, latency) and tool call is a span",
     size=9)
for x in (71, 107, 141):
    arrow((x, 13), (x, 9.3), color=BRAND, ls="--", lw=1.1)
arrow((130, 38), (130, 34.3), color=BRAND, ls="--", lw=1.1)

# ---- main connections ----
arrow((38, 72), (50, 72))
text(44, 73.8, "REST", size=8, ha="center", color="#4B5470")
arrow((50, 58), (38, 58))
text(44, 59.8, "SSE", size=8, ha="center", color="#4B5470")
arrow((92, 70), (100, 70))
text(96, 72, "run", size=8, ha="center", color="#4B5470")
arrow((100, 43), (92, 43))                       # planner -> LLM (plan request)
text(96, 45, "plan", size=8, ha="center", color="#4B5470")
arrow((71, 50), (71, 47.5))                      # API -> LLM (plan preview)
arrow((50, 56), (38, 47.5), color="#8A93B2")     # API -> disk
arrow((110, 38), (110, 34.3))                    # agent -> tools
text(112, 36.2, "tool calls", size=8, color="#4B5470")

out = Path(__file__).with_name("architecture.png")
fig.savefig(out, bbox_inches="tight", facecolor=fig.get_facecolor())
print("Saved", out)