#!/usr/bin/env bash
cd "$(dirname "$0")/.."
set -a; . "${IRIS_ENV_FILE:?set IRIS_ENV_FILE to a .env file that defines ANTHROPIC_API_KEY}"; set +a
export IRIS_QEC_ALLOW_LIVE=1
# IRIS-QEC B3 resume (Anthropic only)
for i in 0 1 2 3; do env -u OPENAI_API_KEY env/venv-dev/bin/python harness/llm_pilot.py --task B3 --timeout 1800 --arm llm_generator --cap 3.61 --max-tokens 32000 --codes-file runs/live-b3-001/remaining.json --chunk $i --chunks 4 --out runs/live-b3-001 > runs/live-b3-001/console-c$i.log 2>&1 & done
# Sonnet baseline B3 completion
env/venv-dev/bin/python harness/run_baseline.py --task B3 --bins 0 1 2 --only-failed --timeout 300 --subset runs/live-b2-001/subset.json --out runs/baseline-001 --env-file <IRIS_ENV_FILE> --cap-usd 15 --price-in 2 --price-out 10 --model claude-sonnet-5-5 --harness anthropic --attempts 1 --workers 2 > runs/baseline-001/console-B3-rerun.log 2>&1 &
# GPT-5.2 baseline B2 and B3
env/venv-dev/bin/python harness/run_baseline.py --task B2 --only-failed --timeout 900 --subset runs/live-b2-001/subset.json --out runs/baseline-gpt52-001 --env-file <IRIS_ENV_FILE> --cap-usd 15 --price-in 1.75 --price-out 14 --model gpt-5.2 --harness openai --attempts 1 --max-tokens 32000 --workers 3 > runs/baseline-gpt52-001/console-B2.log 2>&1 &
env/venv-dev/bin/python harness/run_baseline.py --task B3 --bins 0 1 2 --only-failed --timeout 300 --subset runs/live-b2-001/subset.json --out runs/baseline-gpt52-001 --env-file <IRIS_ENV_FILE> --cap-usd 15 --price-in 1.75 --price-out 14 --model gpt-5.2 --harness openai --attempts 1 --max-tokens 32000 --workers 2 > runs/baseline-gpt52-001/console-B3.log 2>&1 &
wait
echo ALL_DONE > runs/LAUNCH_20261101_DONE
