"""Like-for-like B2 comparison on a subset: IRIS-QEC (live), the stock-harness baseline (same model), the offline
pipeline, and the published agents. Every IRIS-QEC and baseline circuit is re-checked here with the benchmark's oracles
(all generators preserved and strictly better than the input under the repo rule); the producers' own verdicts are ignored.

Usage: python harness/compare_b2.py --subset runs/live-b2-001/subset.json --iris runs/live-b2-001 \
           --baseline runs/baseline-001 --offline runs/full-001/summary.json --out runs/COMPARE_B2.md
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
sys.path.insert(0, str(REPO / "harness"))
from attempts import iris_attempts  # noqa: E402
from infra import infra_failure  # noqa: E402


def slug(code: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in code)


def check(task: bm.Task, text: str | None) -> dict:
    """Oracle re-check; returns validity, two-qubit gates and the paper's q_i."""
    if text == "INFRA":
        return {"valid": False, "two_qubit_gates": None, "q": 0.0, "note": "infrastructure failure", "infra": True}
    if not text:
        return {"valid": False, "two_qubit_gates": None, "q": 0.0, "note": "no circuit"}
    try:
        per = bm.check_stabilizers(text, task.generators)
        better, _ = bm.is_strictly_more_optimal(text, task.baseline_circuit)
        m, b = bm.compute_metrics(text).as_dict(), bm.compute_metrics(task.baseline_circuit).as_dict()
    except Exception as e:  # an unparsable circuit is invalid, not a crash
        return {"valid": False, "two_qubit_gates": None, "q": 0.0, "note": f"error: {e}"[:80]}
    ok = all(per.values()) and better
    d = lambda bb, oo: max(0.0, min(1.0, (bb - oo) / bb)) if bb else 0.0
    q = 0.75 * d(b["two_qubit_gates"], m["two_qubit_gates"]) + 0.25 * d(b["depth"], m["depth"]) if ok else 0.0
    note = "" if ok else ("generators broken" if not all(per.values()) else "not better than input")
    return {"valid": ok, "two_qubit_gates": m["two_qubit_gates"] if ok else None, "q": q, "note": note}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--subset", required=True)
    p.add_argument("--iris", required=True)
    p.add_argument("--baseline", required=True)
    p.add_argument("--iris-label", default="IRIS-QEC + Sonnet 5.5")
    p.add_argument("--iris2", help="second IRIS-QEC run tree (e.g. without classical tools)")
    p.add_argument("--iris2-label", default="IRIS-QEC + Sonnet 5.5, no classical tools")
    p.add_argument("--baseline2", help="second stock-harness run dir (e.g. GPT-5.2)")
    p.add_argument("--baseline2-label", default="Stock harness + GPT-5.2 (1 att/900 s)")
    p.add_argument("--offline", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    subset = json.loads(Path(a.subset).read_text())["codes"]
    tasks = {t.code_name: t for t in bm.load_tasks("B2")}
    offline = json.loads(Path(a.offline).read_text())["tasks"]["B2"]
    agents = list(offline["published"])

    attempts = iris_attempts(a.iris, "B2")          # rule: first completed attempt is reported (see harness/attempts.py)
    iris = {code.replace("_", " "): (atts[0]["text"], atts[0]["derivation"]) for code, atts in attempts.items()}
    iris2 = ({code.replace("_", " "): atts[0]["text"] for code, atts in iris_attempts(a.iris2, "B2").items()}
             if a.iris2 else {})

    rows = []
    for c in subset:
        code, t = c["code_name"], tasks[c["code_name"]]
        def stock(run_dir):
            res = Path(run_dir) / "B2" / slug(code) / "result.json"
            log = res.with_name("console.log")
            if not res.exists() or (log.exists() and infra_failure(log.read_text())):
                return "INFRA"
            rr = json.loads(res.read_text())["results"]
            return rr[0].get("optimized_circuit") if rr else None
        base_txt = stock(a.baseline)
        base2_txt = stock(a.baseline2) if a.baseline2 else None
        ir_txt, deriv = iris.get(code, (None, None))
        extra = [check(t, x["text"]) for x in attempts.get(code.replace(" ", "_"), [])[1:]]
        pc = offline["per_code"][code]
        pub = {ag.split()[0]: pc[ag] for ag in agents if ag in pc}
        rows.append({"bin": c["bin"], "code": code, "gens": len(t.generators),
                     "input": bm.compute_metrics(t.baseline_circuit).as_dict()["two_qubit_gates"],
                     "offline": {"valid": pc["full"]["solved"], "two_qubit_gates": pc["full"]["two_qubit_gates"], "q": pc["full"]["quality"] or 0.0},
                     "iris": {**check(t, ir_txt), "llm_written": deriv in ("llm_generation", "llm_edit")},
                     "iris_later_attempts": extra,
                     "iris2": check(t, iris2.get(code)) if a.iris2 else {"valid": False, "q": 0.0, "two_qubit_gates": None},
                     "baseline": check(t, base_txt),
                     "baseline2": check(t, base2_txt),
                     "published": {k: {"valid": v.get("solved"), "two_qubit_gates": v.get("two_qubit_gates"), "q": v.get("quality") or 0.0}
                                   for k, v in pub.items()}})

    def agg(get):
        return {"solved": sum(1 for r in rows if get(r)["valid"]), "S_cap": sum(r["gens"] for r in rows if get(r)["valid"]),
                "S_qual": round(sum(r["gens"] * get(r)["q"] for r in rows if get(r)["valid"]), 1)}
    systems = {a.iris_label: lambda r: r["iris"],
               "Stock harness + Sonnet 5.5 (1 att/900 s)": lambda r: r["baseline"],
               "Classical reference: Stim synthesis, no model": lambda r: r["offline"]}
    if a.iris2:
        systems = {k: v for k, v in list(systems.items())[:1]} | {a.iris2_label: lambda r: r["iris2"]} | dict(list(systems.items())[1:])
    if a.baseline2:
        systems[a.baseline2_label] = lambda r: r["baseline2"]
    for k in rows[0]["published"]:
        systems[f"Published {k}"] = (lambda k: lambda r: r["published"].get(k, {"valid": False, "q": 0.0}))(k)
    smax = sum(r["gens"] for r in rows)

    def h2h(x, y):
        w = t_ = l = 0
        for r in rows:
            gx, gy = x(r), y(r)
            if gx["valid"] and gy["valid"]:
                w += gx["two_qubit_gates"] < gy["two_qubit_gates"]; t_ += gx["two_qubit_gates"] == gy["two_qubit_gates"]
                l += gx["two_qubit_gates"] > gy["two_qubit_gates"]
            elif gx["valid"]:
                w += 1
            elif gy["valid"]:
                l += 1
        return w, t_, l

    L = [f"# B2 comparison on {len(rows)} stratified codes (same codes for every system)", "",
         "Every IRIS-QEC and baseline circuit was re-checked with the benchmark's oracles. Published rows are the paper's "
         "stored per-code results (other models, without Stim). Max S_cap on this subset: " + f"{smax}.", "",
         "| System | Solved | S_cap | S_qual |", "|---|---|---|---|"]
    for k, g in systems.items():
        s = agg(g)
        L.append(f"| {k} | {s['solved']}/{len(rows)} | {s['S_cap']} | {s['S_qual']} |")
    iris_g, base_g, off_g = systems[a.iris_label], systems["Stock harness + Sonnet 5.5 (1 att/900 s)"], systems["Classical reference: Stim synthesis, no model"]
    best_pub = lambda r: min((v for v in r["published"].values() if v["valid"]), key=lambda v: v["two_qubit_gates"],
                             default={"valid": False, "two_qubit_gates": None, "q": 0.0})
    for k in ("baseline", "baseline2"):
        n_infra = sum(1 for r in rows if r[k].get("infra"))
        if n_infra:
            L.append(f"\n**{n_infra} of {len(rows)} codes of `{k}` were cut short by an infrastructure failure (API credit, "
                     "rate limit, timeout); they are not model results and need a rerun.**")
    L += ["", "Head to head on two-qubit gates (win / tie / loss; a valid result beats an invalid one):", ""]
    pairs = [("stock harness, same model", base_g), ("classical reference (Stim)", off_g), ("best published agent per code", best_pub)]
    if a.baseline2:
        pairs.insert(1, (a.baseline2_label.lower(), systems[a.baseline2_label]))
    if a.iris2:
        i2 = systems[a.iris2_label]
        for name, other in [("stock harness, same model", base_g), ("full IRIS-QEC (with tools)", iris_g)]:
            w, t_, l = h2h(i2, other)
            L.append(f"- {a.iris2_label} vs {name}: {w} / {t_} / {l}")
    for name, other in pairs:
        w, t_, l = h2h(iris_g, other)
        L.append(f"- IRIS-QEC vs {name}: {w} / {t_} / {l}")
    L.append(f"- IRIS-QEC final circuits written by the model: {sum(r['iris']['llm_written'] for r in rows)} of {len(rows)}")
    b2g = systems.get(a.baseline2_label, lambda r: {"valid": False, "q": 0.0, "two_qubit_gates": None})
    rep = [r for r in rows if r["iris_later_attempts"]]
    if rep:
        g2 = lambda x: x["two_qubit_gates"] if x["valid"] else None
        first = sum(r["gens"] * r["iris"]["q"] for r in rep if r["iris"]["valid"])
        later = sum(r["gens"] * r["iris_later_attempts"][0]["q"] for r in rep if r["iris_later_attempts"][0]["valid"])
        L += ["", f"Run-to-run variation: {len(rep)} codes were run twice by IRIS-QEC (rerun after an infrastructure crash). "
              "The first completed attempt is reported; the second is shown here only.", "",
              "| Code | First attempt 2Q | Second attempt 2Q |", "|---|---|---|"]
        L += [f"| {r['code']} | {g2(r['iris'])} | {g2(r['iris_later_attempts'][0])} |" for r in rep]
        L += ["", f"S_qual on these {len(rep)} codes: first attempt {first:.1f}, second attempt {later:.1f}."]
    L += ["", "By size bin (input two-qubit gates), S_qual:", "", "| Bin | Input range | IRIS-QEC | Stock + Sonnet | Stock + GPT-5.2 | Stim reference | Best published |",
          "|---|---|---|---|---|---|---|"]
    for b in sorted({r["bin"] for r in rows}):
        rb = [r for r in rows if r["bin"] == b]
        sq = lambda g: round(sum(r["gens"] * g(r)["q"] for r in rb if g(r)["valid"]), 1)
        L.append(f"| {b} | {min(r['input'] for r in rb)}-{max(r['input'] for r in rb)} | {sq(iris_g)} | {sq(base_g)} | {sq(b2g)} | {sq(off_g)} | {sq(best_pub)} |")
    L += ["", "Per code, two-qubit gates of the final circuit (– = invalid or none):", "",
          "| Bin | Code | Input | Stim reference | IRIS-QEC | Stock + Sonnet | Stock + GPT-5.2 | Best published |", "|---|---|---|---|---|---|---|---|"]
    f = lambda g: str(g["two_qubit_gates"]) if g["valid"] else "–"
    for r in rows:
        bn = r["baseline"]
        L.append(f"| {r['bin']} | {r['code']} | {r['input']} | {f(r['offline'])} | {f(r['iris'])}{'' if r['iris']['valid'] else ' (' + r['iris']['note'] + ')'} | "
                 f"{f(bn)}{'' if bn['valid'] else ' (' + bn['note'] + ')'} | {f(r['baseline2'])}{'' if r['baseline2']['valid'] else ' (' + r['baseline2']['note'] + ')'} | {f(best_pub(r))} |")
    Path(a.out).write_text("\n".join(L) + "\n")
    (Path(a.out).with_suffix(".json")).write_text(json.dumps(rows, indent=1))
    print("\n".join(L[:30]))


if __name__ == "__main__":
    main()
