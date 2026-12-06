"""Phase 4b: run the agent end to end. Use 'python smoke_agent.py fail' to test retry + rollback."""
import asyncio
import json
import sys

from langfuse import get_client

from app import config
from app.agent.graph import run_workflow
from app.tools import gdrive

REQUEST = """Take these meeting notes, create a Notion project page, store the notes as a file in Google Drive,
and post a summary with the Notion link to Microsoft Teams.

Meeting notes (Weekly product sync, 30 Nov):
- Launch date moved to 15 Dec. Priya owns the release checklist, due 5 Dec.
- Ravi to fix the login bug before Friday.
- Marketing needs final screenshots by 8 Dec (owner: Anita).
"""


async def failing_drive(*args, **kwargs):
    raise RuntimeError("Simulated Drive outage")


async def main():
    if config.missing_required():
        sys.exit(f"Missing settings: {config.missing_required()}")
    if len(sys.argv) > 1 and sys.argv[1] == "fail":
        gdrive.create_text_file = failing_drive  # Drive step fails after Notion succeeded -> rollback
        print(">>> Simulating a Drive failure to test retry + rollback\n")

    report = await run_workflow(REQUEST)
    print("\n===== REPORT =====")
    print(json.dumps({k: v for k, v in report.items() if k != "events"}, indent=2, default=str))


asyncio.run(main())
get_client().flush()