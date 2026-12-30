import hashlib, json, os, random, time
from pathlib import Path
import httpx

URLS = {"groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
        "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY")}
stats = {"calls": 0, "cache_hits": 0}
_last = 0.0

class Stop(SystemExit):
    """Quota or call cap reached. Finished responses are already cached."""

def provider():
    return os.getenv("PROVIDER", "mock")

def model():
    default = {"mock": "extractive", "groq": "openai/gpt-oss-20b"}.get(provider())
    return os.getenv("MODEL_ID") or default or os.environ["MODEL_ID"]

def complete(system, user, ids=()):
    """Returns (text, input_tokens, output_tokens, latency_ms). Caches only if LLM_CACHE is set."""
    folder = os.getenv("LLM_CACHE")
    prompt = hashlib.sha256(f"{system}\0{user}".encode()).hexdigest()
    key = hashlib.sha256(json.dumps([provider(), model(), prompt, list(ids)]).encode()).hexdigest()
    path = Path(folder) / f"{key}.json" if folder else None
    if path and path.exists():
        stats["cache_hits"] += 1
        return tuple(json.loads(path.read_text(encoding="utf-8")))
    result, complete_reply = _bedrock(system, user) if provider() == "bedrock" else _http(system, user)
    if path and complete_reply:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(result), encoding="utf-8")
    return result

def _count():
    if stats["calls"] >= int(os.getenv("MAX_CALLS", "60")):
        raise Stop("MAX_CALLS reached; rerun to continue from the cache.")
    stats["calls"] += 1

def _bedrock(system, user):
    import boto3
    _count()
    t = time.perf_counter()
    r = boto3.client("bedrock-runtime").converse(
        modelId=model(), system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        inferenceConfig={"maxTokens": 1000, "temperature": 0})
    text = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
    ms = (time.perf_counter() - t) * 1000
    return (text, r["usage"]["inputTokens"], r["usage"]["outputTokens"], ms), r["stopReason"] == "end_turn"

def _http(system, user):
    global _last
    url, env = URLS[provider()]
    body = {"model": model(), "temperature": 0, "max_tokens": 1000,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    for attempt in range(4):
        time.sleep(max(0.0, _last + float(os.getenv("PACE_SECONDS", "7")) - time.monotonic()))
        _count()
        _last = t = time.monotonic()
        r = httpx.post(url, json=body, headers={"Authorization": f"Bearer {os.environ[env]}"}, timeout=60)
        ms = (time.monotonic() - t) * 1000
        if r.status_code != 429:
            break
        left = {k: r.headers.get(f"x-ratelimit-remaining-{k}") for k in ("requests", "tokens")}
        try:
            wait = float(r.headers["retry-after"])
        except (KeyError, ValueError):
            wait = 15.0 * 2 ** attempt
        if left["requests"] == "0" or wait > 120 or attempt == 3:
            raise Stop(f"Rate limited (remaining={left}, retry-after={wait}s). Rerun later.")
        time.sleep(wait + random.uniform(0.5, 3))
    r.raise_for_status()
    data = r.json()
    choice, use = data["choices"][0], data.get("usage", {})
    text = choice["message"].get("content") or ""
    result = (text, use.get("prompt_tokens", 0), use.get("completion_tokens", 0), ms)
    return result, bool(text) and choice.get("finish_reason") == "stop"
