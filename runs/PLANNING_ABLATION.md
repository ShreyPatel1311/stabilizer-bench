# Planning ablation, all three tasks (15 steps / 300 s, Sonnet 5.5, same codes as the final runs)

"Rewrites only" = final IRIS-QEC with JSON gate edits switched off, so the planner has no choice of action.
Details: `runs/b2-rewrites-only-15x300-001/RESULTS.md`, `runs/b13-rewrites-only-15x300-001/RESULTS_B1.md`, `RESULTS_B3.md`.

| Task | Metric | Rewrites only | Final IRIS-QEC |
|---|---|---|---|
| B1 (192) | Solved / S_cap | 167 / 13,438 | 166 / 13,488 |
| B2 (190) | Successes / S_qual | 136 / 6,234 | 186 / 6,110 |
| B3 (190) | Valid / S_cap / weighted FT | 29 / 1,298 / 326 | 61 / 2,372 / 403 |

- B1: no effect (no edit step ever produced a valid circuit; differences are run-to-run noise of about 5 codes).
- B2: edits rescue large circuits (87 vs 43 successes above 600 input two-qubit gates); rewrites give higher quality when they succeed.
- B3: edits are the main source of valid circuits; without them valid codes fall by half.
- Caveat: single runs; the reference B1/B2 ran with 8 processes in parallel, these with 4 (B3: 6 in both).
