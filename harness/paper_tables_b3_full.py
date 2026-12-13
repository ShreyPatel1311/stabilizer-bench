"""B3 table in the paper's format on all 190 benchmark codes with an input circuit, every IRIS-QEC circuit re-graded.

IRIS-QEC results = the full B3 run at 300 s per code: the 24 subset codes rerun in runs/full-notools-edit-001/B3-subset300
plus the other 166 codes in runs/full-notools-edit-001/B3 (including resume_c2 after the API 500 crash). The 1,800 s runs
(live-b3-notools-edit-001, B3-aborted-1800s) are not used. First completed attempt per code (harness/attempts.py rule);
a code with no official submission counts as no valid circuit. Every submitted circuit is graded again here with the
benchmark's check_stabilizers and ft_score (compare_b3.grade); the re-grades are cached in b3_recheck.json because FT
checks take minutes on large codes. Stock-harness baselines ran on the 24 subset codes only and are left out.
Usage: python harness/paper_tables_b3_full.py --out runs/PAPER_TABLES_B3_FULL.md [--procs 6]
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_tables as pt  # noqa: E402
from attempts import iris_attempts  # noqa: E402
from compare_b3 import grade  # noqa: E402

RUN = pt.REPO / "runs/full-notools-edit-001"
ROOTS = [RUN / "B3-subset300", RUN / "B3"]
CACHE = RUN / "b3_recheck.json"
TASKS = {}


def _grade(item):
    code, text = item
    return code, grade(TASKS[code], text)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="runs/PAPER_TABLES_B3_FULL.md")
    p.add_argument("--procs", type=int, default=6)
    a = p.parse_args(argv)
    TASKS.update({t.code_name: t for t in pt.bm.load_tasks("B3") if t.baseline_circuit})
    codes = list(TASKS)
    first = {}
    for root in ROOTS:
        for k, v in iris_attempts(root, "B3").items():
            first.setdefault(k, v[0])
    logged = {c: first.get(c.replace(" ", "_")) for c in codes}
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [(c, x["text"]) for c, x in logged.items() if x and x["text"] and c not in cache]
    with Pool(a.procs) as pool:
        for c, g in pool.imap_unordered(_grade, sorted(todo, key=lambda it: -len(it[1]))):   # largest first
            cache[c] = g
            CACHE.write_text(json.dumps(cache, indent=1))
            print(f"re-graded {len(cache)}/{sum(1 for x in logged.values() if x and x['text'])}: {c}", flush=True)
    per = {c: ({"valid": cache[c]["valid"], "ft": cache[c]["ft"]} if c in cache else {"valid": False, "ft": 0.0}) for c in codes}
    differ = [c for c in codes if logged[c] and c in cache and bool(logged[c]["valid"]) != cache[c]["valid"]]

    pt.FINAL_B3 = RUN / "no-such-dir"            # IRIS row is built here from the re-grades, not from pt's run reader
    t = pt.b3_table(codes, TASKS)
    g = {c: len(TASKS[c].generators) for c in codes}
    ok = [c for c in codes if per[c]["valid"]]
    avg = sum(per[c]["ft"] for c in ok) / len(ok) if ok else 0.0
    iris = (f"| IRIS-QEC (Sonnet 5.5) | 1 sub / 300s † | {avg:.3f} | {len(ok)} | {sum(g[c] for c in ok):,} | "
            f"{sum(g[c] * per[c]['ft'] for c in ok):,.0f} |")
    t = [iris if l.startswith("| IRIS-QEC") else l for l in t if not l.startswith("| Stock harness")]
    t[0] = (f"**TABLE IV (full): B3 Fault Tolerant circuit generation results** on all {len(codes)} codes with an input circuit. "
            f"Max S_cap: {sum(g.values()):,}. Strict rule: a circuit counts only if it preserves every generator.")
    L = ["# B3 results in the paper's table format (full StabilizerBench)", "",
         "IRIS-QEC = final configuration (no classical tools + model gate edits), 300 s per code on every code. Every "
         "IRIS-QEC circuit is re-graded with the benchmark's oracle.", ""] + t + [""]
    L += [f"† One official submission per code after model proposals checked locally within 300 s. {sum(1 for x in logged.values() if x)} "
          f"of {len(codes)} codes reached an official submission; the rest count as no valid circuit. Re-grade disagreed with "
          f"the run's own verdict on {len(differ)} code(s){': ' + '; '.join(differ) if differ else ''}. Published rows: the "
          "authors' March 2026 runs (GitHub Copilot harness, older prompts); context, not a like-for-like comparison. "
          "Stock-harness baselines exist only for the 24 subset codes and are not shown."]
    Path(pt.REPO / a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
