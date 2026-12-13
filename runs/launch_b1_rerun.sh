#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
for i in 0 1 2 3; do env/venv-dev/bin/python harness/llm_pilot.py --task B1 --arm gen_no_tools_edit --cap 5 --max-tokens 32000 --timeout 900 --codes-file runs/live-b1-notools-edit-001/remaining.json --chunk $i --chunks 4 --out runs/live-b1-notools-edit-001/rerun > runs/live-b1-notools-edit-001/rerun/console-c$i.log 2>&1 & done
wait
