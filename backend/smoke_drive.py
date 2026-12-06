"""Phase 3b: create a Markdown file in the Drive folder, then delete it (rollback test)."""
import asyncio
from dotenv import load_dotenv

load_dotenv("../.env")

from app.tools import gdrive


async def main():
    created = await gdrive.create_text_file(
        "WorkflowWeaver test", "# Hello from MCP\n\n- item one\n- item two\n"
    )
    print("Created:", created)

    input("Check your Drive folder, then press Enter to delete it (rollback test)...")
    print(await gdrive.delete_item(created["id"]))


asyncio.run(main())