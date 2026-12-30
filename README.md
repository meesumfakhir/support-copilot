# Support Copilot

Cited answers over policy docs, ticket lookup, refusal, and an eval gate.

## Run (Windows PowerShell)
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m pytest
    python -m evals.run
    uvicorn app.main:app --reload    # open http://127.0.0.1:8000/docs

## Live providers
    $env:PROVIDER="groq"; $env:GROQ_API_KEY="<key>"
    $env:PRICE_IN_PER_M="0.17"; $env:PRICE_OUT_PER_M="0.36"
    pytest -q                              # always mock, spends no quota
    python -m evals.run --limit 21         # smoke run
    python -m evals.run --compare chunk
    python -m evals.run --compare topk

Replies are cached in .llm_cache (delete it to remeasure). Cached rows keep their original latency.
MAX_CALLS (default 60) caps API requests per command.

Also: `openrouter` (set OPENROUTER_API_KEY and MODEL_ID) or `bedrock` (set MODEL_ID and AWS credentials).
Unset PROVIDER for the offline mock. EMBEDDER=bedrock is separate and optional.

## Live gate
Review a full run, then `python -m evals.run --update` writes evals/baseline-groq.json. Commit it.
Later full runs fail on a drop of more than 0.05 or p95 above MAX_P95_MS (default 10000).

## Limits
- Mock mode quotes one matching line; its embeddings are not semantic.
- Checks prove quotes and numbers exist in sources, not that the answer follows from them.
- Synthetic corpus. No reranker, UI or MCP server.
