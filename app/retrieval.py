import hashlib, json, math, os, re, sqlite3
from pathlib import Path

DOCS = Path(__file__).parents[1] / "data" / "docs"
STOP = set("a an the is are be to of in on for do does can i my how what when we our it after within".split())

def words(text):
    return [re.sub(r"(?<=\w{3})(ed|s)$", "", w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

def embed(text):
    if os.getenv("EMBEDDER") == "bedrock":
        import boto3
        body = json.dumps({"inputText": text})
        r = boto3.client("bedrock-runtime").invoke_model(modelId="amazon.titan-embed-text-v2:0", body=body)
        return json.loads(r["body"].read())["embedding"]
    v = [0.0] * 256  # offline stand-in: hashed words, NOT semantic
    for w in words(text):
        v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 256] += 1
    return v

def cosine(a, b):
    n = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / n if n else 0.0

class Index:
    def __init__(self, size=200):
        self.chunks = []
        for path in sorted(DOCS.glob("*.md")):
            buf = []
            def flush():
                if buf:
                    s, e = buf[0].start(), buf[-1].end()
                    self.chunks.append({"id": f"{path.name}:{s}", "doc": path.name, "start": s, "text": text[s:e]})
                    buf.clear()
            text = path.read_text(encoding="utf-8")
            if "Status: superseded" in text and not os.getenv("INCLUDE_SUPERSEDED"):
                continue
            for m in re.finditer(r"[^\n]+", text):
                if buf and m.end() - buf[0].start() > size:
                    flush()
                buf.append(m)
            flush()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("CREATE VIRTUAL TABLE f USING fts5(body, tokenize='porter')")
        self.db.executemany("INSERT INTO f(rowid, body) VALUES (?,?)", [(i, c["text"]) for i, c in enumerate(self.chunks)])
        self.vectors = [embed(c["text"]) for c in self.chunks]

    def search(self, query, k=3):
        terms = " OR ".join(f'"{w}"' for w in words(query))
        keyword = [r[0] for r in self.db.execute("SELECT rowid FROM f WHERE f MATCH ? ORDER BY bm25(f)", (terms,))] if terms else []
        q = embed(query)
        sims = [cosine(q, v) for v in self.vectors]
        vector = sorted((i for i in range(len(sims)) if sims[i] > 0), key=lambda i: -sims[i])
        score = {}
        for ranking in (keyword, vector):  # reciprocal rank fusion
            for rank, i in enumerate(ranking):
                score[i] = score.get(i, 0) + 1 / (60 + rank)
        return [self.chunks[i] for i in sorted(score, key=lambda i: -score[i])[:k]]
