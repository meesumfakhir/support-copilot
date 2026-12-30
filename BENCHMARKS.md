# Benchmarks

| Run | Model | recall@k | correct\_citation | refusal | tool | p95 | tokens | usd |

| --- | --- | --- | --- | --- | --- | --- | --- | --- |

| Baseline (pre-prompt-tweak) | groq / openai/gpt-oss-20b | 1.0 | 1.0 | 0.889 | 1.0 | 1972.8ms | \[14188, 10827] | $0.00631 |

| Post-prompt-tweak | groq / openai/gpt-oss-20b | 1.0 | 1.0 | 0.944 | 1.0 | 1844.1ms | \[16564, 11395] | $0.00000 |

