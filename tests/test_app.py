import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app, index as app_index
from app.retrieval import DOCS

client = TestClient(app)

def test_citation_span_matches_source(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    c = client.post("/ask", json={"question": "What is the API rate limit?"}).json()["citations"][0]
    assert (DOCS / c["doc"]).read_text()[c["start"]:c["end"]] == c["quote"]

def test_refuses_without_evidence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert client.post("/ask", json={"question": "Who is the CEO?"}).json()["status"] == "refused"

def test_golden_quotes_exist():
    for line in Path("evals/golden.jsonl").read_text().splitlines():
        for e in json.loads(line).get("evidence", []):
            assert e["quote"] in (DOCS / e["doc"]).read_text()

def test_invented_quote_is_refused(monkeypatch):
    from app import answer as a
    monkeypatch.setenv("PROVIDER", "groq")
    reply = '{"answer": "yes", "quotes": [{"id": "api.md:0", "quote": "made up"}]}'
    monkeypatch.setattr(a, "complete", lambda s, u, ids: (reply, 1, 1, 1.0))
    assert a.answer("What is the API rate limit?", app_index).status == "refused"

def test_superseded_docs_are_not_indexed():
    assert not any("2023" in c["doc"] or c["doc"] == "api_v1.md" for c in app_index.chunks)

def test_unsupported_number_is_refused(monkeypatch):
    from app import answer as a
    monkeypatch.setenv("PROVIDER", "groq")
    reply = '{"answer": "999 per minute", "quotes": [{"id": "api.md:0", "quote": "100 requests per minute"}]}'
    monkeypatch.setattr(a, "complete", lambda s, u, ids: (reply, 1, 1, 1.0))
    assert a.answer("What is the API rate limit?", app_index).status == "refused"


def test_citation_id_may_be_filename():
    from app.answer import cite_id
    chunks = [{"id": "a.md:0", "doc": "a.md", "start": 0, "text": "First rule."},
              {"id": "a.md:50", "doc": "a.md", "start": 50, "text": "Second rule."}]
    assert cite_id("a.md", "Second rule.", chunks).start == 50
    assert cite_id("[a.md:0]", "First rule.", chunks).start == 0
    assert cite_id("b.md", "First rule.", chunks) is None
    assert cite_id("a.md", "Made up.", chunks) is None
