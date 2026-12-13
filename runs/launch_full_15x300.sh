#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
O=runs/full-15x300-001
C="--arm gen_no_tools_edit --max-iterations 15 --timeout 300 --max-calls 1000 --max-tokens 32000"
for i in 0 1 2 3; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B1 $C --cap 12.5 --codes-file $O/b1_codes.json --chunk $i --chunks 4 --out $O/B1 > $O/B1/console-c$i.log 2>&1 &
  env/venv-dev/bin/python harness/llm_pilot.py --task B2 $C --cap 18.75 --codes-file $O/b2_codes.json --chunk $i --chunks 4 --out $O/B2 > $O/B2/console-c$i.log 2>&1 &
done
wait
touch $O/B12_DONE
for i in 0 1 2 3 4 5; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B3 $C --cap 4.15 --codes-file $O/b3_codes.json --chunk $i --chunks 6 --out $O/B3 > $O/B3/console-c$i.log 2>&1 &
done
wait
touch $O/DONE
