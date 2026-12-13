# B3 results in the paper's table format (full StabilizerBench)

IRIS-QEC = final configuration (no classical tools + model gate edits), 300 s per code on every code. Every IRIS-QEC circuit is re-graded with the benchmark's oracle.

**TABLE IV (full): B3 Fault Tolerant circuit generation results** on all 190 codes with an input circuit. Max S_cap: 16,178. Strict rule: a circuit counts only if it preserves every generator.

| Model | Config | Avg. of all FT > 0 | # circuits w/ FT > 0 | S_cap | S_qual |
|---|---|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 1 sub / 300s † | 0.281 | 73 | 2,844 | 491 |
| *Published (authors' files)* | | | | | |
| Claude | a / 15 att / 300s | 0.313 | 29 | 848 | 253 |
| Claude | b / 15 att / 300s (93/190 codes ran) | 0.418 | 16 | 324 | 83 |
| Claude | b / 15 att / 900s (73/190 codes ran) | 0.356 | 16 | 418 | 55 |
| Claude | b / 1 att / 900s (81/190 codes ran) | 0.440 | 7 | 216 | 102 |
| Gemini | a / 15 att / 300s | 0.670 | 19 | 270 | 181 |
| Gemini | b / 15 att / 300s (105/190 codes ran) | 0.760 | 12 | 108 | 78 |
| Gemini | b / 15 att / 900s (63/190 codes ran) | 0.720 | 31 | 980 | 656 |
| Gemini | b / 1 att / 900s (62/190 codes ran) | 0.749 | 22 | 532 | 416 |
| GPT | a / 15 att / 300s | 0.352 | 22 | 756 | 211 |
| GPT | b / 15 att / 300s (88/190 codes ran) | 0.335 | 14 | 282 | 50 |
| GPT | b / 15 att / 900s (68/190 codes ran) | 0.366 | 16 | 512 | 129 |
| GPT | b / 1 att / 900s (82/190 codes ran) | 0.370 | 5 | 282 | 89 |

† One official submission per code after model proposals checked locally within 300 s. 73 of 190 codes reached an official submission; the rest count as no valid circuit. Re-grade disagreed with the run's own verdict on 0 code(s). Published rows: the authors' March 2026 runs (GitHub Copilot harness, older prompts); context, not a like-for-like comparison. Stock-harness baselines exist only for the 24 subset codes and are not shown.
