# Planning ablation (B3, 190 codes with an input circuit, 15 steps / 300 s): rewrites only vs final IRIS-QEC

Run: `runs/b13-rewrites-only-15x300-001/B3` (arm `gen_no_tools`, gate edits off). Reference: `runs/full-15x300-001` B3
(main and cap-rerun layers merged). Every submitted circuit re-graded with the benchmark's oracle, strict rule
(all generators preserved); the reference reproduces the paper table row (61 / 2,372 / 403 / mean FT 0.301).
All 6 processes completed; no cap reached. Re-grade cache: `b3_regrade_cache.json`.

| | Valid (of 190) | S_cap | Generator-weighted FT | Mean FT (valid codes) |
|---|---|---|---|---|
| Rewrites only | 29 | 1,298 | 326 | 0.375 |
| Final (rewrites + edits) | 61 | 2,372 | 403 | 0.301 |

Valid by generators (≤38 / 39–80 / 81–132 / >132): rewrites only 17/49, 7/49, 2/50, 3/42; final 40/49, 15/49, 4/50, 2/42.

- Final run: of its 61 valid codes, 11 were reached only through gate edits, 33 through both edits and rewrites, 17 only through rewrites.
  45% of its edit steps (106 of 235) were valid, against 35% of rewrites (155 of 439).
- Rewrites only: 21% of rewrites were valid (67 of 332); 71% broke a generator and 9% did not parse.
- Only 1.7 model steps per code on average (final: 3.5): each rewrite is slow and B3 fault checks are slow, so the 300 s
  runs out after one or two rewrites.
- 36 codes valid only in the final run, 4 only in rewrites only. On the 25 codes valid in both, the final run's FT is higher
  (0.472 vs 0.413); the higher mean FT of rewrites only comes from which codes it solves, not better circuits.
- Reading: on B3 the edits are the main source of valid circuits, especially on small codes (40 vs 17 valid at ≤38
  generators): adding flags by local edits to a valid input keeps the generators intact far more often than rewriting.
