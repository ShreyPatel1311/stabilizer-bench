# Mechanistic analysis: IRIS-QEC against the published baseline agents (B1 and B2, full dataset)

IRIS-QEC: runs/full-15x300-001 (Sonnet 5.5, up to 15 checked proposals within 300 s, one submission per code). Published agents: the authors' per-code result files. All numbers are read from stored files; no model calls.

## B1: state preparation (192 codes)

### B1.1 Solve rate by code size (generator count quartiles)

| Agent | ≤38 gen. | 39–80 gen. | 81–132 gen. | >132 gen. | All |
|---|---|---|---|---|---|
| **IRIS-QEC 15 steps / 300 s** | 84% | 98% | 94% | 67% | 86% |
| Claude 1 att / 900s | 94% | 98% | 84% | 36% | 80% |
| Claude 15 att / 300s | 53% | 40% | 4% | 0% | 25% |
| Claude 15 att / 900s | 98% | 100% | 71% | 14% | 73% |
| GPT 1 att / 900s | 98% | 98% | 84% | 33% | 80% |
| GPT 15 att / 300s | 51% | 42% | 0% | 0% | 24% |
| GPT 15 att / 900s | 100% | 98% | 67% | 12% | 71% |
| Gemini 1 att / 900s | 96% | 88% | 65% | 36% | 72% |
| Gemini 15 att / 300s | 82% | 48% | 6% | 0% | 35% |
| Gemini 15 att / 900s | 98% | 88% | 39% | 26% | 64% |
| Stim synthesis (classical) | 100% | 100% | 100% | 100% | 100% |

Bin sizes: ≤38: 49, 39–80: 50, 81–132: 51, >132: 42

### B1.2 Which codes each side solves

| Comparison | Both | IRIS-QEC only | Baseline only | Neither |
|---|---|---|---|---|
| vs best single published config (GPT 1 att / 900s) | 141 | 25 | 13 | 13 |
| vs union of all 10 published configs | 159 | 7 | 19 | 7 |

Mean generator count of codes solved only by IRIS-QEC vs GPT 1 att / 900s: 144; solved only by the baseline: 58.

### B1.3 Same model, with and without the verify-and-revise loop

The first IRIS-QEC proposal is what Sonnet 5.5 produces from the prompt alone; everything after it uses checker feedback. Comparing the two isolates the loop from the model.

| | Codes solved | S_cap |
|---|---|---|
| First proposal only (one-shot Sonnet 5.5) | 121 (63%) | 8,714 |
| After verify-and-revise (official result) | 166 (86%) | 13,488 |

The loop rescues 45 codes whose first proposal failed (mean 106 generators, against 72 for codes solved at once). Step at which the first valid circuit appeared: step 1: 121, step 2: 28, step 3: 8, step 4: 4, step 5: 3, step 6: 2.
First proposals that failed: 71; of these, 45 were repaired.

### B1.4 How IRIS-QEC fails

26 codes without a valid circuit (mean 110 generators):

- generators broken (<90%): 15
- every proposal unparsable: 6
- near miss (≥90% generators): 5

Codes where no proposal parsed: Iceberg Code m=2 (2 gen., 4 proposals, first error: parse: Gate not found: 'Goal'); Iceberg Code m=3 (2 gen., 4 proposals, first error: parse: Gate not found: 'Target'); Iceberg Code m=4 (2 gen., 4 proposals, first error: parse: Gate not found: 'Two'); Hypercube Code l=1 (2 gen., 4 proposals, first error: parse: Gate not found: 'Goal'); 4-Qubit Detector Code (2 gen., 4 proposals, first error: parse: Gate not found: 'Goal'); (4-Qubit Detector Code) * (Perfect 5-Qubit Code) (18 gen., 4 proposals, first error: ungradable: Malformed CZ instruction with odd #qub).
6 of these 6 are solved by at least one published configuration. The verdict was fed back after each failure, yet the same kind of error recurred, and the stopping rule ended the search after a few seconds.

Across all 412 B1 proposals, 43 did not parse or grade (malformed gate targets: 22, prose or text in place of a circuit: 21). The checker rejects these before they can become the submission.

### B1.5 Time and cost

| Agent | No circuit returned | Median time per code (s) | Median time, solved codes (s) |
|---|---|---|---|
| IRIS-QEC 15 steps / 300 s | 26 | 87 | 81 |
| Claude 1 att / 900s | 29 | 137 | 108 |
| Claude 15 att / 300s | 141 | 302 | 92 |
| Claude 15 att / 900s | 48 | 236 | 136 |
| GPT 1 att / 900s | 31 | 140 | 102 |
| GPT 15 att / 300s | 141 | 302 | 109 |
| GPT 15 att / 900s | 53 | 230 | 136 |
| Gemini 1 att / 900s | 32 | 292 | 202 |
| Gemini 15 att / 300s | 124 | 302 | 172 |
| Gemini 15 att / 900s | 58 | 399 | 192 |

IRIS-QEC submits only verified circuits, so its 'no circuit returned' count equals its failures; for the published agents it counts runs that ended before the final circuit tool was called.

IRIS-QEC model spend on B1: $42.83 for 412 model calls (6.88 M input, 2.91 M output tokens); $0.258 per solved code. The published runs did not record token use.

## B2: circuit optimization (190 codes with an input circuit)

### B2.1 Success and mean quality q by input size (input two-qubit gate quartiles)

Each cell: success rate / mean q over all codes in the bin (q = 0 for a failure).

| Agent | ≤249 2Q | 250–572 2Q | 573–932 2Q | >932 2Q | All |
|---|---|---|---|---|---|
| **IRIS-QEC 15 steps / 300 s** | 98% / 0.70 | 98% / 0.72 | 100% / 0.45 | 96% / 0.16 | 98% / 0.51 |
| Claude 1 att / 900s | 22% / 0.06 | 30% / 0.05 | 30% / 0.02 | 23% / 0.01 | 26% / 0.03 |
| Claude 15 att / 300s | 71% / 0.09 | 47% / 0.07 | 23% / 0.00 | 0% / 0.00 | 36% / 0.04 |
| Claude 15 att / 900s | 98% / 0.35 | 96% / 0.37 | 70% / 0.21 | 30% / 0.07 | 74% / 0.25 |
| GPT 1 att / 900s | 29% / 0.07 | 19% / 0.01 | 23% / 0.01 | 43% / 0.01 | 28% / 0.02 |
| GPT 15 att / 300s | 80% / 0.14 | 60% / 0.03 | 23% / 0.01 | 9% / 0.00 | 43% / 0.05 |
| GPT 15 att / 900s | 94% / 0.35 | 100% / 0.36 | 64% / 0.19 | 32% / 0.07 | 73% / 0.24 |
| Gemini 1 att / 900s | 98% / 0.47 | 79% / 0.30 | 66% / 0.24 | 19% / 0.04 | 66% / 0.27 |
| Stim synthesis (classical) | 100% / 0.45 | 100% / 0.41 | 100% / 0.36 | 100% / 0.31 | 100% / 0.39 |

Per code, IRIS-QEC has a higher q than Stim on 125 of 190 codes and a higher q than the best of all 7 published configurations on 144; the best published configuration beats IRIS-QEC on 37.

### B2.2 Same model, with and without the loop; quality gained per step

Best valid quality reached within the first k proposals (mean over all 190 codes; a code with no valid proposal yet counts as 0). Step 1 is one-shot Sonnet 5.5.

| k proposals | 1 | 2 | 3 | 5 | 9 | 12 | 15 |
|---|---|---|---|---|---|---|---|
| Mean best q | 0.268 | 0.342 | 0.352 | 0.373 | 0.508 | 0.511 | 0.511 |
| Codes with a valid improvement | 105 | 161 | 172 | 184 | 186 | 186 | 186 |

One-shot Sonnet 5.5 (first proposal) succeeds on 105 codes (S_qual 2,272); the official result succeeds on 186 (S_qual 6,110).

### B2.3 Whole-circuit rewrites against gate edits

| Action | Proposals | Valid and better | Improvements of the incumbent | Share of S_qual gained | Codes where it made the final circuit |
|---|---|---|---|---|---|
| whole-circuit rewrite | 936 | 69% | 213 | 97% | 135 |
| JSON gate edit | 847 | 89% | 145 | 3% | 51 |

S_qual gained by step position. The planner tries JSON edits before whole rewrites when the incumbent has more than 600 two-qubit gates (89 codes) and rewrites first otherwise (101 codes).

| Inputs | Steps 1–5, rewrite | Steps 1–5, edit | Steps 6+, rewrite | Steps 6+, edit |
|---|---|---|---|---|
| ≤600 2Q (rewrite first) | 2,987 | 8 | 59 | 11 |
| >600 2Q (edits first) | 132 | 131 | 2,772 | 10 |

Steps taken after a code's last improvement: 1045 of 1783 (59%). These are the retries and the other action's turn that the stopping rule requires before it ends a search.

### B2.4 How the published agents use their checker (from their logged evaluations)

Invalid = unparsable or at least one generator broken (a correct circuit that is not yet better counts as valid here, as in the authors' logs).

| Agent | No circuit returned | Median checker calls | Codes with >15 calls | Invalid share of calls | Codes where a valid, better circuit was checked but not submitted | Codes submitted below the best checked q |
|---|---|---|---|---|---|---|
| Claude 1 att / 900s | 140 | 1 | 0 | 68% | 0 | 0 |
| Claude 15 att / 300s | 122 | 0 | 5 | 68% | 0 | 0 |
| Claude 15 att / 900s | 50 | 2 | 0 | 32% | 0 | 1 |
| GPT 1 att / 900s | 136 | 1 | 0 | 67% | 0 | 0 |
| GPT 15 att / 300s | 108 | 0 | 7 | 65% | 0 | 0 |
| GPT 15 att / 900s | 52 | 2 | 3 | 40% | 0 | 1 |
| Gemini 1 att / 900s | 65 | 1 | 0 | 11% | 0 | 1 |
| **IRIS-QEC 15 steps / 300 s** | 4 | 9 | 0 | 17% | 0 | 0 |

For the published agents the attempt limit is prompt text, so call counts can exceed it, and the agent decides what to submit. In IRIS-QEC the harness counts steps and always submits the best valid circuit it has checked; it submits nothing when no checked circuit is valid, so its 'no circuit returned' count equals its failures. For the published agents the count also includes runs that ended (time limit or the agent stopping) before the final circuit tool was called.

### B2.5 Failures, time and cost

4 IRIS-QEC failures: generators broken (<90%): 2; generators kept but never better than input: 2.

| Agent | Median time per code (s) |
|---|---|
| IRIS-QEC 15 steps / 300 s | 173 |
| Claude 1 att / 900s | 72 |
| Claude 15 att / 300s | 109 |
| Claude 15 att / 900s | 138 |
| GPT 1 att / 900s | 67 |
| GPT 15 att / 300s | 126 |
| GPT 15 att / 900s | 132 |
| Gemini 1 att / 900s | 413 |

IRIS-QEC model spend on B2: $100.06 for 1783 model calls (29.42 M input, 4.12 M output tokens); median model latency 7 s per call. On the largest quartile of inputs (>932 two-qubit gates) the median number of proposals is 10, against 9 on the smallest.

