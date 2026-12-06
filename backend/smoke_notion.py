"""Phase 2: test Notion REST (fallback) first, then Notion MCP."""
import asyncio
from dotenv import load_dotenv

load_dotenv("../.env")

from app.tools import notion, notion_rest


async def main():
    print("--- 1. REST path (token + page sharing check) ---")
    page = await notion_rest.create_page("WW REST test", "Created via REST.\nSecond line.")
    print("Created:", page)
    print("Archived:", await notion_rest.archive_page(page["id"]))

    print("\n--- 2. MCP tool discovery ---")
    print("Tools:", await notion.list_tools())

    print("\n--- 3. MCP create + archive ---")
    created = await notion.create_page("WW MCP test", "Created via MCP.\nSecond line.")
    print("Created:", created)  # 'via' should say "mcp", not "rest-fallback"
    input("Check Notion, then press Enter to archive it (rollback test)...")
    print(await notion.archive_page(created["id"]))


asyncio.run(main())