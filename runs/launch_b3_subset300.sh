#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
O=runs/full-notools-edit-001
for i in 0 1 2 3; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B3 --bins 0 1 2 --arm gen_no_tools_edit --cap 1.5 --max-calls 1000 --max-tokens 32000 --timeout 300 --codes-file runs/live-b2-001/subset.json --chunk $i --chunks 4 --out $O/B3-subset300 > $O/B3-subset300/console-c$i.log 2>&1 &
done
wait
touch $O/B3_SUBSET300_DONE
