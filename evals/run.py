import argparse, json, os, re, sys, time
from pathlib import Path
from app.answer import answer
from app.llm import model, provider, stats
from app.retrieval import Index

HERE = Path(__file__).parent

def norm(text):
    """Ignore table pipes and spacing when matching evidence."""
    return " ".join(text.replace("|", " ").split())

def evaluate(size=200, k=3, limit=None):
    index = Index(size)
    hits, times, failed, tokens = {}, [], [], [0, 0]
    for line in (HERE / "golden.jsonl").read_text().splitlines()[:limit]:
        r = json.loads(line)
        t = time.perf_counter()
        a = answer(r["question"], index, k)
        ms = (time.perf_counter() - t) * 1000
        if a.tool is None:
            times.append(a.llm_ms if provider() != "mock" else ms)
            tokens[0] += a.input_tokens
            tokens[1] += a.output_tokens
        checks = {}
        if r["type"] == "answerable":
            e = r["evidence"][0]
            has = lambda doc, text: doc == e["doc"] and norm(e["quote"]) in norm(text)
            checks["recall@k"] = any(has(c["doc"], c["text"]) for c in index.search(r["question"], k))
            checks["correct_citation"] = any(has(c.doc, c.quote) for c in a.citations)
        elif r["type"] == "unanswerable":
            checks["refusal"] = a.status == "refused"
        else:
            checks["tool"] = a.tool == "get_ticket" and r["expected"] in a.answer
        for name, ok in checks.items():
            hits.setdefault(name, []).append(ok)
            if not ok:
                failed.append(f"{r['id']} {name}")
                print(f"FAIL {r['id']} {name}: {a.status}: {a.answer}", file=sys.stderr)
    scores = {n: round(sum(v) / len(v), 3) for n, v in hits.items()}
    cost = (tokens[0] * float(os.getenv("PRICE_IN_PER_M", "0")) + tokens[1] * float(os.getenv("PRICE_OUT_PER_M", "0"))) / 1e6
    return scores, sorted(times)[int(0.95 * (len(times) - 1))], failed, tokens, cost

AXES = {"chunk": ("Chunk size (k=3, overlap=0)", [(80, 3), (200, 3), (400, 3)]),
        "topk": ("Top-k (size=200, overlap=0)", [(200, 1), (200, 3), (200, 5)])}

CAVEATS = """Read before comparing rows:
- Some unanswerable questions may be refused in code without reaching the model.
- The corpus is small and synthetic, so chunk sizes can produce identical chunks.
- Estimated cost does not subtract cached-input discounts.

"""

def save_section(title, lines):
    path = Path("BENCHMARKS.md")
    head = f"# Benchmarks: {provider()} / {model()}"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    parts = re.split(r"(?m)^(?=## )", old) if old.startswith(head + "\n") else [head + "\n\n" + CAVEATS]
    parts = [p for p in parts if not p.startswith(f"## {title}\n")]
    path.write_text("".join(parts) + "\n".join([f"## {title}", *lines]) + "\n\n", encoding="utf-8")

def compare(axis):
    title, configs = AXES[axis]
    lines = ["| size | k | recall@k | citation | refusal | p95 ms | tokens in/out | est. USD uncached | failed |",
             "|---|---|---|---|---|---|---|---|---|"]
    for size, k in configs:
        s, p95, failed, tok, cost = evaluate(size, k)
        lines.append(f"| {size} | {k} | {s['recall@k']} | {s['correct_citation']} | {s['refusal']} | "
                     f"{p95:.0f} | {tok[0]}/{tok[1]} | {cost:.5f} | {', '.join(failed)} |")
        save_section(title, lines)
    print("\n".join(lines))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int)
    p.add_argument("--compare", choices=AXES)
    p.add_argument("--update", action="store_true")
    args = p.parse_args()
    if provider() != "mock":
        os.environ.setdefault("LLM_CACHE", ".llm_cache")
    if args.compare:
        compare(args.compare)
    else:
        scores, p95, failed, tokens, cost = evaluate(limit=args.limit)
        print(provider(), model(), scores, f"p95={p95:.1f}ms tokens={tokens} usd={cost:.5f} failed={failed}")
    print(f"API calls={stats['calls']} cache hits={stats['cache_hits']}")
    if args.compare or args.limit:
        return
    live = provider() != "mock"
    base = HERE / (f"baseline-{provider()}.json" if live else "baseline.json")
    if args.update:
        base.write_text(json.dumps(scores))
        return
    if not base.exists():
        sys.exit(f"No {base.name}: review the scores, then run with --update")
    slack = 0.05 if live else 0.0
    if any(scores.get(n, 0) < v - slack for n, v in json.loads(base.read_text()).items()):
        sys.exit("Regression against baseline")
    if live and p95 > float(os.getenv("MAX_P95_MS", "10000")):
        sys.exit("p95 latency over limit")

if __name__ == "__main__":
    main()
