# Run records

Only the runs used in the manuscript are kept. Each run folder holds, per process, the run manifest, the execution trace,
every candidate circuit with its lineage (`artifacts/`, `artifacts.jsonl`), every verifier exchange (`verifier.jsonl`),
the attempts, the claims and the cost ledger. Tables built from them are in the `*.md` files of this folder.

| Run | Used for | Launch script |
|---|---|---|
| `full-15x300-001/` | Main campaign, B1 (192), B2 (190), B3 (190): up to 15 proposals, 300 s per code. Layers: main, `resume` (codes cut by a laptop suspend), `cap_rerun` (codes cut by a spending cap); `b3_recheck.json` caches the B3 re-grades | `launch_full_15x300*.sh` |
| `b2-rewrites-only-15x300-001/` | Planning ablation, B2 (gate edits off) | `launch_b2_rewrites_only.sh` |
| `b13-rewrites-only-15x300-001/` | Planning ablation, B1 and B3 (gate edits off) | `launch_b13_rewrites_only.sh` |
| `full-001/` | Stim synthesis baseline, the pipeline with the model switched off (`B1-full`, `B2-full`; `*-seeds_only` gives identical results) | `python -m iris_qec run --task B1 --provider none --run-id B1-full --out runs/full-001` (B2 likewise) |
| `live-b1-notools-edit-001/`, `live-b2-notools-edit-001/` | Appendix: development runs on the 40 code subset, one submission after up to 12 proposals, 900 s | `launch_b1_notools_edit.sh`, `launch_b1_rerun.sh`, `launch_notools_edit.sh` |
| `live-b3-notools-edit-001/` | Appendix: development run of B3 on 24 codes, 1,800 s | `launch_b3_notools_edit.sh` |
| `full-notools-edit-001/` | Appendix: development run of B3 on all 190 codes, one submission, 300 s (`B3`, `B3/resume_c2`, `B3-subset300`) | `launch_full_b3.sh`, `launch_b3_subset300.sh`, `launch_b3_resume_c2.sh` |
| `baseline-001/` | Appendix: stock benchmark harness with the same model on the 40 code subset | `launch_20261101.sh` |
| `live-b2-001/subset.json` | The 40 code subset (stratified by size, fixed seed; `harness/select_subset.py`) | |

| Table file | Script |
|---|---|
| `PAPER_TABLES_15x300.md` | `harness/paper_tables_15x300.py` |
| `MECHANISTIC_B1B2.md`, `MECHANISTIC_B1B2_FINDINGS.md` | `harness/mechanistic_b1b2.py` |
| `PLANNING_ABLATION.md` | `harness/planning_ablation.py` |
| `PAPER_TABLES.md`, `PAPER_TABLES_B3_FULL.md` | `harness/paper_tables.py`, `harness/paper_tables_b3_full.py` |

Reporting rule: within a layer, the first completed attempt of a code counts; a later layer replaces earlier ones only
for the codes it lists. Absolute local paths in these records were replaced by `<repo>` and `<workspace>`.
