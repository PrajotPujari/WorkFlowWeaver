"""Google Drive tools, executed through the Google Drive MCP server (stdio)."""
import json
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app import config

# backend/app/tools/gdrive.py -> project root is three levels up from this folder
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _credentials_path() -> str:
    p = Path(config.GOOGLE_CREDENTIALS_PATH)
    return str(p if p.is_absolute() else (PROJECT_ROOT / p).resolve())


def _server_params() -> StdioServerParameters:
    # On Windows, npx is a .cmd shim and must be named explicitly.
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    return StdioServerParameters(
        command=npx,
        args=["-y", "@piotr-agier/google-drive-mcp"],
        env={**os.environ, "GOOGLE_DRIVE_OAUTH_CREDENTIALS": _credentials_path()},
    )


@asynccontextmanager
async def drive_session():
    """Start the MCP server as a subprocess and yield an initialized session."""
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def _is_error(result) -> bool:
    """Different mcp SDK versions name this field isError or is_error."""
    return bool(getattr(result, "is_error", getattr(result, "isError", False)))


def _text(result) -> str:
    return "\n".join(getattr(c, "text", "") for c in (result.content or []))


def _extract_id(text: str) -> str | None:
    """The server's response format isn't documented, so try JSON, then patterns."""
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            for key in ("id", "fileId"):
                if data.get(key):
                    return data[key]
    except json.JSONDecodeError:
        pass
    m = re.search(r"\bID:\s*([A-Za-z0-9_-]{15,})", text)           # "ID: 1AbC..."
    if not m:
        m = re.search(r"/d/([A-Za-z0-9_-]{15,})", text)             # drive URL
    return m.group(1) if m else None


async def create_text_file(name: str, content: str, folder_id: str | None = None) -> dict:
    """Create a .md/.txt file in Drive. Returns {id, url, name, via} for rollback tracking."""
    if not name.lower().endswith((".md", ".txt")):
        name += ".md"
    args = {"name": name, "content": content}
    parent = folder_id or config.GOOGLE_DRIVE_FOLDER_ID
    if parent:
        args["parentFolderId"] = parent

    async with drive_session() as session:
        result = await session.call_tool("createTextFile", args)
        text = _text(result)
        if _is_error(result):
            raise RuntimeError(f"Drive create_text_file failed: {text}")
        file_id = _extract_id(text)
        if not file_id:
            # The file may exist but we can't track it, so fail loudly rather than lose rollback info.
            raise RuntimeError(f"Drive file created but ID not found in response: {text}")
        return {
            "id": file_id,
            "url": f"https://drive.google.com/file/d/{file_id}/view",
            "name": name,
            "via": "mcp",
        }


async def delete_item(item_id: str) -> dict:
    """Rollback helper: delete a Drive item by ID."""
    async with drive_session() as session:
        result = await session.call_tool("deleteItem", {"itemId": item_id})
        if _is_error(result):
            raise RuntimeError(f"Drive delete_item failed: {_text(result)}")
        return {"deleted": item_id}