# Mock-mode error analysis (says nothing about the LLM)

Fix tried: exclude superseded policies from the index.

Before: `mock extractive {'recall@k': 1.0, 'correct\_citation': 0.793, 'refusal': 0.588, 'tool': 1.0} p95=0.9ms tokens=\[0, 0] usd=0.00000 failed=\['q06 correct\_citation', 'q16 refusal', 'q25 correct\_citation', 'q26 correct\_citation', 'q27 correct\_citation', 'q28 correct\_citation', 'q35 correct\_citation', 'q40 refusal', 'q41 refusal', 'q43 refusal', 'q45 refusal', 'q46 refusal', 'q48 refusal']`

After: `mock extractive {'recall@k': 1.0, 'correct\_citation': 0.828, 'refusal': 0.588, 'tool': 1.0} p95=0.5ms tokens=\[0, 0] usd=0.00000 failed=\['q16 refusal', 'q25 correct\_citation', 'q26 correct\_citation', 'q27 correct\_citation', 'q28 correct\_citation', 'q35 correct\_citation', 'q40 refusal', 'q41 refusal', 'q43 refusal', 'q45 refusal', 'q46 refusal', 'q48 refusal']`

\# Groq (`openai/gpt-oss-20b`) error analysis

\- Citation bug (fixed): validator required exact chunk IDs (`returns.md:0`) instead of filenames (`returns.md`). Fixed in `app/answer.py` and `tests/test\_app.py`; `correct\_citation` went from 0.769 to 1.0.

\- Baseline: `{'recall@k': 1.0, 'correct\_citation': 1.0, 'refusal': 0.889, 'tool': 1.0}` `p95=1972.8ms` `tokens=\[14188, 10827]` `usd=0.00631` `failed=\['q43 refusal', 'q46 refusal']` (refusal 16/18).

\- Prompt tweak: tightened refusal instruction in `app/answer.py` so rules that don't mention the asked case can't be turned into a yes/no. On targeted re-check, `q43` now refuses cleanly.

\- `q46`, known failure: the model inferred "no weekend delivery" from "business days". The quote is real but doesn't state the conclusion. Left unfixed to avoid tuning the prompt to one test question.

