"""B3 comparison on a subset: IRIS-QEC (live), stock-harness baselines, and the published agents (configuration a).

A result is valid when every generator is preserved and FT > 0 (the inputs all have FT 0).
* IRIS-QEC: its official submission per code, read from `verifier.jsonl` across all run directories given (the gateway grades
  with the benchmark's own `check_stabilizers` and `ft_score`).
* Stock harness: `best_output` of each code's `result.json` (also graded by the benchmark's functions inside the harness).
* Published: the authors' stored per-code files for configuration a, strict rule (stabilizers preserved).
With --recheck, every IRIS-QEC and stock-harness circuit is graded again here with the benchmark's oracles (slow on large codes).

Usage: python harness/compare_b3.py --subset runs/live-b2-001/subset.json --bins 0 1 2 --iris runs/live-b3-001 \
           --baseline "Stock + Sonnet 5.5=runs/baseline-001" --out runs/COMPARE_B3.md [--recheck]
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
from iris_qec.circuits import normalize_text, qubits_used, to_ops  # noqa: E402
sys.path.insert(0, str(REPO / "harness"))
from attempts import iris_attempts  # noqa: E402
from infra import infra_failure  # noqa: E402

PUBLISHED = {"Claude Opus 4.6": "B3/data/claude-opus-4.6/cleaned/260314.2351.json",
             "GPT-5.2": "B3/data/gpt5.2/cleaned/260314.2352.json",
             "Gemini 3 Pro": "B3/data/gemini-3-pro-preview/cleaned/260314.2353.json"}


def slug(code: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in code)


def grade(task: bm.Task, text: str | None) -> dict:
    if not text:
        return {"valid": False, "ft": 0.0, "note": "no circuit"}
    try:
        text = normalize_text(text)
        per = bm.check_stabilizers(text, task.generators)
        flags = sorted(qubits_used(to_ops(text)) - set(range(task.n)))
        ft = bm.ft_score(text, list(range(task.n)), flags, task.distance)
    except Exception as e:
        return {"valid": False, "ft": 0.0, "note": f"error: {e}"[:60]}
    ok = all(per.values()) and ft > 0
    return {"valid": ok, "ft": ft if ok else 0.0, "note": "" if ok else ("generators broken" if not all(per.values()) else "FT 0")}


def iris_results(root: Path) -> dict:
    """First completed attempt per code (harness/attempts.py rule)."""
    out = {}
    for code, atts in iris_attempts(root, "B3").items():
        x = atts[0]
        out[code] = {"valid": x["valid"], "ft": (x["ft_score"] or 0.0) if x["valid"] else 0.0, "text": x["text"],
                     "derivation": x["derivation"], "note": "" if x["valid"] else "rejected", "attempts": len(atts)}
    return out


def _iris_results_unordered(root: Path) -> dict:
    out = {}
    for d in sorted(glob.glob(str(root / "**" / "B3-llm-*"), recursive=True)):
        d = Path(d)
        if not (d / "verifier.jsonl").exists():
            continue
        arts = {json.loads(l)["artifact_id"]: json.loads(l) for l in open(d / "artifacts.jsonl")}
        for l in open(d / "verifier.jsonl"):
            v = json.loads(l)
            if v["kind"] != "official":
                continue
            code = v["task_id"].split("StabilizerBench.B3.", 1)[1]
            art = arts.get(v["attempt_id"], {})
            path = d / art["content"]["path"] if art else None
            out[code] = {"valid": bool(v["valid"]), "ft": v.get("ft_score") or 0.0 if v["valid"] else 0.0,
                         "text": path.read_text() if path and path.exists() else None,
                         "derivation": art.get("lineage", {}).get("derivation"), "note": "" if v["valid"] else "rejected"}
    return out


def stock_result(run: Path, code: str) -> dict | None:
    rd = run / "B3" / slug(code)
    f = rd / "result.json"
    if not f.exists():
        return None
    log = (rd / "console.log").read_text() if (rd / "console.log").exists() else ""
    if infra_failure(log):
        return None
    rr = json.loads(f.read_text())
    e = (rr.get("results") or [rr])[0] if isinstance(rr, dict) else rr[0]
    b = e.get("best_output") or {}
    ok = bool(b.get("all_stabilized")) and (b.get("ft_score") or 0) > 0
    return {"valid": ok, "ft": b.get("ft_score") or 0.0 if ok else 0.0, "text": b.get("circuit"),
            "note": "" if ok else ("generators broken" if not b.get("all_stabilized") else "FT 0")}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--subset", required=True)
    p.add_argument("--bins", type=int, nargs="*")
    p.add_argument("--iris", required=True)
    p.add_argument("--baseline", action="append", default=[], help="label=run_dir (repeatable)")
    p.add_argument("--out", required=True)
    p.add_argument("--recheck", action="store_true")
    p.add_argument("--iris2", help="second, finished IRIS-QEC run tree (e.g. without classical tools)")
    p.add_argument("--iris2-label", default="IRIS-QEC + Sonnet 5.5, no tools")
    a = p.parse_args(argv)
    subset = [c for c in json.loads(Path(a.subset).read_text())["codes"] if not a.bins or c["bin"] in a.bins]
    tasks = {t.code_name: t for t in bm.load_tasks("B3")}
    iris = iris_results(Path(a.iris))
    iris2 = iris_results(Path(a.iris2)) if a.iris2 else None
    pub = {}
    for name, rel in PUBLISHED.items():
        rows = {}
        for item in json.loads((bm.BENCH_ROOT / rel).read_text())["cleaned_results"]:
            for e in item if isinstance(item, list) else []:
                o = e.get("new_best_output") if isinstance(e.get("new_best_output"), dict) else {}
                ft = float(o.get("ft_score") or 0)
                ok = e.get("correct") is True and bool(o.get("circuit")) and o.get("all_stabilized") is True and ft > 0
                rows[e["code_name"]] = {"valid": ok, "ft": ft if ok else 0.0}
        pub[name] = rows
    baselines = [(s.split("=", 1)[0], Path(s.split("=", 1)[1])) for s in a.baseline]

    rows = []
    for c in subset:
        code, t = c["code_name"], tasks[c["code_name"]]
        key = code.replace(" ", "_")
        r = {"bin": c["bin"], "code": code, "gens": len(t.generators), "input": c["input_two_qubit_gates"],
             **({"iris2": iris2.get(code.replace(" ", "_")) or {"valid": False, "ft": 0.0, "note": "no valid circuit"}}
                if iris2 is not None else {}),
             "iris": iris.get(key) or {"valid": False, "ft": 0.0, "note": "not finished"}}
        for label, run in baselines:
            r[label] = stock_result(run, code) or {"valid": False, "ft": 0.0, "note": "no valid run"}
        if a.recheck:
            for k in ["iris"] + (["iris2"] if iris2 is not None else []) + [lb for lb, _ in baselines]:
                if r[k].get("text"):
                    r[k] = {**grade(t, r[k]["text"]), "derivation": r[k].get("derivation")}
        for name, rows_ in pub.items():
            r[name] = rows_.get(code, {"valid": False, "ft": 0.0})
        rows.append(r)

    systems = ["iris"] + (["iris2"] if iris2 is not None else []) + [lb for lb, _ in baselines] + list(PUBLISHED)
    label = lambda k: ("IRIS-QEC + Sonnet 5.5" if k == "iris" else a.iris2_label if k == "iris2"
                       else (k if k not in PUBLISHED else f"Published {k} (a/15 att/300 s)"))
    done = [r for r in rows if r["iris"].get("note") != "not finished"]
    L = [f"# B3 comparison on {len(rows)} subset codes" + (f" ({len(done)} finished by IRIS-QEC so far)" if len(done) < len(rows) else ""), "",
         "Valid = all generators preserved and FT > 0 (inputs all have FT 0). " +
         ("All IRIS-QEC and stock-harness circuits re-graded here with the benchmark's oracles." if a.recheck else
          "Grades as recorded by each run (benchmark's own functions); independent re-grade pending (--recheck)."), "",
         f"Scores over the {len(done)} codes IRIS-QEC has finished (max S_cap {sum(r['gens'] for r in done)}):", "",
         "| System | Valid | S_cap | S_qual (sum gens x FT) | Mean FT on valid |", "|---|---|---|---|---|"]
    for k in systems:
        v = [r for r in done if r[k]["valid"]]
        L.append(f"| {label(k)} | {len(v)}/{len(done)} | {sum(r['gens'] for r in v)} | {round(sum(r['gens'] * r[k]['ft'] for r in v), 1)} | "
                 f"{round(sum(r[k]['ft'] for r in v) / len(v), 3) if v else '-'} |")
    for lb, _ in baselines:
        n = sum(1 for r in done if r[lb].get("note") == "no valid run")
        if n:
            L.append(f"\n**{lb}: {n} of {len(done)} codes have no valid run (infrastructure failure or not run); "
                     "they are not model results.**")
    L += ["", "Per code, FT score of the final circuit (– = invalid or none):", "",
          "| Bin | Code | Input 2Q | " + " | ".join(label(k).replace(" (a/15 att/300 s)", "") for k in systems) + " |",
          "|---" * (3 + len(systems)) + "|"]
    f = lambda g: f"{g['ft']:.3f}" if g["valid"] else ("…" if g.get("note") == "not finished" else "–")
    for r in rows:
        L.append(f"| {r['bin']} | {r['code']} | {r['input']} | " + " | ".join(f(r[k]) for k in systems) + " |")
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
