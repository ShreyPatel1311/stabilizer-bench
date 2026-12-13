#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
O=runs/full-notools-edit-001
for i in 0 1 2; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B3 --arm gen_no_tools_edit --cap 3 --max-calls 1000 --max-tokens 32000 --timeout 300 --codes-file $O/b3_c2_resume.json --chunk $i --chunks 3 --out $O/B3/resume_c2 > $O/B3/resume_c2/console-c$i.log 2>&1 &
done
wait
touch $O/B3_RESUME_C2_DONE
