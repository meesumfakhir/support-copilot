# q02 error note
Retrieval was fine (recall@3 passed); the mock answerer refused because "return" did not match "returned" (overlap 2/5 < 0.5).
Fix: strip "ed"/"s" suffixes in the tokenizer (3/5). Not a chunk-boundary problem; this says nothing about LLM behaviour.
Status under openai/gpt-oss-20b: not yet verified.
