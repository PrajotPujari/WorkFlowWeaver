"""Thin wrapper around the Gemini API (google-genai SDK), traced with Langfuse."""
import json

from google import genai
from google.genai import types
from langfuse import get_client, observe

from app import config

_client = genai.Client(api_key=config.LLM_API_KEY)


def list_models() -> list[str]:
    return [m.name for m in _client.models.list()]


@observe(as_type="generation", name="llm-call")
def generate(prompt: str, system: str | None = None, json_mode: bool = False) -> str:
    """One LLM call. Records model, input, output and token usage on the Langfuse trace."""
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json" if json_mode else None,
        temperature=0.2,
    )
    resp = _client.models.generate_content(model=config.LLM_MODEL, contents=prompt, config=cfg)

    usage = getattr(resp, "usage_metadata", None)
    get_client().update_current_generation(
        model=config.LLM_MODEL,
        input={"system": system, "prompt": prompt},
        output=resp.text,
        usage_details={
            "input": getattr(usage, "prompt_token_count", 0) or 0,
            "output": getattr(usage, "candidates_token_count", 0) or 0,
        },
    )
    return resp.text


def generate_json(prompt: str, system: str | None = None) -> dict:
    return json.loads(generate(prompt, system=system, json_mode=True))