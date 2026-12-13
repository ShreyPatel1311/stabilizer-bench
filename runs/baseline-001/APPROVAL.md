# Approval for live model runs

- Approved by: project owner, in chat, 2026-11-01
- Choice: "Sonnet 5.5, 1 attempt, $15 (Recommended)" (offered as: same model as IRIS-QEC; benchmark's stock agent harness;
  1 attempt per code, 900 s B2 / 300 s B3; hard cap $15 total)
- Harness: upstream `B2/run.py`, `B3/run.py`, `tools/agent.py` at the pinned commit, unmodified, default prompts, through
  `harness/smoke_launcher.py` (DEV-1 max_tokens 16,000; DEV-2 30 requests per code; DEV-6 shared $15 cap with reservations)
- Codes: B2 the 40 codes of `runs/live-b2-001/subset.json`; B3 its bins 0-2 (24 codes)

## Rerun of codes cut short by the account-credit outage (2026-11-01)
26 of 40 B2 codes and 14 of 24 B3 codes have no valid baseline result (credit error, or stopped). They are rerun with
`--only-failed` under the same cumulative $15 cap (shared spend state continues). Failed attempts kept as `<code>/failed-N/`.
B3 rerun is started after the IRIS-QEC B3 run ends, so the two time-limited runs do not compete for CPU.

## B3 completion (2026-11-01): owner asked "B3 on baseline model as well"
The 14 missing B3 codes run with `--only-failed` under the same cumulative $15 cap, concurrently with the IRIS-QEC B3 resume.
