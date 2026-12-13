# Planning ablation (B1, all 192 codes, 15 steps / 300 s): rewrites only vs final IRIS-QEC

Run: `runs/b13-rewrites-only-15x300-001/B1` (arm `gen_no_tools`, gate edits off). Reference: `runs/full-15x300-001` B1
(main, resume and cap-rerun layers merged; reproduces 166 solved / S_cap 13,488). All 4 processes completed; no cap reached.

| | Solved (of 192) | S_cap | Model steps | Median time per code |
|---|---|---|---|---|
| Rewrites only | 167 | 13,438 | 371 (all rewrites) | 101 s |
| Final (rewrites + edits) | 166 | 13,488 | 412 (372 rewrites, 40 edits) | 89 s |

By generators (≤38 / 39–80 / 81–132 / >132): rewrites only 42/49, 49/50, 49/51, 27/42; final 41/49, 49/50, 48/51, 28/42.

- In the final run no gate edit ever produced a valid circuit on B1 (0 of 40 edit steps), so edits contributed nothing here.
- The two runs differ on 11 codes in opposite directions (6 solved only by rewrites only, 5 only by the final run),
  which is run-to-run variation and gives a rough noise level of about 5 codes for a single B1 run.
- Reading: on B1 the planner's choice has no measurable effect; the search stops at the first valid circuit and
  only rewrites ever produce one.
