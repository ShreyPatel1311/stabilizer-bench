"""Planning ablation: rewrites only (gate edits off) against the final IRIS-QEC configuration, 15 steps / 300 s.

Rewrites only:  runs/b2-rewrites-only-15x300-001/B2, runs/b13-rewrites-only-15x300-001/{B1,B3}  (arm gen_no_tools)
Final:          runs/full-15x300-001                                                           (arm gen_no_tools_edit)
Every circuit is re-graded with the benchmark's oracle, exactly as in harness/paper_tables_15x300.py (B3 strict rule).
No model is called. Usage: python harness/planning_ablation.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_tables_15x300 as px  # noqa: E402
from attempts import iris_attempts  # noqa: E402
from compare_b3 import grade  # noqa: E402

pt = px.pt
B2_RUN = pt.REPO / "runs/b2-rewrites-only-15x300-001"
B13_RUN = pt.REPO / "runs/b13-rewrites-only-15x300-001"


def _first(root: Path, task: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for d in sorted(root.glob(f"{task}-llm-*")):
        for k, v in iris_attempts(d, task).items():
            out.setdefault(k, v)
    return out


def _iris_row(lines: list[str]) -> list[str]:
    row = next(l for l in lines if l.startswith("| IRIS-QEC"))
    return [c.strip() for c in row.strip("|").split("|")]


def b1b2(task: str, attempts: dict, root: Path) -> tuple[int, float]:
    """(successes, score) from the paper table code: B1 -> S_cap, B2 -> S_qual."""
    pt.iris_attempts = lambda r, t: attempts
    pt.FINAL_B1 = pt.FINAL_B2 = root
    if task == "B1":
        t = {x.code_name: x for x in pt.bm.load_tasks("B1")}
        cells = _iris_row(pt.b1_table(list(t), t))
        rate, score = cells[2], cells[3]
        n = round(float(rate.strip("*%")) * len(t) / 100)
    else:
        t = {x.code_name: x for x in pt.bm.load_tasks("B2") if x.baseline_circuit}
        cells = _iris_row(pt.b2_table(list(t), t))
        rate, score = cells[2], cells[4]
        n = round(float(rate.strip("*%")) * len(t) / 100)
    return n, float(re.sub(r"[^\d.]", "", score))


def b3(attempts: dict, cache_file: Path) -> tuple[int, int, float]:
    """(valid circuits, S_cap, S_qual) under the strict rule, using the run's re-grade cache (graded here if missing)."""
    tasks = {x.code_name: x for x in pt.bm.load_tasks("B3") if x.baseline_circuit}
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    ok, cap, qual = 0, 0, 0.0
    for c, task in tasks.items():
        a = (attempts.get(c.replace(" ", "_")) or [None])[0]
        if not a or not a["text"]:
            continue
        k = f"{c}|{hashlib.sha256(a['text'].encode()).hexdigest()[:16]}"
        if k not in cache:
            cache[k] = grade(task, a["text"])
        r = cache[k]
        if r["valid"]:
            g = len(task.generators)
            ok, cap, qual = ok + 1, cap + g, qual + g * r["ft"]
    return ok, cap, qual


def main() -> None:
    final = {t: px.merged(t) for t in ("B1", "B2", "B3")}
    rows = {
        "B1": (b1b2("B1", _first(B13_RUN / "B1", "B1"), B13_RUN / "B1"), b1b2("B1", final["B1"], px.RUN / "B1")),
        "B2": (b1b2("B2", _first(B2_RUN / "B2", "B2"), B2_RUN / "B2"), b1b2("B2", final["B2"], px.RUN / "B2")),
        "B3": (b3(_first(B13_RUN / "B3", "B3"), B13_RUN / "b3_regrade_cache.json"), b3(final["B3"], px.CACHE)),
    }
    print("| Task | Metric | Rewrites only | Final IRIS-QEC |\n|---|---|---|---|")
    (a1, f1), (a2, f2), (a3, f3) = rows["B1"], rows["B2"], rows["B3"]
    print(f"| B1 (192) | solved / S_cap | {a1[0]} / {a1[1]:,.0f} | {f1[0]} / {f1[1]:,.0f} |")
    print(f"| B2 (190) | successes / S_qual | {a2[0]} / {a2[1]:,.0f} | {f2[0]} / {f2[1]:,.0f} |")
    print(f"| B3 (190) | valid / S_cap / S_qual | {a3[0]} / {a3[1]:,} / {a3[2]:,.0f} | {f3[0]} / {f3[1]:,} / {f3[2]:,.0f} |")
    print(json.dumps({k: {"rewrites_only": v[0], "final": v[1]} for k, v in rows.items()}))


if __name__ == "__main__":
    main()
