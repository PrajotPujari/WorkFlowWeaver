"""Phase 1b: verify Langfuse credentials and emit one test trace (Langfuse Python SDK v3)."""
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from langfuse import get_client

langfuse = get_client()  # reads LANGFUSE_PUBLIC_KEY / SECRET_KEY / HOST from env

print("Auth check:", langfuse.auth_check())

with langfuse.start_as_current_span(name="smoke-test-workflow") as root:
    root.update(input="hello", metadata={"phase": 1})
    with langfuse.start_as_current_span(name="fake-step") as step:
        step.update(output="step done")
    root.update(output="workflow done")

langfuse.flush()  # make sure the trace is sent before the script exits
print("Done. Check the Traces tab in your Langfuse project.")
