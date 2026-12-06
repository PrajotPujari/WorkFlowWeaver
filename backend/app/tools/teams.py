import httpx
from app import config


async def post_message(title: str, text: str) -> dict:
    """Post an Adaptive Card to the Teams Workflows webhook."""
    payload = {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "contentUrl": None,
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard",
                "version": "1.4",
                "body": [
                    {"type": "TextBlock", "text": title, "weight": "Bolder", "size": "Medium", "wrap": True},
                    {"type": "TextBlock", "text": text, "wrap": True},
                ],
            },
        }],
    }
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(config.TEAMS_WEBHOOK_URL, json=payload)
        resp.raise_for_status()  # Workflows webhooks usually return 202
        return {"status_code": resp.status_code}