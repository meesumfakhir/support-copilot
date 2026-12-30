import json, time
from fastapi import FastAPI
from .answer import answer
from .llm import model, provider
from .retrieval import Index
from .schemas import Answer, Ask

app = FastAPI(title="Support Copilot")
index = Index()

@app.post("/ask", response_model=Answer)
def ask(body: Ask):
    t = time.perf_counter()
    result = answer(body.question, index)
    with open("requests.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps({
            "latency_ms": round((time.perf_counter() - t) * 1000, 1), "prompt_version": "v1",
            "provider": provider(), "model": model(),
            **result.model_dump(include={"llm_ms", "status", "tool", "chunk_ids", "input_tokens", "output_tokens"})}) + "\n")
    return result
