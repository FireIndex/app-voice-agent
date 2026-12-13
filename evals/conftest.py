"""Settings for every test in evals/. pytest reads this file before the tests."""

import os

# Tests must not send their made-up turns to Langfuse (agent/tracing.py)
os.environ["LANGFUSE_TRACING_ENABLED"] = "false"
