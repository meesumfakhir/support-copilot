import json, re
from .llm import complete, provider
from .retrieval import words
from .schemas import Answer, Citation
from .tools import get_ticket

REFUSAL = "I can't find enough evidence to answer that."

def cite(chunk, quote):
    at = chunk["text"].find(quote)
    if at < 0 or not quote.strip():
        return None
    s = chunk["start"] + at
    return Citation(doc=chunk["doc"], quote=quote, start=s, end=s + len(quote))

def cite_id(ref, quote, chunks):
    """Models cite a chunk id or just its filename. Only retrieved chunks can match."""
    ref = ref.strip("[]")
    for c in chunks:
        if ref in (c["id"], c["doc"]) and (found := cite(c, quote)):
            return found
    return None

def offline(question, chunks):
    q = set(words(question))
    best, score = None, 0.0
    for c in chunks:
        for line in c["text"].splitlines():
            overlap = len(q & set(words(line))) / max(len(q), 1)
            if overlap > score and not line.startswith("#"):
                best, score = (c, line), overlap
    if score < 0.5:
        return REFUSAL, [], 0, 0, 0.0
    return best[1], [cite(*best)], 0, 0, 0.0

def grounded(question, chunks):
    system = ('Answer only from the sources. Reply with JSON only: {"answer": str, "quotes": '
              '[{"id": str, "quote": str}]}. Quotes must be copied exactly. If the sources do not '
              'answer the question, return an empty quotes list. A rule that does not mention the case, '
              'exception or option being asked about does not answer it: do not infer a yes or a no. '
              'Applying a stated number, time window or category to the question is allowed.')
    sources = "\n\n".join(f"[{c['id']}]\n{c['text']}" for c in chunks)
    text, i, o, ms = complete(system, f"{sources}\n\nQuestion: {question}", [c["id"] for c in chunks])
    try:
        data = json.loads(text[text.index("{"): text.rindex("}") + 1])
        cites = [cite_id(q["id"], q["quote"], chunks) for q in data["quotes"]]
        nums = lambda s: set(re.findall(r"\d+", s))
        supported = nums(question + " ".join(c.quote for c in cites if c))
        if cites and all(cites) and nums(str(data["answer"])) <= supported:
            return str(data["answer"]), cites, i, o, ms
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return REFUSAL, [], i, o, ms


def answer(question, index, k=3):
    ticket = re.search(r"\bticket\s*#?\s*(\d+)", question, re.I)
    if ticket:
        n = int(ticket[1])
        row = get_ticket(n) if n < 2**63 else None
        if not row:
            return Answer(status="refused", answer="No such ticket.", tool="get_ticket")
        return Answer(status="answered", answer=f"Ticket {row[0]} is {row[1]}: {row[2]}", tool="get_ticket")
    chunks = index.search(question, k)
    generate = offline if provider() == "mock" else grounded
    text, cites, i, o, ms = generate(question, chunks) if chunks else (REFUSAL, [], 0, 0, 0.0)
    return Answer(status="answered" if cites else "refused", answer=text, citations=cites,
                  chunk_ids=[c["id"] for c in chunks], input_tokens=i, output_tokens=o, llm_ms=ms)