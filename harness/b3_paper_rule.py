"""IRIS-QEC's B3 row scored exactly as the StabilizerBench authors computed their printed Table IV.

The authors' table code (third_party/quantum-ai/analysis/plot_combined_difficulty_curves.py, b3_scores, used by
generate_combined_tables.py, which reproduces Table IV) and their cleaning step (B3/run.py, clean_ft_results) give:
  output       the agent's final circuit; on a timeout, its latest verified candidate; none if it produced no circuit
  best         `output`, replaced by the highest-FT candidate that preserves every stabilizer (clean_ft_results rule)
  correct      best is the agent's own output
  Avg. of all FT > 0      mean FT of `best` over every code that has one (scores of 0 included)
  # circuits w/ FT > 0    number of codes whose `best` has an FT score (0 included)
  S_cap                   sum of k_i over codes whose `best` has FT > 0 (stabilizers not checked)
  S_qual                  sum of k_i * FT over codes whose `best` has FT > 0, preserves every stabilizer and is correct
For IRIS-QEC the candidates are its checked proposals (the input circuit itself is excluded) and the output is its official
submission, or its latest candidate when it made none. Runs: the full B3 run at 300 s with one official submission
(runs/full-notools-edit-001/B3-subset300 for the 24 subset codes, B3 plus B3/resume_c2 for the rest).
Usage: python harness/b3_paper_rule.py [--check-published]   (prints both IRIS-QEC runs: 1 sub / 300 s with 12 steps, and 15 steps / 300 s)
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from iris_qec import benchmark as bm  # noqa: E402

def _listed(f: Path) -> set[str]:
    return {c["code_name"].replace(" ", "_") for c in json.loads(f.read_text())["codes"]}


RUN = REPO / "runs/full-notools-edit-001"
RUN15 = REPO / "runs/full-15x300-001"
# (label, chunk dirs in order, override dir marker, codes the override dirs own)
RUNS = {
    "12": ("1 sub / 300s",
           sorted(glob.glob(str(RUN / "B3-subset300" / "B3-llm-*"))) + sorted(glob.glob(str(RUN / "B3" / "B3-llm-*")))
           + sorted(glob.glob(str(RUN / "B3" / "resume_c2" / "B3-llm-*"))), "resume_c2", _listed(RUN / "b3_c2_resume.json")),
    "15": ("15 steps / 300s",
           sorted(glob.glob(str(RUN15 / "B3" / "B3-llm-*"))) + sorted(glob.glob(str(RUN15 / "B3" / "cap_rerun" / "B3-llm-*"))),
           "cap_rerun", _listed(RUN15 / "b3_cap_rerun.json")),
}


def iris_codes(run: str = "12") -> dict[str, dict]:
    """code (underscored) -> {"output": cand|None, "cands": [cand, ...]}; cand = {"ft", "stab", "id"}."""
    _, chunks, marker, owned = RUNS[run]
    out: dict[str, dict] = {}
    for d in map(Path, chunks):
        resume = marker in str(d)
        arts = {json.loads(l)["artifact_id"]: json.loads(l) for l in open(d / "artifacts.jsonl")}
        per: dict[str, dict] = {}
        for l in open(d / "verifier.jsonl"):
            v = json.loads(l)
            code = v["task_id"].split("StabilizerBench.B3.", 1)[1]
            deriv = arts.get(v["attempt_id"], {}).get("lineage", {}).get("derivation")
            if deriv == "root_input" or not v.get("parse_ok") or v.get("ft_score") is None:
                continue
            c = {"ft": float(v["ft_score"]), "stab": v["preserved"] == v["total"], "id": v["attempt_id"]}
            e = per.setdefault(code, {"output": None, "cands": []})
            if v["kind"] == "official":
                e["output"] = c
            else:
                e["cands"].append(c)
        for code, e in per.items():
            if code in owned and not resume:
                continue                      # cut short (crash or spending cap); the rerun counts
            out[code] = e
    return out


def best_of(output: dict | None, cands: list[dict]) -> tuple[dict | None, bool]:
    og = output or (cands[-1] if cands else None)          # authors' timeout fallback: latest verified candidate
    if og is None:
        return None, False
    best = og
    for c in cands:                                          # clean_ft_results replacement rule
        if (c["stab"] and c["ft"] > best["ft"]) or (c["stab"] and not best["stab"]):
            best = c
    return best, best["id"] == og["id"]


def score(rows: list[tuple[int, float | None, bool, bool]]) -> dict:
    """rows: (k, ft of best or None, best preserves every stabilizer, correct)."""
    scored = [r for r in rows if r[1] is not None]
    return {"avg_all_ft": sum(r[1] for r in scored) / len(scored) if scored else 0.0, "n_scored": len(scored),
            "S_cap": sum(r[0] for r in scored if r[1] > 0),
            "S_qual": sum(r[0] * r[1] for r in scored if r[1] > 0 and r[2] and r[3])}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--check-published", action="store_true", help="also recompute the authors' rows from their files")
    a = p.parse_args(argv)
    k = {e["name"]: len(e.get("generators", [])) for e in json.loads((bm.BENCH_ROOT / "data/benchmarks.json").read_text())}
    codes = {t.code_name.replace(" ", "_"): t.code_name for t in bm.load_tasks("B3") if t.baseline_circuit}
    for run, (label, *_rest) in RUNS.items():
        iris = iris_codes(run)
        rows = []
        for u, name in codes.items():
            e = iris.get(u)
            best, correct = best_of(e["output"], e["cands"]) if e else (None, False)
            rows.append((k[name], best["ft"] if best else None, bool(best and best["stab"]), correct))
        s = score(rows)
        valid = [r for r in rows if r[1] and r[2]]
        print(f"IRIS-QEC (Sonnet 5.5) | {label} | {s['avg_all_ft']:.3f} | {s['n_scored']} | {s['S_cap']:,} | {s['S_qual']:,.0f}"
              f"  [FT>0: {sum(1 for r in rows if r[1])}, of which valid {len(valid)} (S_cap {sum(r[0] for r in valid):,})]")
    if a.check_published:
        for name, rel in [("Claude a", "claude-opus-4.6/cleaned/260314.2351"), ("Gemini a", "gemini-3-pro-preview/cleaned/260314.2353"),
                          ("GPT a", "gpt5.2/cleaned/260314.2352")]:
            ents = [e for it in json.loads((bm.BENCH_ROOT / f"B3/data/{rel}.json").read_text())["cleaned_results"]
                    if isinstance(it, list) for e in it if e.get("code_name") in k]
            r = []
            for e in ents:
                o = e.get("new_best_output") if isinstance(e.get("new_best_output"), dict) else {}
                r.append((k[e["code_name"]], o.get("ft_score"), o.get("all_stabilized") is True, e.get("correct") is True))
            s = score(r)
            print(f"{name} (recomputed) | {s['avg_all_ft']:.3f} | {s['n_scored']} | {s['S_cap']:,} | {s['S_qual']:,.0f}")


if __name__ == "__main__":
    main()
