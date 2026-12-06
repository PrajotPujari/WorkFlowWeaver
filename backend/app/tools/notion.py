"""Notion tools. Primary path: Notion MCP server (stdio). Fallback: direct REST (notion_rest)."""
import json
import logging
import os
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app import config
from app.tools import notion_rest

log = logging.getLogger(__name__)


def _server_params() -> StdioServerParameters:
    env = {
        **os.environ,
        "NOTION_TOKEN": config.NOTION_TOKEN,
        "OPENAPI_MCP_HEADERS": json.dumps({
            "Authorization": f"Bearer {config.NOTION_TOKEN}",
            "Notion-Version": "2022-06-28",
        }),
    }
    # On Windows, npx is a .cmd shim and must be named explicitly.
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    return StdioServerParameters(command=npx, args=["-y", "@notionhq/notion-mcp-server"], env=env)


@asynccontextmanager
async def notion_session():
    """Start the MCP server as a subprocess and yield an initialized session."""
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def _parse(result) -> dict:
    text = result.content[0].text if result.content else "{}"
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}

def _is_error(result) -> bool:
    """Different mcp SDK versions name this field isError or is_error."""
    return bool(getattr(result, "is_error", getattr(result, "isError", False)))

def _blocks(content: str) -> list[dict]:
    """Paragraph blocks; long lines are split because Notion caps rich_text at 2000 chars."""
    blocks = []
    for line in [l for l in content.split("\n") if l.strip()]:
        for i in range(0, len(line), 1900):
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": line[i:i + 1900]}}]},
            })
    return blocks[:100]  # Notion allows at most 100 children per request


async def list_tools() -> list[str]:
    async with notion_session() as session:
        return [t.name for t in (await session.list_tools()).tools]


async def _mcp_create_page(title: str, content: str) -> dict:
    async with notion_session() as session:
        result = await session.call_tool("API-post-page", {
            "parent": {"page_id": config.NOTION_PAGE_ID},
            "properties": {"title": {"title": [{"text": {"content": title}}]}},
            "children": _blocks(content),
        })
        if _is_error(result):
            raise RuntimeError(f"Notion MCP create_page failed: {result.content}")
        data = _parse(result)
        if "id" not in data:
            raise RuntimeError(f"Unexpected Notion MCP response: {data}")
        return {"id": data["id"], "url": data.get("url")}


async def _mcp_archive_page(page_id: str) -> dict:
    async with notion_session() as session:
        result = await session.call_tool("API-patch-page", {"page_id": page_id, "archived": True})
        if _is_error(result):
            raise RuntimeError(f"Notion MCP archive_page failed: {result.content}")
        return {"archived": True}


async def create_page(title: str, content: str) -> dict:
    """Create a child page under NOTION_PAGE_ID. Returns {id, url, via}."""
    try:
        return {**await _mcp_create_page(title, content), "via": "mcp"}
    except RuntimeError:
        raise  # MCP responded with an error or unexpected data: don't retry blindly
    except Exception as exc:  # MCP process failed to start or connect
        log.warning("Notion MCP unavailable (%s); falling back to REST", exc)
        return {**await notion_rest.create_page(title, content), "via": "rest-fallback"}

async def archive_page(page_id: str) -> dict:
    """Archive (soft-delete) a page. Used for rollback."""
    try:
        return await _mcp_archive_page(page_id)
    except Exception as exc:
        log.warning("Notion MCP archive failed (%s); falling back to REST", exc)
        return await notion_rest.archive_page(page_id)