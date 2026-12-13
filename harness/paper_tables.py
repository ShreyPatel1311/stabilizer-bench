"""Render B2 and B3 results in the layout of the StabilizerBench paper's Table III (B2) and Table IV (B3), restricted to
our code subset, with every published configuration recomputed from the authors' stored per-code files.

B2 columns (Table III): Success = share of subset codes with a valid, strictly better circuit; S_cap and S_qual as in the
paper (Eq. 1-2) over the subset; Mean G2Q-down = mean two-qubit-gate reduction among successful circuits.
B3 columns (Table IV): Avg. of all FT > 0 = mean FT over circuits with FT > 0; # circuits w/ FT > 0; S_cap and S_qual.
B3 uses the strict rule throughout (all generators preserved); the paper's Table IV S_cap does not require that.

Usage: python harness/paper_tables.py --out runs/PAPER_TABLES.md
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "harness"))

from iris_qec import benchmark as bm  # noqa: E402
from attempts import iris_attempts  # noqa: E402
from compare_b2 import check  # noqa: E402
from infra import infra_failure  # noqa: E402

SUBSET = REPO / "runs/live-b2-001/subset.json"
FINAL_B1 = REPO / "runs/live-b1-notools-edit-001"
FINAL_B2, FINAL_B3 = REPO / "runs/live-b2-notools-edit-001", REPO / "runs/live-b3-notools-edit-001"
PUB_B1 = [(m, cfg, f"B1/data/{d}/{ts}.json") for m, d, rows in [
    ("Claude", "claude-opus-4.6", [("1 att / 900s", "260219.1416"), ("15 att / 300s", "260217.0028"), ("15 att / 900s", "260220.1007")]),
    ("GPT", "gpt5.2", [("1 att / 900s", "260219.1416"), ("15 att / 300s", "260217.0037"), ("15 att / 900s", "260220.1002")]),
    ("Gemini", "gemini-3-pro-preview", [("1 att / 900s", "260219.1416"), ("15 att / 300s", "260217.0029"), ("15 att / 900s", "260220.1438")]),
    ("GPT-4.1", "gpt-4.1", [("15 att / 300s", "260408.2312")])] for cfg, ts in rows]
PUB_B2 = [("Claude", "1 att / 900s", "B2/data/claude-opus-4.6/260304.1021.json"),
          ("Claude", "15 att / 300s", "B2/data/claude-opus-4.6/260305.1116.json"),
          ("Claude", "15 att / 900s", "B2/data/claude-opus-4.6/260306.1001.json"),
          ("GPT", "1 att / 900s", "B2/data/gpt5.2/260304.1023.json"),
          ("GPT", "15 att / 300s", "B2/data/gpt5.2/260305.1116.json"),
          ("GPT", "15 att / 900s", "B2/data/gpt5.2/260306.1001.json"),
          ("Gemini", "1 att / 900s", "B2/data/gemini-3-pro-preview/260304.1022.json")]
PUB_B3 = [(m, cfg, f"B3/data/{d}/cleaned/{ts}.json")
          for m, d, stamps in [("Claude", "claude-opus-4.6", ["260314.2351", "260319.0920", "260320.0954", "260321.1013"]),
                               ("Gemini", "gemini-3-pro-preview", ["260314.2353", "260319.1021", "260320.0954", "260321.1013"]),
                               ("GPT", "gpt5.2", ["260314.2352", "260319.1021", "260320.0954", "260321.1013"])]
          for cfg, ts in zip(["a / 15 att / 300s", "b / 15 att / 300s", "b / 15 att / 900s", "b / 1 att / 900s"], stamps)]


def slug(code: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in code)


def stock_text(run: Path, task: str, code: str):
    d = run / task / slug(code)
    if not (d / "result.json").exists():
        return None, True
    if infra_failure((d / "console.log").read_text() if (d / "console.log").exists() else ""):
        return None, True
    rr = json.loads((d / "result.json").read_text())
    e = (rr.get("results") or [rr])[0]
    if task == "B2":
        return e.get("optimized_circuit"), False
    b = e.get("best_output") or {}
    return b, False


def b1_table(codes, tasks) -> list[str]:
    g = {c: len(tasks[c].generators) for c in codes}

    def row(name, cfg, per):                      # per: code -> True/False (solved) or None (not run)
        ran = [c for c in codes if per.get(c) is not None]
        ok = [c for c in ran if per[c]]
        cov = "" if len(ran) == len(codes) else f" ({len(ran)}/{len(codes)} codes ran)"
        return f"| {name} | {cfg}{cov} | {len(ok) / len(codes):.1%} | {sum(g[c] for c in ok):,} |"

    chunks = glob.glob(str(FINAL_B1 / "**" / "run_manifest.json"), recursive=True)
    finished = {}
    for f in glob.glob(str(FINAL_B1 / "**" / "trace.jsonl"), recursive=True):
        for l in open(f):
            e = json.loads(l)
            if e["event_type"] == "task_end":
                finished[e["task_id"].split("StabilizerBench.B1.", 1)[1].replace("_", " ")] = True
    first = {k.replace("_", " "): v[0]["text"] for k, v in iris_attempts(FINAL_B1, "B1").items()}
    per = {}
    for c in codes:                                # re-check every IRIS-QEC circuit with the benchmark's oracle
        if c not in finished:
            per[c] = None
        elif first.get(c):
            per[c] = all(bm.check_stabilizers(first[c], tasks[c].generators).values())
        else:
            per[c] = False
    running = not (chunks and len(finished) == len(codes))
    rows = [row("IRIS-QEC (Sonnet 5.5)", "1 sub / 900s †" + (" — *still running*" if running else ""), per)]
    full = json.loads((REPO / "runs/full-001/summary.json").read_text())["tasks"]["B1"]["per_code"]
    rows.append(row("Stim synthesis (no model)", "deterministic", {c: full[c]["full"]["solved"] for c in codes}))
    rows.append("| *Published (authors' files)* | | | |")
    for name, cfg, rel in PUB_B1:
        rr = {r["code_name"]: r for r in json.loads((bm.BENCH_ROOT / rel).read_text())["results"]}
        rows.append(row(name, cfg, {c: (bool(rr[c].get("total")) and rr[c].get("preserved") == rr[c].get("total")) if c in rr else None
                                    for c in codes}))
    return ["**TABLE II (subset): B1 Circuit Synthesis Results** on the same 40 stratified codes. "
            f"Max S_cap on this subset: {sum(g.values()):,}. No stock-harness B1 baseline was run.", "",
            "| Model | Config | Perfect Solve Rate | S_cap |", "|---|---|---|---|"] + rows


def b2_table(codes, tasks) -> list[str]:
    g = {c: len(tasks[c].generators) for c in codes}
    inp = {c: bm.compute_metrics(tasks[c].baseline_circuit).as_dict()["two_qubit_gates"] for c in codes}

    def row(name, cfg, per):                      # per: code -> {"valid", "q", "two_qubit_gates"} or None (no valid run)
        ran = [c for c in codes if per.get(c) is not None]
        ok = [c for c in ran if per[c]["valid"]]
        red = [(inp[c] - per[c]["two_qubit_gates"]) / inp[c] for c in ok if inp[c]]
        cov = "" if len(ran) == len(codes) else f" ({len(ran)}/{len(codes)} codes ran)"
        return (f"| {name} | {cfg}{cov} | {len(ok) / len(codes):.1%} | {sum(g[c] for c in ok):,} | "
                f"{sum(g[c] * per[c]['q'] for c in ok):,.0f} | {(sum(red) / len(red)) if red else 0:.1%} |")

    first = {k.replace("_", " "): v[0]["text"] for k, v in iris_attempts(FINAL_B2, "B2").items()}
    rows = [row("IRIS-QEC (Sonnet 5.5)", "1 sub / 900s †", {c: check(tasks[c], first.get(c)) for c in codes})]
    for name, run in [("Stock harness (Sonnet 5.5)", "runs/baseline-001")]:
        per = {}
        for c in codes:
            txt, infra = stock_text(REPO / run, "B2", c)
            per[c] = None if infra else check(tasks[c], txt)
        rows.append(row(name, "1 att / 900s", per))
    full = json.loads((REPO / "runs/full-001/summary.json").read_text())["tasks"]["B2"]["per_code"]
    rows.append(row("Stim synthesis (no model)", "deterministic", {c: {"valid": full[c]["full"]["solved"], "q": full[c]["full"]["quality"] or 0,
                                                                      "two_qubit_gates": full[c]["full"]["two_qubit_gates"]} for c in codes}))
    rows.append("| *Published (authors' files)* | | | | | |")
    for name, cfg, rel in PUB_B2:
        per = {}
        for r in json.loads((bm.BENCH_ROOT / rel).read_text())["results"]:
            if r["code_name"] not in g:
                continue
            ok = bool(r.get("valid") and r.get("better"))
            b, o = r.get("baseline_metrics") or {}, r.get("optimized_metrics") or {}
            d = lambda x, y: max(0.0, min(1.0, (x - y) / x)) if x else 0.0
            per[r["code_name"]] = {"valid": ok, "two_qubit_gates": o.get("two_qubit_gates"),
                                   "q": 0.75 * d(b["two_qubit_gates"], o["two_qubit_gates"]) + 0.25 * d(b["depth"], o["depth"]) if ok else 0.0}
        rows.append(row(name, cfg, per))
    return ["**TABLE III (subset): B2 Circuit Optimization Results** on the same 40 stratified codes. "
            f"Max S_cap on this subset: {sum(g.values()):,}. Mean G2Q↓ is measured only among successful circuits.", "",
            "| Model | Config | Success | S_cap | S_qual | Mean G2Q↓ |", "|---|---|---|---|---|---|"] + rows


def b3_table(codes, tasks) -> list[str]:
    g = {c: len(tasks[c].generators) for c in codes}

    def row(name, cfg, per):                      # per: code -> {"valid", "ft"} or None
        ran = [c for c in codes if per.get(c) is not None]
        ok = [c for c in ran if per[c]["valid"]]
        cov = "" if len(ran) == len(codes) else f" ({len(ran)}/{len(codes)} codes ran)"
        avg = sum(per[c]["ft"] for c in ok) / len(ok) if ok else 0.0
        return f"| {name} | {cfg}{cov} | {avg:.3f} | {len(ok)} | {sum(g[c] for c in ok):,} | {sum(g[c] * per[c]['ft'] for c in ok):,.0f} |"

    done = sorted(glob.glob(str(FINAL_B3 / "B3-llm-*/results.json")))
    chunks = sorted(glob.glob(str(FINAL_B3 / "B3-llm-*/run_manifest.json")))
    if chunks and len(done) == len(chunks):
        first = {k: v[0] for k, v in iris_attempts(FINAL_B3, "B3").items()}
        per = {c: ({"valid": first[c.replace(" ", "_")]["valid"], "ft": first[c.replace(" ", "_")]["ft_score"] or 0.0}
                   if c.replace(" ", "_") in first else {"valid": False, "ft": 0.0}) for c in codes}
        rows = [row("IRIS-QEC (Sonnet 5.5)", "1 sub / 1800s †", per)]
    else:
        rows = [f"| IRIS-QEC (Sonnet 5.5) | 1 sub / 1800s † | *running ({len(done)} of {len(chunks)} chunks finished)* | | | |"]
    for name, run in [("Stock harness (Sonnet 5.5)", "runs/baseline-001")]:
        per = {}
        for c in codes:
            b, infra = stock_text(REPO / run, "B3", c)
            per[c] = None if infra else {"valid": bool(b and b.get("all_stabilized") and (b.get("ft_score") or 0) > 0),
                                         "ft": (b or {}).get("ft_score") or 0.0}
        rows.append(row(name, "1 att / 300s", per))
    rows.append("| *Published (authors' files)* | | | | | |")
    for name, cfg, rel in PUB_B3:
        per = {}
        for item in json.loads((bm.BENCH_ROOT / rel).read_text())["cleaned_results"]:
            for e in item if isinstance(item, list) else []:
                if e.get("code_name") not in g:
                    continue
                o = e.get("new_best_output") if isinstance(e.get("new_best_output"), dict) else {}
                ft = float(o.get("ft_score") or 0)
                ok = e.get("correct") is True and bool(o.get("circuit")) and o.get("all_stabilized") is True and ft > 0
                per[e["code_name"]] = {"valid": ok, "ft": ft}
        rows.append(row(name, cfg, per))
    return ["**TABLE IV (subset): B3 Fault Tolerant circuit generation results** on the same 24 codes (subset bins 0-2). "
            f"Max S_cap on this subset: {sum(g.values()):,}. Strict rule: a circuit counts only if it preserves every generator.", "",
            "| Model | Config | Avg. of all FT > 0 | # circuits w/ FT > 0 | S_cap | S_qual |", "|---|---|---|---|---|---|"] + rows


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="runs/PAPER_TABLES.md")
    a = p.parse_args(argv)
    sub = json.loads(SUBSET.read_text())["codes"]
    t1 = {t.code_name: t for t in bm.load_tasks("B1")}
    t2 = {t.code_name: t for t in bm.load_tasks("B2")}
    t3 = {t.code_name: t for t in bm.load_tasks("B3")}
    L = ["# Results in the paper's table format (subset of StabilizerBench)", "",
         "All systems on the same codes. IRIS-QEC = final runs only (no classical tools + model gate edits, see FINAL_RUNS.md).", ""]
    L += b1_table([c["code_name"] for c in sub], t1) + [""]
    L += b2_table([c["code_name"] for c in sub], t2) + [""]
    L += b3_table([c["code_name"] for c in sub if c["bin"] in (0, 1, 2)], t3) + [""]
    L += ["† IRIS-QEC makes one official submission per code; before it, up to 12 model proposals (rewrites or gate edits) are "
          "checked locally with the benchmark's checker. "
          "Stock-harness rows: latest benchmark commit 93208e3, default prompts, direct API harness. Published rows: the "
          "authors' March 2026 runs (GitHub Copilot harness, older prompts), recomputed on this subset; they are context, not a "
          "like-for-like comparison. Stim synthesis is a classical reference, not an IRIS-QEC result."]
    Path(REPO / a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
