"""Stratified B2 subset: codes with an input circuit, split into 5 equal bins by input two-qubit gate count,
`per_bin` drawn from each with a fixed seed. Usage: python harness/select_subset.py --out runs/live-b2-001/subset.json"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from iris_qec import benchmark as bm  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--bins", type=int, default=5)
    p.add_argument("--per-bin", type=int, default=8)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    tasks = [t for t in bm.load_tasks("B2") if t.baseline_circuit]
    sized = sorted(tasks, key=lambda t: (bm.compute_metrics(t.baseline_circuit).as_dict()["two_qubit_gates"], t.code_name))
    rng = random.Random(a.seed)
    chosen = []
    for i in range(a.bins):
        bin_ = sized[i * len(sized) // a.bins:(i + 1) * len(sized) // a.bins]
        for t in rng.sample(bin_, a.per_bin):
            chosen.append({"code_name": t.code_name, "bin": i, "family": t.family, "n": t.n,
                           "input_two_qubit_gates": bm.compute_metrics(t.baseline_circuit).as_dict()["two_qubit_gates"]})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"seed": a.seed, "bins": a.bins, "per_bin": a.per_bin, "codes": chosen}, indent=2))
    for c in chosen:
        print(c["bin"], c["input_two_qubit_gates"], c["code_name"])


if __name__ == "__main__":
    main()
