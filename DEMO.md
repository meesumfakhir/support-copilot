# 60-second demo
1. `uvicorn app.main:app`, open /docs. Ask "What is the API rate limit?" and show the citation span.
2. Ask "What is the monthly price of the Enterprise plan?" and show the result (record a live refusal only if it refuses).
3. Ask "What is the status of ticket 101?"
4. `python -m evals.run` (passes). Then `$env:INCLUDE_SUPERSEDED="1"`, run again, show the result, and remove the variable.

# Resume line (fill from a real live run; delete anything you did not run)
Built a cited support/policy RAG API (FastAPI, SQLite FTS5) with refusal checks and a __-question eval gate; openai/gpt-oss-20b via Groq: recall@3 __, citation accuracy __, refusal accuracy __, p95 __ ms.
