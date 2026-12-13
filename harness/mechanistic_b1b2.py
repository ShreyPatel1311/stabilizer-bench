"""Mechanistic analysis of IRIS-QEC against the published baseline agents on the full B1 and B2 datasets.

IRIS-QEC run: runs/full-15x300-001 (up to 15 checked model proposals within 300 s, one official submission per code),
with the same layer rule as harness/paper_tables_15x300.py (cap_rerun > resume > main for the codes each layer lists).
Published agents: the authors' per-code files listed in harness/paper_tables.py (PUB_B1, PUB_B2). Their B2 files log
every checker call ("evaluations"), which allows a step-level comparison; their B1 files hold only the final circuit.
Stim synthesis: runs/full-001/summary.json. No model calls are made; everything is read from stored files.

Usage: env/venv-dev/bin/python harness/mechanistic_b1b2.py [--out runs/MECHANISTIC_B1B2.md]
"""
from __future__ import annotations

import argparse
import glob
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paper_tables as pt  # noqa: E402
import paper_tables_15x300 as px  # noqa: E402
from compare_b2 import check  # noqa: E402

bm, REPO, RUN = pt.bm, pt.REPO, px.RUN
EXEC = {"executor.llm_propose": "propose", "executor.llm_edit": "edit"}


def u(c: str) -> str:
    return c.replace(" ", "_")


# ----------------------------------------------------------------------------------------------- IRIS-QEC step records
def owning_layer_dirs(task: str) -> dict[str, list[Path]]:
    """code (underscored) -> run directories of the layer that owns it."""
    main = sorted(Path(d) for d in glob.glob(str(RUN / task / f"{task}-llm-*")))
    own = {}
    for layer, lst in (("resume", f"{task.lower()}_resume.json"), ("cap_rerun", f"{task.lower()}_cap_rerun.json")):
        dirs = sorted(Path(d).parent for d in glob.glob(str(RUN / task / layer / "**" / "trace.jsonl"), recursive=True))
        for c in px.listed(lst):
            own[c] = dirs
    return defaultdict(lambda: main, own)


def read_dir(d: Path, task: str) -> dict[str, dict]:
    """task code -> {steps, official, wall, tokens_in, tokens_out, cost, calls} for one run directory."""
    arts = {json.loads(l)["artifact_id"]: json.loads(l) for l in open(d / "artifacts.jsonl")}
    out: dict[str, dict] = {}
    pre = f"StabilizerBench.{task}."

    def rec(tid):
        return out.setdefault(tid.split(pre, 1)[1], {"steps": [], "official": None, "wall": None, "tokens_in": 0,
                                                     "tokens_out": 0, "cost": 0.0, "calls": 0, "latency": []})
    for l in open(d / "verifier.jsonl"):
        v = json.loads(l)
        if not v["task_id"].startswith(pre):
            continue
        r = rec(v["task_id"])
        if v["kind"] == "official":
            r["official"] = r["official"] or v
            continue
        a = arts.get(v.get("attempt_id") or "")
        kind = a and EXEC.get(a["produced_by"]["component"])
        if kind:
            r["steps"].append({"kind": kind, "ts": v["timestamp"], "parse_ok": v["parse_ok"], "valid": v["valid"],
                               "preserved": v["preserved"], "total": v["total"], "better": v.get("better"),
                               "quality": v.get("quality") or 0.0, "error": v.get("error"),
                               "g2q": (v.get("metrics") or {}).get("two_qubit_gates")})
    for l in open(d / "trace.jsonl"):
        e = json.loads(l)
        if e["event_type"] == "task_end" and e.get("task_id", "").startswith(pre):
            rec(e["task_id"])["wall"] = e.get("duration_seconds")
    if (d / "ledger.jsonl").exists():
        for l in open(d / "ledger.jsonl"):
            e = json.loads(l)
            if e.get("category") != "model_call" or not str(e.get("task_id", "")).startswith(pre):
                continue
            r = rec(e["task_id"])
            r["tokens_in"] += e.get("input_tokens") or 0
            r["tokens_out"] += e.get("output_tokens") or 0
            r["cost"] += e.get("cost_usd") or 0.0
            r["calls"] += 1
            r["latency"].append(e.get("latency_s") or 0.0)
    for r in out.values():
        r["steps"].sort(key=lambda s: s["ts"])
    return out


def iris_records(task: str, codes: list[str]) -> dict[str, dict]:
    own = owning_layer_dirs(task)
    cache: dict[Path, dict] = {}
    res = {}
    for c in codes:
        cands = []
        for d in own[u(c)]:
            if d not in cache:
                cache[d] = read_dir(d, task)
            if u(c) in cache[d]:
                cands.append(cache[d][u(c)])
        with_off = [r for r in cands if r["official"]]
        res[c] = (min(with_off, key=lambda r: r["official"]["timestamp"]) if with_off else
                  (cands[0] if cands else {"steps": [], "official": None, "wall": None, "tokens_in": 0, "tokens_out": 0,
                                           "cost": 0.0, "calls": 0, "latency": []}))
    return res


# ------------------------------------------------------------------------------------------------------------ helpers
def bins(values: dict[str, float], edges: list[float], unit: str):
    labels, lo = [], None
    for e in edges:
        labels.append(f"≤{e:g}" if lo is None else f"{lo + 1:g}–{e:g}")
        lo = e
    labels.append(f">{edges[-1]:g}")

    def which(c):
        for i, e in enumerate(edges):
            if values[c] <= e:
                return i
        return len(edges)
    return labels, which, unit


def pct(a, b):
    return f"{a / b:.0%}" if b else "–"


def med(xs):
    return f"{st.median(xs):.0f}" if xs else "–"


def classify_failure(r: dict, task: str) -> str:
    s = r["steps"]
    if not s:
        return "no proposal finished in time"
    if not any(x["parse_ok"] for x in s):
        return "every proposal unparsable"
    best = max((x["preserved"] / x["total"]) for x in s if x["parse_ok"] and x["total"])
    if task == "B2" and any(x["parse_ok"] and x["preserved"] == x["total"] for x in s):
        return "generators kept but never better than input"
    return "near miss (≥90% generators)" if best >= 0.9 else "generators broken (<90%)"


# --------------------------------------------------------------------------------------------------------------- B1
def b1(L: list[str]):
    tasks = {t.code_name: t for t in bm.load_tasks("B1")}
    codes = list(tasks)
    g = {c: len(tasks[c].generators) for c in codes}
    first = px.merged("B1")
    final = {c: bool((first.get(u(c)) or [None])[0] and first[u(c)][0]["text"]
                     and all(bm.check_stabilizers(first[u(c)][0]["text"], tasks[c].generators).values())) for c in codes}
    rec = iris_records("B1", codes)
    stim = json.loads((REPO / "runs/full-001/summary.json").read_text())["tasks"]["B1"]["per_code"]
    pub = {}
    for name, cfg, rel in pt.PUB_B1:
        rr = {r["code_name"]: r for r in json.loads((bm.BENCH_ROOT / rel).read_text())["results"]}
        pub[f"{name} {cfg}"] = {c: (bool(rr[c].get("total")) and rr[c].get("preserved") == rr[c].get("total"),
                                    rr[c].get("elapsed_seconds"), not (rr[c].get("circuit") or "").strip())
                                if c in rr else None for c in codes}
    labels, which, _ = bins(g, [38, 80, 132], "generators")

    L += ["## B1: state preparation (192 codes)", ""]
    # 1. scaling with code size
    L += ["### B1.1 Solve rate by code size (generator count quartiles)", "",
          "| Agent | " + " | ".join(f"{x} gen." for x in labels) + " | All |", "|---|" + "---|" * (len(labels) + 1)]

    def srow(name, ok):
        cells = []
        for i in range(len(labels)):
            cs = [c for c in codes if which(c) == i]
            cells.append(pct(sum(1 for c in cs if ok(c)), len(cs)))
        return f"| {name} | " + " | ".join(cells) + f" | {pct(sum(1 for c in codes if ok(c)), len(codes))} |"
    L.append(srow("**IRIS-QEC 15 steps / 300 s**", lambda c: final[c]))
    for k, per in pub.items():
        if "GPT-4.1" in k:
            continue
        L.append(srow(k, lambda c, per=per: bool(per[c] and per[c][0])))
    L.append(srow("Stim synthesis (classical)", lambda c: stim[c]["full"]["solved"]))
    L += ["", f"Bin sizes: " + ", ".join(f"{labels[i]}: {sum(1 for c in codes if which(c) == i)}" for i in range(len(labels))), ""]

    # 2. overlap with the strongest published configuration and with the union
    best_k = max((k for k in pub if "GPT-4.1" not in k), key=lambda k: sum(1 for c in codes if pub[k][c] and pub[k][c][0]))
    any_pub = {c: any(pub[k][c] and pub[k][c][0] for k in pub) for c in codes}
    bk = {c: bool(pub[best_k][c] and pub[best_k][c][0]) for c in codes}
    L += ["### B1.2 Which codes each side solves", "",
          f"| Comparison | Both | IRIS-QEC only | Baseline only | Neither |", "|---|---|---|---|---|"]
    for name, other in [(f"vs best single published config ({best_k})", bk), ("vs union of all 10 published configs", any_pub)]:
        L.append(f"| {name} | {sum(final[c] and other[c] for c in codes)} | {sum(final[c] and not other[c] for c in codes)} | "
                 f"{sum(other[c] and not final[c] for c in codes)} | {sum(not final[c] and not other[c] for c in codes)} |")
    only_b = [c for c in codes if bk[c] and not final[c]]
    L += ["", f"Mean generator count of codes solved only by IRIS-QEC vs {best_k}: "
          f"{st.mean([g[c] for c in codes if final[c] and not bk[c]] or [0]):.0f}; solved only by the baseline: "
          f"{st.mean([g[c] for c in only_b] or [0]):.0f}.", ""]

    # 3. same-model ablation: first proposal vs verify-and-revise
    first_ok = {c: bool(rec[c]["steps"] and rec[c]["steps"][0]["valid"]) for c in codes}
    rescued = [c for c in codes if final[c] and not first_ok[c]]
    steps_to = Counter(next(i + 1 for i, s in enumerate(rec[c]["steps"]) if s["valid"]) for c in codes
                       if final[c] and any(s["valid"] for s in rec[c]["steps"]))
    L += ["### B1.3 Same model, with and without the verify-and-revise loop", "",
          "The first IRIS-QEC proposal is what Sonnet 5.5 produces from the prompt alone; everything after it uses checker "
          "feedback. Comparing the two isolates the loop from the model.", "",
          "| | Codes solved | S_cap |", "|---|---|---|",
          f"| First proposal only (one-shot Sonnet 5.5) | {sum(first_ok.values())} ({pct(sum(first_ok.values()), len(codes))}) | "
          f"{sum(g[c] for c in codes if first_ok[c]):,} |",
          f"| After verify-and-revise (official result) | {sum(final.values())} ({pct(sum(final.values()), len(codes))}) | "
          f"{sum(g[c] for c in codes if final[c]):,} |", "",
          f"The loop rescues {len(rescued)} codes whose first proposal failed (mean {st.mean([g[c] for c in rescued] or [0]):.0f} "
          f"generators, against {st.mean([g[c] for c in codes if first_ok[c]] or [0]):.0f} for codes solved at once). "
          "Step at which the first valid circuit appeared: "
          + ", ".join(f"step {k}: {v}" for k, v in sorted(steps_to.items())) + ".",
          f"First proposals that failed: {sum(1 for c in codes if rec[c]['steps'] and not first_ok[c])}; "
          f"of these, {sum(1 for c in codes if rec[c]['steps'] and not first_ok[c] and final[c])} were repaired.", ""]

    # 4. failure taxonomy
    fails = [c for c in codes if not final[c]]
    tax = Counter(classify_failure(rec[c], "B1") for c in fails)
    errs = Counter()
    for c in codes:
        for s in rec[c]["steps"]:
            if s["error"]:
                errs["prose or text in place of a circuit" if "Gate not found" in s["error"] or "prefix" in s["error"]
                     else "malformed gate targets" if "odd" in s["error"] or "even number" in s["error"] else "other"] += 1
    nsteps = sum(len(rec[c]["steps"]) for c in codes)
    L += ["### B1.4 How IRIS-QEC fails", "",
          f"{len(fails)} codes without a valid circuit (mean {st.mean([g[c] for c in fails] or [0]):.0f} generators):", ""]
    L += [f"- {k}: {v}" for k, v in tax.most_common()]
    fmt = [c for c in fails if rec[c]["steps"] and not any(x["parse_ok"] for x in rec[c]["steps"])]
    L += ["", "Codes where no proposal parsed: " + "; ".join(
        f"{c} ({g[c]} gen., {len(rec[c]['steps'])} proposals, first error: {rec[c]['steps'][0]['error'][:50]})" for c in fmt) + ".",
        f"{sum(1 for c in fmt if any(pub[k][c] and pub[k][c][0] for k in pub))} of these {len(fmt)} are solved by at least one "
        "published configuration. The verdict was fed back after each failure, yet the same kind of error recurred, and the "
        "stopping rule ended the search after a few seconds."]
    L += ["", f"Across all {nsteps} B1 proposals, {sum(errs.values())} did not parse or grade "
          f"({', '.join(f'{k}: {v}' for k, v in errs.most_common())}). The checker rejects these before they can become "
          "the submission.", ""]

    # 5. cost and time
    wall = [rec[c]["wall"] for c in codes if rec[c]["wall"] is not None]
    cost = sum(rec[c]["cost"] for c in codes)
    L += ["### B1.5 Time and cost", "",
          "| Agent | No circuit returned | Median time per code (s) | Median time, solved codes (s) |", "|---|---|---|---|",
          f"| IRIS-QEC 15 steps / 300 s | {sum(1 for c in codes if not (first.get(u(c)) or [{}])[0].get('text'))} | {med(wall)} | "
          f"{med([rec[c]['wall'] for c in codes if final[c] and rec[c]['wall']])} |"]
    for k, per in pub.items():
        if "GPT-4.1" in k:
            continue
        t = [per[c][1] for c in codes if per[c] and per[c][1] is not None]
        L.append(f"| {k} | {sum(1 for c in codes if per[c] is None or per[c][2])} | {med(t)} | "
                 f"{med([per[c][1] for c in codes if per[c] and per[c][0] and per[c][1]])} |")
    L += ["", "IRIS-QEC submits only verified circuits, so its 'no circuit returned' count equals its failures; for the "
          "published agents it counts runs that ended before the final circuit tool was called.",
          "", f"IRIS-QEC model spend on B1: ${cost:.2f} for {sum(rec[c]['calls'] for c in codes)} model calls "
          f"({sum(rec[c]['tokens_in'] for c in codes) / 1e6:.2f} M input, {sum(rec[c]['tokens_out'] for c in codes) / 1e6:.2f} M "
          f"output tokens); ${cost / max(1, sum(final.values())):.3f} per solved code. The published runs did not record "
          "token use.", ""]
    return {"final": final, "first_ok": first_ok, "rec": rec}


# --------------------------------------------------------------------------------------------------------------- B2
def b2(L: list[str]):
    tasks = {t.code_name: t for t in bm.load_tasks("B2") if t.baseline_circuit}
    codes = list(tasks)
    g = {c: len(tasks[c].generators) for c in codes}
    inp = {c: bm.compute_metrics(tasks[c].baseline_circuit).as_dict() for c in codes}
    first = px.merged("B2")
    fin = {c: check(tasks[c], (first.get(u(c)) or [{}])[0].get("text")) for c in codes}
    rec = iris_records("B2", codes)
    stim = json.loads((REPO / "runs/full-001/summary.json").read_text())["tasks"]["B2"]["per_code"]
    d = lambda x, y: max(0.0, min(1.0, (x - y) / x)) if x else 0.0
    qf = lambda b, o: 0.75 * d(b["two_qubit_gates"], o["two_qubit_gates"]) + 0.25 * d(b["depth"], o["depth"])
    pub = {}
    for name, cfg, rel in pt.PUB_B2:
        per = {}
        for r in json.loads((bm.BENCH_ROOT / rel).read_text())["results"]:
            c = r["code_name"]
            if c not in g:
                continue
            ok = bool(r.get("valid") and r.get("better"))
            ev = r.get("evaluations") or []
            evq = [qf(e["baseline"], e["candidate"]) for e in ev if e.get("valid") and e.get("better")]
            per[c] = {"ok": ok, "q": qf(r["baseline_metrics"], r["optimized_metrics"]) if ok else 0.0, "n_eval": len(ev),
                      "n_invalid": sum(1 for e in ev if not e.get("valid")), "best_eval_q": max(evq) if evq else None,
                      "first_ok": bool(ev and ev[0].get("valid") and ev[0].get("better")), "t": r.get("elapsed_seconds"),
                      "none": not r.get("optimized_circuit")}
        pub[f"{name} {cfg}"] = per
    labels, which, _ = bins({c: inp[c]["two_qubit_gates"] for c in codes}, [249, 572, 932], "input 2Q gates")

    L += ["## B2: circuit optimization (190 codes with an input circuit)", ""]
    # 1. scaling
    L += ["### B2.1 Success and mean quality q by input size (input two-qubit gate quartiles)", "",
          "Each cell: success rate / mean q over all codes in the bin (q = 0 for a failure).", "",
          "| Agent | " + " | ".join(f"{x} 2Q" for x in labels) + " | All |", "|---|" + "---|" * (len(labels) + 1)]

    def row(name, ok, q):
        cells = []
        for i in range(len(labels) + 1):
            cs = [c for c in codes if i == len(labels) or which(c) == i]
            cells.append(f"{pct(sum(1 for c in cs if ok(c)), len(cs))} / {st.mean([q(c) for c in cs]):.2f}")
        return f"| {name} | " + " | ".join(cells) + " |"
    L.append(row("**IRIS-QEC 15 steps / 300 s**", lambda c: fin[c]["valid"], lambda c: fin[c]["q"]))
    for k, per in pub.items():
        L.append(row(k, lambda c, per=per: bool(per.get(c) and per[c]["ok"]), lambda c, per=per: per[c]["q"] if per.get(c) else 0.0))
    L.append(row("Stim synthesis (classical)", lambda c: stim[c]["full"]["solved"], lambda c: stim[c]["full"]["quality"] or 0.0))
    beats_stim = sum(1 for c in codes if fin[c]["q"] > (stim[c]["full"]["quality"] or 0) + 1e-9)
    best_pub_q = {c: max((per[c]["q"] for per in pub.values() if per.get(c)), default=0.0) for c in codes}
    L += ["", f"Per code, IRIS-QEC has a higher q than Stim on {beats_stim} of {len(codes)} codes and a higher q than the best "
          f"of all 7 published configurations on {sum(1 for c in codes if fin[c]['q'] > best_pub_q[c] + 1e-9)}; the best "
          f"published configuration beats IRIS-QEC on {sum(1 for c in codes if best_pub_q[c] > fin[c]['q'] + 1e-9)}.", ""]

    # 2. same-model ablation and the search trajectory
    def best_so_far(c, k):
        qs = [s["quality"] for s in rec[c]["steps"][:k] if s["valid"]]
        return max(qs) if qs else 0.0
    first_ok = {c: bool(rec[c]["steps"] and rec[c]["steps"][0]["valid"]) for c in codes}
    curve = [(k, st.mean([best_so_far(c, k) for c in codes]), sum(1 for c in codes if best_so_far(c, k) > 0)) for k in
             (1, 2, 3, 5, 9, 12, 15)]
    L += ["### B2.2 Same model, with and without the loop; quality gained per step", "",
          "Best valid quality reached within the first k proposals (mean over all 190 codes; a code with no valid proposal "
          "yet counts as 0). Step 1 is one-shot Sonnet 5.5.", "",
          "| k proposals | " + " | ".join(str(k) for k, _, _ in curve) + " |", "|---|" + "---|" * len(curve),
          "| Mean best q | " + " | ".join(f"{m:.3f}" for _, m, _ in curve) + " |",
          "| Codes with a valid improvement | " + " | ".join(str(n) for _, _, n in curve) + " |", "",
          f"One-shot Sonnet 5.5 (first proposal) succeeds on {sum(first_ok.values())} codes "
          f"(S_qual {sum(g[c] * (rec[c]['steps'][0]['quality'] if first_ok[c] else 0) for c in codes):,.0f}); the official "
          f"result succeeds on {sum(1 for c in codes if fin[c]['valid'])} (S_qual {sum(g[c] * fin[c]['q'] for c in codes):,.0f}).", ""]

    # 3. which action produced the submitted circuit and the improvements
    win = Counter()
    imp = Counter()
    gain = Counter()
    nprop = Counter()
    vprop = Counter()
    for c in codes:
        bestq, best_kind = 0.0, None
        for s in rec[c]["steps"]:
            nprop[s["kind"]] += 1
            vprop[s["kind"]] += bool(s["valid"])
            if s["valid"] and s["quality"] > bestq + 1e-12:
                imp[s["kind"]] += 1
                gain[s["kind"]] += g[c] * (s["quality"] - bestq)
                bestq, best_kind = s["quality"], s["kind"]
        if best_kind:
            win[best_kind] += 1
    tot_gain = sum(gain.values()) or 1
    L += ["### B2.3 Whole-circuit rewrites against gate edits", "",
          "| Action | Proposals | Valid and better | Improvements of the incumbent | Share of S_qual gained | Codes where it made the final circuit |",
          "|---|---|---|---|---|---|"]
    for k in ("propose", "edit"):
        L.append(f"| {'whole-circuit rewrite' if k == 'propose' else 'JSON gate edit'} | {nprop[k]} | {pct(vprop[k], nprop[k])} | "
                 f"{imp[k]} | {gain[k] / tot_gain:.0%} | {win[k]} |")
    L.append("")
    # gain by step position, split at the planner's edits-first threshold (600 two-qubit gates in the input)
    gpos = defaultdict(float)
    tail_steps = tail_cost_steps = all_steps = 0
    for c in codes:
        size = "large" if inp[c]["two_qubit_gates"] > 600 else "small"
        bestq, last = 0.0, 0
        for i, s in enumerate(rec[c]["steps"]):
            if s["valid"] and s["quality"] > bestq + 1e-12:
                gpos[(size, "1–5" if i < 5 else "6+", s["kind"])] += g[c] * (s["quality"] - bestq)
                bestq, last = s["quality"], i + 1
        all_steps += len(rec[c]["steps"])
        tail_steps += len(rec[c]["steps"]) - last
    nl = sum(1 for c in codes if inp[c]["two_qubit_gates"] > 600)
    L += ["S_qual gained by step position. The planner tries JSON edits before whole rewrites when the incumbent has more "
          f"than 600 two-qubit gates ({nl} codes) and rewrites first otherwise ({len(codes) - nl} codes).", "",
          "| Inputs | Steps 1–5, rewrite | Steps 1–5, edit | Steps 6+, rewrite | Steps 6+, edit |", "|---|---|---|---|---|"]
    for size, lab in (("small", "≤600 2Q (rewrite first)"), ("large", ">600 2Q (edits first)")):
        L.append(f"| {lab} | " + " | ".join(f"{gpos[(size, w, k)]:,.0f}" for w in ("1–5", "6+") for k in ("propose", "edit")) + " |")
    L += ["", f"Steps taken after a code's last improvement: {tail_steps} of {all_steps} ({pct(tail_steps, all_steps)}). These "
          "are the retries and the other action's turn that the stopping rule requires before it ends a search.", ""]

    # 4. what the published agents do with their checker
    L += ["### B2.4 How the published agents use their checker (from their logged evaluations)", "",
          "Invalid = unparsable or at least one generator broken (a correct circuit that is not yet better counts as valid "
          "here, as in the authors' logs).", "",
          "| Agent | No circuit returned | Median checker calls | Codes with >15 calls | Invalid share of calls | Codes where a valid, better circuit was "
          "checked but not submitted | Codes submitted below the best checked q |", "|---|---|---|---|---|---|---|"]
    for k, per in pub.items():
        cs = [c for c in codes if per.get(c)]
        lost = sum(1 for c in cs if per[c]["best_eval_q"] is not None and not per[c]["ok"])
        below = sum(1 for c in cs if per[c]["ok"] and per[c]["best_eval_q"] is not None and per[c]["q"] < per[c]["best_eval_q"] - 1e-9)
        ne = sum(per[c]["n_eval"] for c in cs)
        L.append(f"| {k} | {sum(1 for c in cs if per[c]['none'])} | {med([per[c]['n_eval'] for c in cs])} | {sum(1 for c in cs if per[c]['n_eval'] > 15)} | "
                 f"{pct(sum(per[c]['n_invalid'] for c in cs), ne)} | {lost} | {below} |")
    ip = [s for c in codes for s in rec[c]["steps"]]
    L.append(f"| **IRIS-QEC 15 steps / 300 s** | {sum(1 for c in codes if not (first.get(u(c)) or [{}])[0].get('text'))} | "
             f"{med([len(rec[c]['steps']) for c in codes])} | "
             f"{sum(1 for c in codes if len(rec[c]['steps']) > 15)} | "
             f"{pct(sum(1 for s in ip if not (s['parse_ok'] and s['total'] and s['preserved'] == s['total'])), len(ip))} | "
             f"{sum(1 for c in codes if any(s['valid'] for s in rec[c]['steps']) and not fin[c]['valid'])} | "
             f"{sum(1 for c in codes if fin[c]['valid'] and fin[c]['q'] < best_so_far(c, 99) - 1e-9)} |")
    L += ["", "For the published agents the attempt limit is prompt text, so call counts can exceed it, and the agent decides "
          "what to submit. In IRIS-QEC the harness counts steps and always submits the best valid circuit it has checked; it "
          "submits nothing when no checked circuit is valid, so its 'no circuit returned' count equals its failures. For the "
          "published agents the count also includes runs that ended (time limit or the agent stopping) before the final "
          "circuit tool was called.", ""]

    # 5. failures, time and cost
    fails = [c for c in codes if not fin[c]["valid"]]
    tax = Counter(classify_failure(rec[c], "B2") for c in fails)
    wall = [rec[c]["wall"] for c in codes if rec[c]["wall"] is not None]
    cost = sum(rec[c]["cost"] for c in codes)
    lat = [x for c in codes for x in rec[c]["latency"]]
    big = [c for c in codes if which(c) == len(labels) - 1]
    L += ["### B2.5 Failures, time and cost", "",
          f"{len(fails)} IRIS-QEC failures: " + "; ".join(f"{k}: {v}" for k, v in tax.most_common()) + ".", "",
          "| Agent | Median time per code (s) |", "|---|---|", f"| IRIS-QEC 15 steps / 300 s | {med(wall)} |"]
    for k, per in pub.items():
        L.append(f"| {k} | {med([per[c]['t'] for c in codes if per.get(c) and per[c]['t'] is not None])} |")
    L += ["", f"IRIS-QEC model spend on B2: ${cost:.2f} for {sum(rec[c]['calls'] for c in codes)} model calls "
          f"({sum(rec[c]['tokens_in'] for c in codes) / 1e6:.2f} M input, {sum(rec[c]['tokens_out'] for c in codes) / 1e6:.2f} M "
          f"output tokens); median model latency {st.median(lat):.0f} s per call. On the largest quartile of inputs "
          f"(>{932} two-qubit gates) the median number of proposals is {med([len(rec[c]['steps']) for c in big])}, "
          f"against {med([len(rec[c]['steps']) for c in codes if which(c) == 0])} on the smallest.", ""]
    return {"fin": fin, "rec": rec}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="runs/MECHANISTIC_B1B2.md")
    a = p.parse_args(argv)
    L = ["# Mechanistic analysis: IRIS-QEC against the published baseline agents (B1 and B2, full dataset)", "",
         "IRIS-QEC: runs/full-15x300-001 (Sonnet 5.5, up to 15 checked proposals within 300 s, one submission per code). "
         "Published agents: the authors' per-code result files. All numbers are read from stored files; no model calls.", ""]
    b1(L)
    b2(L)
    Path(REPO / a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
