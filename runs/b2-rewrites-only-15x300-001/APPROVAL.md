# Planning ablation: rewrites only, full B2, "15 att / 300 s"

- Owner in chat, 2026-12-05: "Yes, B2 only, $120" (to: launch a paid rewrites-only run on full B2 to ablate the planner)
- Purpose: remove the planner's choice between whole-circuit rewrites (`llm_propose`) and JSON gate edits (`llm_edit`);
  only rewrites remain. Compare against the final IRIS-QEC B2 result in `runs/full-15x300-001`.
- Arm `gen_no_tools` (= final arm `gen_no_tools_edit` with `llm_edit` also off), `claude-sonnet-5-5`, 32,000 max output tokens,
  `--max-iterations 15 --timeout 300 --max-calls 1000`
- Codes: the same 190 B2 codes (`b2_codes.json`), 4 processes
- Cap: $120 total (4 x $30). Codes left if a cap is reached are reported, not run, without a new approval.
- Difference from the reference run: that run had 8 processes in parallel (B1 + B2); this one has 4.
