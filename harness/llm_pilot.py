"""Live IRIS-QEC pilot (Anthropic API) on B2 base codes where the published agents beat the offline pipeline.

One run per arm; all codes in an arm share one spend guard, so `--cap` bounds that arm's total spend.
Needs ANTHROPIC_API_KEY and IRIS_QEC_ALLOW_LIVE=1 in the environment.

Usage: python harness/llm_pilot.py --arm full --cap 4 --out runs/llm-pilot-001
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from iris_qec.config import COMPONENTS, Budget, Pricing, RunConfig  # noqa: E402
from iris_qec.pipeline import run, score  # noqa: E402

MODEL = "claude-sonnet-5-5"
PRICING = Pricing(2.0, 10.0, "claude-api skill model table (cached 2026-10-06): claude-sonnet-5-5 $2/$10 per MTok")
# B2 base codes where the best published agent used far fewer two-qubit gates than the offline pipeline
CODES = ["Shor", "Hamming", "Golay", "Hypercube Code l=2", "Hex Color Code d=5", "Hex Color Code d=7",
         "Square Octagon Color Code d=7", "Rotated Surface Code d=5"]
ARMS = {'full': ['llm_edit'], 'llm_generator': ['llm_planner', 'llm_edit'], 'gen_no_feedback': ['llm_planner', 'feedback', 'llm_edit'], 'gen_no_classical_seed': ['llm_planner', 'classical_seed', 'llm_edit'], 'gen_no_tools': ['llm_planner', 'classical_seed', 'classical_tools', 'llm_edit'], 'no_epistemic': ['epistemic', 'llm_edit'], 'no_claims': ['claims', 'llm_edit'], 'no_ablation_targeting': ['ablation_targeting', 'llm_edit'], 'gen_no_tools_edit': ['llm_planner', 'classical_seed', 'classical_tools']}  # llm_edit listed = off; only *_edit arms use model edits


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--arm", required=True, choices=list(ARMS))
    p.add_argument("--cap", type=float, required=True, help="USD hard cap for this arm")
    p.add_argument("--out", default="runs/llm-pilot-001")
    p.add_argument("--codes", nargs="*", default=CODES)
    p.add_argument("--max-calls", type=int, default=200)
    p.add_argument("--max-tokens", type=int, default=8000, help="max output tokens per call")
    p.add_argument("--codes-file", help="subset.json from harness/select_subset.py (overrides --codes)")
    p.add_argument("--chunk", type=int, default=0, help="run only codes i, i+k, i+2k, ... of the list")
    p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--task", default="B2", choices=["B1", "B2", "B3"])
    p.add_argument("--bins", type=int, nargs="*", help="only these size bins of --codes-file")
    p.add_argument("--timeout", type=int, default=900, help="seconds per task")
    p.add_argument("--max-iterations", type=int, default=Budget.max_iterations, help="planner steps (checked proposals) per task")
    a = p.parse_args(argv)
    comps = {c: c not in ARMS[a.arm] for c in COMPONENTS}
    codes = ([c["code_name"] for c in json.loads(Path(a.codes_file).read_text())["codes"] if not a.bins or c["bin"] in a.bins]
             if a.codes_file else a.codes)
    codes = codes[a.chunk::a.chunks]
    suffix = f"-c{a.chunk}" if a.chunks > 1 else ""
    cfg = RunConfig(run_id=f"{a.task}-llm-{a.arm}{suffix}", task=a.task, codes=codes, components=comps, model_provider="anthropic",
                    model_id=MODEL, pricing=PRICING,
                    budget=Budget(attempt_budget=1, timeout_seconds=a.timeout, max_iterations=a.max_iterations, max_model_calls=a.max_calls,
                                  max_output_tokens_per_call=a.max_tokens, max_cost_usd=a.cap))
    out = REPO / a.out
    results = run(cfg, out, allow_live=True, approval_ref=str((out / "APPROVAL.md").relative_to(REPO)))
    ledger = json.loads((out / cfg.run_id / "cost_ledger.json").read_text())
    print(json.dumps({"arm": a.arm, **score(results), "cost": ledger["totals"]}, indent=2))


if __name__ == "__main__":
    main()
