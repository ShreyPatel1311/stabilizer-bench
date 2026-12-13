# Resume after the laptop suspends (same run, same $150 approval)

- Owner in chat, 2026-11-14: "then start everything" (after the processes stalled on connections broken by a lid-close suspend)
- The stalled B1/B2 processes were stopped. Resumed with identical settings: codes never finished plus every code whose 300 s
  window overlapped a suspend (`harness/sleep_affected.py`; `b1_sleep_rerun.json`, `b2_sleep_rerun.json`), listed in
  `b1_resume.json` (40) and `b2_resume.json` (90). For those codes the resume result replaces the earlier one.
- B3 starts at the same time instead of after B1/B2.
- Spend before resume: B1 $35.04, B2 $50.41. Remaining $64.55 of the $150 is reallocated: B1 $12 (4 x $3), B2 $40 (4 x $10),
  B3 $12.50 (6 x $2.08). Codes left if a cap is reached are reported, not run, without a new approval.
