"""Collect every completed IRIS-QEC attempt per code from a run tree, in time order.

A code's attempt is complete when its official submission is in `verifier.jsonl`, whether or not the process later
crashed (results.json is only written at the end of a chunk). Reporting rule used by the comparison scripts:
the first completed attempt is the reported result; later attempts (reruns after an infrastructure failure) are kept
as extra samples of run-to-run variation, never used to replace the first.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path


def iris_attempts(root: str | Path, task: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for f in glob.glob(str(Path(root) / "**" / "verifier.jsonl"), recursive=True):
        d = Path(f).parent
        if not (d / "artifacts.jsonl").exists():
            continue
        arts = {json.loads(l)["artifact_id"]: json.loads(l) for l in open(d / "artifacts.jsonl")}
        for l in open(f):
            v = json.loads(l)
            if v["kind"] != "official" or not v["task_id"].startswith(f"StabilizerBench.{task}."):
                continue
            art = arts.get(v["attempt_id"], {})
            path = d / art["content"]["path"] if art else None
            out.setdefault(v["task_id"].split(f"StabilizerBench.{task}.", 1)[1], []).append({
                "run_dir": str(d.relative_to(Path(root))), "timestamp": v["timestamp"], "valid": bool(v["valid"]),
                "text": path.read_text() if path and path.exists() else None,
                "derivation": art.get("lineage", {}).get("derivation"), "ft_score": v.get("ft_score"),
                "two_qubit_gates": (v.get("metrics") or {}).get("two_qubit_gates")})
    for v in out.values():
        v.sort(key=lambda a: a["timestamp"])
    return out
