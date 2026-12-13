# Results in the paper's table format, IRIS-QEC at "15 att / 300s" (full StabilizerBench)

IRIS-QEC = final configuration (no classical tools + model gate edits). Every IRIS-QEC circuit is re-graded with the benchmark's oracle.

**TABLE II: B1 Circuit Synthesis Results** on all 192 codes. Max S_cap: 16,340.

| Model | Config | Perfect Solve Rate | S_cap |
|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 15 steps / 300s † | 86.5% | 13,488 |
| Stim synthesis (no model) | deterministic | 100.0% | 16,340 |
| *Published (authors' files)* | | | |
| Claude | 1 att / 900s | 79.7% | 10,772 |
| Claude | 15 att / 300s | 25.0% | 1,838 |
| Claude | 15 att / 900s | 72.9% | 8,632 |
| GPT | 1 att / 900s | 80.2% | 10,646 |
| GPT | 15 att / 300s | 24.0% | 1,690 |
| GPT | 15 att / 900s | 71.4% | 8,242 |
| Gemini | 1 att / 900s | 72.4% | 9,358 |
| Gemini | 15 att / 300s | 34.9% | 2,534 |
| Gemini | 15 att / 900s | 64.1% | 7,420 |
| GPT-4.1 | 15 att / 300s (142/192 codes ran) | 0.5% | 4 |

**TABLE III: B2 Circuit Optimization Results** on all 190 codes with an input circuit. Mean G2Q↓ is measured only among successful circuits.

| Model | Config | Success | S_cap | S_qual | Mean G2Q↓ |
|---|---|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 15 steps / 300s † | 97.9% | 15,820 | 6,110 | 49.3% |
| Stim synthesis (no model) | deterministic | 100.0% | 16,178 | 5,666 | 34.0% |
| *Published (authors' files)* | | | | | |
| Claude | 1 att / 900s | 26.3% | 4,028 | 308 | 12.1% |
| Claude | 15 att / 300s | 35.8% | 3,162 | 208 | 11.5% |
| Claude | 15 att / 900s | 73.7% | 9,186 | 2,911 | 28.5% |
| GPT | 1 att / 900s | 28.4% | 4,912 | 148 | 9.1% |
| GPT | 15 att / 300s | 43.2% | 4,154 | 230 | 10.8% |
| GPT | 15 att / 900s | 72.6% | 8,994 | 2,757 | 27.2% |
| Gemini | 1 att / 900s | 65.8% | 7,738 | 2,792 | 34.9% |

**TABLE IV: B3 Fault Tolerant circuit generation results** on all 190 codes with an input circuit. Max S_cap: 16,178. Strict rule: a circuit counts only if it preserves every generator.

| Model | Config | Avg. of all FT > 0 | # circuits w/ FT > 0 | S_cap | S_qual |
|---|---|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 15 steps / 300s † | 0.301 | 61 | 2,372 | 403 |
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

† Up to 15 model proposals per code, each checked locally with the benchmark's checker and its verdict fed back, within 300 s; then one official submission of the best valid circuit. B3: 61 of 190 codes reached an official submission; re-grade disagreed with the run's own verdict on 0. Codes cut short by a laptop suspend or a spending cap were rerun with the same settings and the rerun is used. Published rows: the authors' March 2026 runs (GitHub Copilot harness, older prompts); context, not a like-for-like comparison. Stim synthesis is a classical reference. Stock-harness baselines exist only for the subset and are not shown.
