# Results in the paper's table format (subset of StabilizerBench)

All systems on the same codes. IRIS-QEC = final runs only (no classical tools + model gate edits, see FINAL_RUNS.md).

**TABLE II (subset): B1 Circuit Synthesis Results** on the same 40 stratified codes. Max S_cap on this subset: 3,530. No stock-harness B1 baseline was run.

| Model | Config | Perfect Solve Rate | S_cap |
|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 1 sub / 900s † | 87.5% | 3,046 |
| Stim synthesis (no model) | deterministic | 100.0% | 3,530 |
| *Published (authors' files)* | | | |
| Claude | 1 att / 900s | 82.5% | 2,404 |
| Claude | 15 att / 300s | 30.0% | 468 |
| Claude | 15 att / 900s | 65.0% | 1,430 |
| GPT | 1 att / 900s | 82.5% | 2,382 |
| GPT | 15 att / 300s | 27.5% | 436 |
| GPT | 15 att / 900s | 67.5% | 1,616 |
| Gemini | 1 att / 900s | 72.5% | 2,138 |
| Gemini | 15 att / 300s | 35.0% | 656 |
| Gemini | 15 att / 900s | 65.0% | 1,794 |
| GPT-4.1 | 15 att / 300s (29/40 codes ran) | 0.0% | 0 |

**TABLE III (subset): B2 Circuit Optimization Results** on the same 40 stratified codes. Max S_cap on this subset: 3,530. Mean G2Q↓ is measured only among successful circuits.

| Model | Config | Success | S_cap | S_qual | Mean G2Q↓ |
|---|---|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 1 sub / 900s † | 100.0% | 3,530 | 1,303 | 47.8% |
| Stock harness (Sonnet 5.5) | 1 att / 900s | 85.0% | 2,826 | 513 | 25.9% |
| Stim synthesis (no model) | deterministic | 100.0% | 3,530 | 1,229 | 33.7% |
| *Published (authors' files)* | | | | | |
| Claude | 1 att / 900s | 17.5% | 594 | 29 | 13.0% |
| Claude | 15 att / 300s | 42.5% | 860 | 82 | 11.5% |
| Claude | 15 att / 900s | 82.5% | 2,472 | 728 | 28.0% |
| GPT | 1 att / 900s | 32.5% | 1,362 | 32 | 8.6% |
| GPT | 15 att / 300s | 37.5% | 846 | 47 | 12.4% |
| GPT | 15 att / 900s | 72.5% | 1,898 | 485 | 24.8% |
| Gemini | 1 att / 900s | 62.5% | 1,464 | 541 | 36.5% |

**TABLE IV (subset): B3 Fault Tolerant circuit generation results** on the same 24 codes (subset bins 0-2). Max S_cap on this subset: 1,218. Strict rule: a circuit counts only if it preserves every generator.

| Model | Config | Avg. of all FT > 0 | # circuits w/ FT > 0 | S_cap | S_qual |
|---|---|---|---|---|---|
| IRIS-QEC (Sonnet 5.5) | 1 sub / 1800s † | 0.165 | 18 | 894 | 99 |
| Stock harness (Sonnet 5.5) | 1 att / 300s | 0.262 | 2 | 28 | 2 |
| *Published (authors' files)* | | | | | |
| Claude | a / 15 att / 300s | 0.410 | 4 | 126 | 35 |
| Claude | b / 15 att / 300s (10/24 codes ran) | 0.479 | 3 | 50 | 25 |
| Claude | b / 15 att / 900s (8/24 codes ran) | 0.288 | 5 | 176 | 28 |
| Claude | b / 1 att / 900s (9/24 codes ran) | 0.702 | 1 | 30 | 21 |
| Gemini | a / 15 att / 300s | 0.368 | 2 | 28 | 1 |
| Gemini | b / 15 att / 300s (14/24 codes ran) | 0.589 | 3 | 48 | 26 |
| Gemini | b / 15 att / 900s (6/24 codes ran) | 0.705 | 3 | 50 | 34 |
| Gemini | b / 1 att / 900s (5/24 codes ran) | 0.827 | 4 | 80 | 68 |
| GPT | a / 15 att / 300s | 0.182 | 4 | 194 | 17 |
| GPT | b / 15 att / 300s (10/24 codes ran) | 0.714 | 1 | 2 | 1 |
| GPT | b / 15 att / 900s (6/24 codes ran) | 0.021 | 1 | 30 | 1 |
| GPT | b / 1 att / 900s (9/24 codes ran) | 0.000 | 0 | 0 | 0 |

† IRIS-QEC makes one official submission per code; before it, up to 12 model proposals (rewrites or gate edits) are checked locally with the benchmark's checker. Stock-harness rows: latest benchmark commit 93208e3, default prompts, direct API harness. Published rows: the authors' March 2026 runs (GitHub Copilot harness, older prompts), recomputed on this subset; they are context, not a like-for-like comparison. Stim synthesis is a classical reference, not an IRIS-QEC result.
