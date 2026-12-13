# IRIS-QEC B3 subset rerun at 300 s per code

- Requested by: project owner, in chat, 2026-11-12: "Yes, rerun them" (the 24 B3 subset codes at 300 s, so the whole B3
  table uses one time limit); extra cap chosen in chat: "Add $6" (approved B3 total now $96)
- Same arm, model and settings as `B3/` (gen_no_tools_edit, claude-sonnet-5-5, effort medium, 32,000 max output tokens, 300 s)
- Codes: bins 0-2 of `runs/live-b2-001/subset.json` (24 codes); replaces `live-b3-notools-edit-001/` (1,800 s) in the full table
- Cap: $6 (4 chunks x $1.50); `--max-calls 1000`
