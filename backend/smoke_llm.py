"""Phase 4a: verify the Gemini key and model, then emit a traced LLM call."""
from langfuse import get_client, observe

from app import config, llm

print("Missing settings:", config.missing_required() or "none")
print("Configured model:", config.LLM_MODEL)

models = llm.list_models()
print(f"\n{len(models)} models available to this key. Ones containing 'gemini':")
print([m for m in models if "gemini" in m])


@observe(name="smoke-llm-workflow")
def run():
    return llm.generate_json(
        'Return JSON like {"steps": ["..."]} with 2 short steps for turning meeting notes into tasks.'
    )


print("\nLLM JSON reply:", run())
get_client().flush()
print("Done. Check Langfuse for a trace with an llm-call generation.")