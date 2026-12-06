"""Phase 3a: start the Google Drive MCP server and list its tools and input schemas."""
import asyncio
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv("../.env")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

creds = os.path.abspath(os.path.join("..", os.environ.get("GOOGLE_CREDENTIALS_PATH", "credentials.json")))
npx = "npx.cmd" if sys.platform == "win32" else "npx"

params = StdioServerParameters(
    command=npx,
    args=["-y", "@piotr-agier/google-drive-mcp"],
    env={**os.environ, "GOOGLE_DRIVE_OAUTH_CREDENTIALS": creds},
)

KEYWORDS = ("createtext", "createfile", "createfolder", "upload", "delete", "trash")


def schema_of(tool) -> dict:
    """Different mcp SDK versions name this inputSchema or input_schema."""
    return getattr(tool, "input_schema", None) or getattr(tool, "inputSchema", None) or {}


async def main():
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(f"{len(tools)} tools\n")

            print("All tool names:")
            print(", ".join(t.name for t in tools))

            # Save every schema so nothing is lost
            with open("drive_tools_full.json", "w", encoding="utf-8") as f:
                json.dump(
                    [{"name": t.name, "description": t.description, "schema": schema_of(t)} for t in tools],
                    f, indent=1,
                )
            print("\nSaved all schemas to backend/drive_tools_full.json")

            print("\nSchemas for create / upload / delete style tools:\n")
            shown = 0
            for t in tools:
                key = t.name.lower().replace("_", "").replace("-", "")
                if any(k in key for k in KEYWORDS) and shown < 12:
                    print(t.name, json.dumps(schema_of(t).get("properties", {}), indent=1))
                    print("  required:", schema_of(t).get("required", []), "\n")
                    shown += 1


asyncio.run(main())