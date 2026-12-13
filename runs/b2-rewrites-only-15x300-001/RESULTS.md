# Planning ablation (B2, full dataset, 15 steps / 300 s): rewrites only vs final IRIS-QEC

Run: `runs/b2-rewrites-only-15x300-001` (arm `gen_no_tools`: JSON gate edits off, so the planner has no action choice).
Reference: `runs/full-15x300-001` B2 (arm `gen_no_tools_edit`, final IRIS-QEC; main, resume and cap-rerun layers merged;
reproduces 186 successes / S_qual 6,110). Same model, prompts, step limit, time limit and 190 codes.
All 4 processes completed, no cap reached. Scoring: official verifier entries, S_qual = sum of generators x quality over successes.

| | Successes (of 190) | S_qual | Mean q (all codes) |
|---|---|---|---|
| Rewrites only (no action choice) | 136 | 6,234 | 0.514 |
| Rewrites + edits with the planner's order (final) | 186 | 6,110 | 0.511 |

By input two-qubit gates (successes / mean q):

| | ≤249 | 250–572 | 573–932 | >932 |
|---|---|---|---|---|
| Rewrites only | 44 / 0.66 | 45 / 0.72 | 35 / 0.52 | 12 / 0.14 |
| Final | 48 / 0.70 | 46 / 0.72 | 47 / 0.45 | 45 / 0.16 |

- On the 133 codes both succeed, rewrites only reach higher quality (mean 0.717 vs 0.641; better on 69, worse on 50).
- 54 rewrites-only failures, 53 of which the final configuration solves. 46 are above 600 input two-qubit gates:
  every proposal broke a generator (96%) or did not parse (4%); median best proposal preserved 51% of generators.
  With no other action, each search stopped after the 4 retries (mean 3.9 steps, median 58 s of the 300 s).
- 8 small failures: 4 trivial codes where every reply began with prose ("Goal", "We") and 4 where every rewrite broke a generator.
- Reading: the planner's edits act as a safety net. On large circuits, gate edits on the input circuit give a valid,
  modestly better result when whole rewrites fail; rewrites alone gain more per success but succeed far less often.
- Caveat: this run had 4 processes in parallel, the reference 8 (B1 and B2 together). Single run, no repeats.
