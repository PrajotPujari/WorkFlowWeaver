import httpx
from app import config

BASE = "https://api.notion.com/v1"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {config.NOTION_TOKEN}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json",
    }


async def create_page(title: str, content: str) -> dict:
    """Create a child page under NOTION_PAGE_ID. Returns {id, url}."""
    children = [
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": line[:2000]}}]},
        }
        for line in content.split("\n") if line.strip()
    ]
    body = {
        "parent": {"page_id": config.NOTION_PAGE_ID},
        "properties": {"title": {"title": [{"type": "text", "text": {"content": title}}]}},
        "children": children,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{BASE}/pages", headers=_headers(), json=body)
        resp.raise_for_status()
        data = resp.json()
        return {"id": data["id"], "url": data["url"]}


async def archive_page(page_id: str) -> dict:
    """Archive (soft-delete) a page. Used for rollback."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.patch(
            f"{BASE}/pages/{page_id}", headers=_headers(), json={"archived": True}
        )
        resp.raise_for_status()
        return {"archived": True}