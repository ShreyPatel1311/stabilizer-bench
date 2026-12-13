"""B1, B2 and B3 tables in the paper's format for the "15 att / 300s" run (runs/full-15x300-001), every circuit re-graded.

Setting: up to 15 planner steps (model proposals checked by the benchmark's checker, verdict fed back) within 300 s per code,
then one official submission. Each task has up to three layers, later ones replacing earlier ones for the codes they list:
  main       <task>/<task>-llm-*            all codes
  resume     <task>/resume  (B1, B2)        codes never finished or cut by a laptop suspend   (<task>_resume.json)
  cap_rerun  <task>/cap_rerun               codes cut off by a per-process spending cap      (<task>_cap_rerun.json)
Within a layer the first completed attempt counts (harness/attempts.py rule). A code with no official submission in the
layer that owns it counts as no valid circuit. B1/B2 are re-graded inside paper_tables (check_stabilizers / compare_b2.check);
B3 with compare_b3.grade, cached in b3_recheck.json. Stock-harness baselines ran on the subset only and are left out.
Usage: python harness/paper_tables_15x300.py --out runs/PAPER_TABLES_15x300.md [--procs 6]
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_tables as pt  # noqa: E402
from attempts import iris_attempts  # noqa: E402
from compare_b3 import grade  # noqa: E402

RUN = pt.REPO / "runs/full-15x300-001"
CACHE = RUN / "b3_recheck.json"
TASKS3 = {}
CFG = "15 steps / 300s †"


def listed(name: str) -> set[str]:
    f = RUN / name
    return {c["code_name"].replace(" ", "_") for c in json.loads(f.read_text())["codes"]} if f.exists() else set()


def merged(task: str) -> dict[str, list[dict]]:
    """code (underscored) -> [the attempt that counts], or no entry when the owning layer made no official submission."""
    main: dict[str, list[dict]] = {}
    for d in sorted(glob.glob(str(RUN / task / f"{task}-llm-*"))):
        for k, v in iris_attempts(d, task).items():
            main.setdefault(k, v)
    out = dict(main)
    for layer, lst in (("resume", f"{task.lower()}_resume.json"), ("cap_rerun", f"{task.lower()}_cap_rerun.json")):
        owned = listed(lst)
        if not owned:
            continue
        got = iris_attempts(RUN / task / layer, task)
        for k in owned:
            out.pop(k, None)
            if k in got:
                out[k] = got[k]
    return out


def _grade(item):
    code, text = item
    return code, grade(TASKS3[code], text)


def b3_rows(codes, g, procs) -> tuple[str, int, int]:
    first = merged("B3")
    logged = {c: (first.get(c.replace(" ", "_")) or [None])[0] for c in codes}
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    key = lambda c: f"{c}|{hashlib.sha256(logged[c]['text'].encode()).hexdigest()[:16]}"   # re-grade if the circuit changes
    todo = [(c, logged[c]["text"]) for c in codes if logged[c] and logged[c]["text"] and key(c) not in cache]
    with Pool(procs) as pool:
        for c, r in pool.imap_unordered(_grade, sorted(todo, key=lambda it: -len(it[1]))):
            cache[key(c)] = r
            CACHE.write_text(json.dumps(cache, indent=1))
            print(f"re-graded B3 {c}", flush=True)
    per = {c: cache[key(c)] if logged[c] and logged[c]["text"] else {"valid": False, "ft": 0.0} for c in codes}
    ok = [c for c in codes if per[c]["valid"]]
    avg = sum(per[c]["ft"] for c in ok) / len(ok) if ok else 0.0
    differ = sum(1 for c in codes if logged[c] and logged[c]["text"] and bool(logged[c]["valid"]) != per[c]["valid"])
    row = (f"| IRIS-QEC (Sonnet 5.5) | {CFG} | {avg:.3f} | {len(ok)} | {sum(g[c] for c in ok):,} | "
           f"{sum(g[c] * per[c]['ft'] for c in ok):,.0f} |")
    return row, sum(1 for x in logged.values() if x), differ


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="runs/PAPER_TABLES_15x300.md")
    p.add_argument("--procs", type=int, default=6)
    a = p.parse_args(argv)
    m = {t: merged(t) for t in ("B1", "B2")}
    pt.iris_attempts = lambda root, task: m[task]       # b1_table / b2_table read IRIS-QEC attempts through this name
    pt.FINAL_B1, pt.FINAL_B2 = RUN / "B1", RUN / "B2"
    t1 = {t.code_name: t for t in pt.bm.load_tasks("B1")}
    t2 = {t.code_name: t for t in pt.bm.load_tasks("B2") if t.baseline_circuit}
    TASKS3.update({t.code_name: t for t in pt.bm.load_tasks("B3") if t.baseline_circuit})
    b1 = [l.replace("1 sub / 900s †", CFG) for l in pt.b1_table(list(t1), t1)]
    b2 = [l.replace("1 sub / 900s †", CFG) for l in pt.b2_table(list(t2), t2) if not l.startswith("| Stock harness")]
    b1[0] = f"**TABLE II: B1 Circuit Synthesis Results** on all {len(t1)} codes. Max S_cap: {sum(len(t.generators) for t in t1.values()):,}."
    b2[0] = (f"**TABLE III: B2 Circuit Optimization Results** on all {len(t2)} codes with an input circuit. "
             "Mean G2Q↓ is measured only among successful circuits.")
    codes3 = list(TASKS3)
    g3 = {c: len(TASKS3[c].generators) for c in codes3}
    pt.FINAL_B3 = RUN / "no-such-dir"                    # IRIS row is built here from the re-grades
    b3 = [l for l in pt.b3_table(codes3, TASKS3) if not l.startswith("| Stock harness")]
    iris3, sub3, differ3 = b3_rows(codes3, g3, a.procs)
    b3 = [iris3 if l.startswith("| IRIS-QEC") else l for l in b3]
    b3[0] = (f"**TABLE IV: B3 Fault Tolerant circuit generation results** on all {len(codes3)} codes with an input circuit. "
             f"Max S_cap: {sum(g3.values()):,}. Strict rule: a circuit counts only if it preserves every generator.")
    L = ["# Results in the paper's table format, IRIS-QEC at \"15 att / 300s\" (full StabilizerBench)", "",
         "IRIS-QEC = final configuration (no classical tools + model gate edits). Every IRIS-QEC circuit is re-graded with the "
         "benchmark's oracle.", ""] + b1 + [""] + b2 + [""] + b3 + [""]
    L += [f"† Up to 15 model proposals per code, each checked locally with the benchmark's checker and its verdict fed back, "
          f"within 300 s; then one official submission of the best valid circuit. B3: {sub3} of {len(codes3)} codes reached an "
          f"official submission; re-grade disagreed with the run's own verdict on {differ3}. Codes cut short by a laptop "
          "suspend or a spending cap were rerun with the same settings and the rerun is used. Published rows: the authors' "
          "March 2026 runs (GitHub Copilot harness, older prompts); context, not a like-for-like comparison. Stim synthesis is "
          "a classical reference. Stock-harness baselines exist only for the subset and are not shown."]
    Path(pt.REPO / a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
