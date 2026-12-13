#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
O=runs/full-15x300-001
C="--arm gen_no_tools_edit --max-iterations 15 --timeout 300 --max-calls 1000 --max-tokens 32000"
env/venv-dev/bin/python harness/llm_pilot.py --task B1 $C --cap 2.5 --codes-file $O/b1_cap_rerun.json --out $O/B1/cap_rerun > $O/B1/cap_rerun/console.log 2>&1 &
for i in 0 1 2 3; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B2 $C --cap 5.5 --codes-file $O/b2_cap_rerun.json --chunk $i --chunks 4 --out $O/B2/cap_rerun > $O/B2/cap_rerun/console-c$i.log 2>&1 &
done
for i in 0 1; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B3 $C --cap 2.9 --codes-file $O/b3_cap_rerun.json --chunk $i --chunks 2 --out $O/B3/cap_rerun > $O/B3/cap_rerun/console-c$i.log 2>&1 &
done
wait
touch $O/CAP_RERUN_DONE
