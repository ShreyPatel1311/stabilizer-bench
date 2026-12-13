# IRIS-QEC full benchmark, "15 att / 300s" setting, B1 + B2 + B3

- Requested by: project owner, in chat, 2026-11-13: "can you just do with this config 15 att/300s for all three tasks?!"
- Setup chosen in chat: "15 proposals, 300 s": up to 15 planner steps (model proposals, each checked by the benchmark's
  checker with its verdict fed back) within 300 s per code, then one official submission of the best valid circuit
  (`--max-iterations 15 --timeout 300`; the earlier final runs used 12 steps and 900 s for B1/B2, 300 s for B3)
- Arm `gen_no_tools_edit` (the final IRIS-QEC configuration), `claude-sonnet-5-5`, effort medium, 32,000 max output tokens,
  `--max-calls 1000`
- Codes: B1 all 192 (`b1_codes.json`); B2 and B3 the 190 with an input circuit (`b2_codes.json`, `b3_codes.json`)
- Cap chosen in chat: "$150 total": B1 $50 (4 x $12.50), B2 $75 (4 x $18.75), B3 $25 (6 x $4.15)
- Order: B1 and B2 together, then B3 alone, so B3's CPU-heavy fault checks do not compete for the 300 s with other runs
