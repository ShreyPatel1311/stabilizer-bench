# B3 chunk 2 resume (same run, same approval)

- Part of the full B3 run approved in chat on 2026-11-12 ("$90 total"; "keep the timeout for only 300s"); see `../APPROVAL.md`
- Chunk 2 stopped on 2026-11-13 at 10:20Z with an API 500 "credential validation failed" after the SDK's retries; its other
  chunks finished normally. The 18 chunk 2 codes without a submission (`b3_c2_resume.json`) are rerun here with the same
  settings; the code that was in progress at the crash is among them and is rerun from scratch.
- Cap: $9 (3 chunks x $3), inside the $84 already allocated to `B3/`
