#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
unset OPENAI_API_KEY
export IRIS_QEC_ALLOW_LIVE=1
O=runs/b2-rewrites-only-15x300-001
C="--arm gen_no_tools --max-iterations 15 --timeout 300 --max-calls 1000 --max-tokens 32000"
for i in 0 1 2 3; do
  env/venv-dev/bin/python harness/llm_pilot.py --task B2 $C --cap 30 --codes-file $O/b2_codes.json --chunk $i --chunks 4 --out $O/B2 > $O/B2/console-c$i.log 2>&1 &
done
wait
touch $O/DONE
