# IRIS-QEC without classical tools, plus model gate edits (B3)

- Requested by: project owner, in chat, 2026-11-02: "the one which this last B2 run used" (raw gate edits for B3)
- Arm `gen_no_tools_edit` on B3: model rewrites (`llm_propose`) and model edits (`llm_edit`: JSON insert/replace/delete on a
  numbered one-gate-per-line circuit, applied exactly; the model writes its own flag qubits and gates). The prompt lists the
  undetected dangerous faults by the benchmark's own gate index (verified identical to the listing on all 24 inputs).
  No Stim synthesis, peephole, segment rewrite or flag heuristic.
- Model `claude-sonnet-5-5`, effort medium, 32,000 max output tokens; subset bins 0-2 (24 codes), 1,800 s per code
  (same as the tool-free B3 run)
- Cap: $15 (4 chunks x $3.75). Shares the CPU with the background B3 re-grade (1 process).
