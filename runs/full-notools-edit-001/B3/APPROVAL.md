# IRIS-QEC full benchmark, B3 (final configuration, 300 s per code)

- Requested by: project owner, in chat, 2026-11-12: "can you start the full run for B3 as well?!"; cap chosen in chat: "$90 total";
  then "so keep the timeout for only 300s and not 1800s"
- Arm `gen_no_tools_edit` (the final IRIS-QEC configuration), model `claude-sonnet-5-5`, effort medium, 32,000 max output
  tokens, 300 s per code (the published agents' B3 setting; the 24-code subset run used 1,800 s)
- Codes: the 166 B3 codes with an input circuit not in the subset (`b3_remaining.json`)
- The first launch at 1,800 s was stopped after $3.28 and moved to `B3-aborted-1800s/` (not used for results)
- Cap: $84 (6 chunks x $14), keeping the total within the $90 approved; `--max-calls 1000`
