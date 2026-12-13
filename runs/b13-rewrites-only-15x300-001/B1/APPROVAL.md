# Planning ablation: rewrites only, full B1 and B3, "15 att / 300 s"

- Owner in chat, 2026-12-05: "Yes, B2 only, $120" (B2 run, `runs/b2-rewrites-only-15x300-001`), then "can you do the same for
  B1 and B3 as well?!" and "Yes, both, $75" (to: launch rewrites-only B1 and B3 runs with a $75 total cap)
- Arm `gen_no_tools` (= final arm `gen_no_tools_edit` with `llm_edit` also off: no choice between rewrites and gate edits),
  `claude-sonnet-5-5`, 32,000 max output tokens, `--max-iterations 15 --timeout 300 --max-calls 1000`
- Codes: B1 all 192 (`b1_codes.json`, 4 processes); B3 the 190 with an input circuit (`b3_codes.json`, 6 processes)
- Cap: $75 total: B1 $50 (4 x $12.50), B3 $25 (6 x $4.15). Codes left if a cap is reached are reported, not run.
- Order: B1, then B3 alone. Reference: `runs/full-15x300-001` (B1 ran next to B2 with 8 processes; B3 with 6).
