"""Central configuration. All values come from the environment (.env); no secrets live in code."""
import os
from pathlib import Path

from dotenv import load_dotenv

# .env lives in the project root (workflowweaver/)
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


LLM_PROVIDER = _get("LLM_PROVIDER", "gemini")
LLM_MODEL = _get("LLM_MODEL", "gemini-2.5-flash")
LLM_API_KEY = _get("LLM_API_KEY")

NOTION_TOKEN = _get("NOTION_TOKEN")
NOTION_PAGE_ID = _get("NOTION_PAGE_ID")

GOOGLE_CREDENTIALS_PATH = _get("GOOGLE_CREDENTIALS_PATH", "./credentials.json")
GOOGLE_DRIVE_FOLDER_ID = _get("GOOGLE_DRIVE_FOLDER_ID")

TEAMS_WEBHOOK_URL = _get("TEAMS_WEBHOOK_URL")

LANGFUSE_PUBLIC_KEY = _get("LANGFUSE_PUBLIC_KEY")
LANGFUSE_SECRET_KEY = _get("LANGFUSE_SECRET_KEY")
LANGFUSE_HOST = _get("LANGFUSE_HOST", "https://cloud.langfuse.com")


def missing_required() -> list[str]:
    """Names of required settings that are empty, so startup can fail with a clear message."""
    required = {
        "LLM_API_KEY": LLM_API_KEY,
        "NOTION_TOKEN": NOTION_TOKEN,
        "NOTION_PAGE_ID": NOTION_PAGE_ID,
        "TEAMS_WEBHOOK_URL": TEAMS_WEBHOOK_URL,
        "LANGFUSE_PUBLIC_KEY": LANGFUSE_PUBLIC_KEY,
        "LANGFUSE_SECRET_KEY": LANGFUSE_SECRET_KEY,
    }
    return [k for k, v in required.items() if not v]