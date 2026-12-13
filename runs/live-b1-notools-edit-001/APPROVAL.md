# IRIS-QEC final setup on B1: no classical tools + model gate edits

- Requested by: project owner, in chat, 2026-11-02: "run IRIS tool-free+edits on B1 now if B3 is over" (starts automatically
  when the B3 edit run's processes exit)
- Arm `gen_no_tools_edit` on B1: the model writes a state-preparation circuit from the generators (`llm_propose`), then repairs
  its best draft with JSON gate edits (`llm_edit`, applied exactly) using the list of failing generators; stops at the first
  circuit that makes every generator a +1 eigenstate. No Stim synthesis or peephole.
- Model `claude-sonnet-5-5`, effort medium, 32,000 max output tokens; the 40 subset codes (`live-b2-001/subset.json`, same names
  in B1); 900 s per code (the paper's B1 setting)
- Cap: $30 (6 chunks x $5)

## Crash on malformed model output (2026-11-02 ~04:00 UTC)
Chunks c1, c2, c4 crashed: the benchmark's metric function raised on a model circuit with an odd-target CZ, and an unparsable
first draft became the current best (B1 has no input circuit). Fixed in `iris_qec/verifier.py` (any ungradable candidate is a
rejected verdict) and `iris_qec/pipeline.py` (unparsable text never becomes the best); test added. Behaviour on parsable
circuits is unchanged, so the finished B2/B3 final runs are unaffected. Finished codes are kept (first completed attempt);
the 14 unfinished codes rerun in `rerun/` (4 chunks x $5; $5.61 spent before; bound $25.61 <= $30). Crashed chunks kept in
`crashed-malformed/`.
