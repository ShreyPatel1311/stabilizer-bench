# IRIS-QEC without classical tools, plus model gate edits (B2)

- Requested by: project owner, in chat, 2026-11-02: "in tool free version can you try sonnet type gate editable changes into it?!"
- Arm `gen_no_tools_edit`: as `gen_no_tools`, plus the `llm_edit` action (model returns JSON edits on a numbered
  one-gate-per-line listing; IRIS-QEC applies them; the benchmark checker verifies) and feedback that names the generators
  the previous attempt broke. Size-aware order: edits before whole rewrites when the current circuit has > 600 two-qubit gates.
- Model `claude-sonnet-5-5`, effort medium, 32,000 max output tokens; 40 subset codes, 900 s per code (same as `gen_no_tools`)
- Cap: $30 (6 chunks x $5), same as the tool-free B2 run
