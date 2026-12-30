import os

# Tests never call a live provider, whatever the shell has set.
for name in ("PROVIDER", "MODEL_ID", "EMBEDDER", "LLM_CACHE"):
    os.environ.pop(name, None)
