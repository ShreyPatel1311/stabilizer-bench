"""Stock-harness baseline on a code subset: one benchmark process per code, `--workers` in parallel, all under one
shared spend cap (smoke_launcher.py DEV-6). The upstream harness and prompts are used unmodified.

Usage: python harness/run_baseline.py --task B2 --subset runs/live-b2-001/subset.json --out runs/baseline-001 \
           --env-file <.env> --cap-usd 15 --price-in 2 --price-out 10 --model claude-sonnet-5-5 --harness anthropic \
           --attempts 1 --timeout 900
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from iris_qec.provenance import code_state, env_state  # noqa: E402
sys.path.insert(0, str(ROOT / "harness"))
from infra import infra_failure  # noqa: E402
VENV_PY = Path(os.environ.get("IRIS_VENV_PY", ROOT.parent / "week1" / "env" / "venv" / "bin" / "python"))
DATASET = ROOT / "third_party" / "quantum-ai" / "data" / "circuit_dataset.jsonl"


def slug(code: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in code)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--task", required=True, choices=["B2", "B3"])
    p.add_argument("--subset", required=True)
    p.add_argument("--bins", type=int, nargs="*", help="only these size bins of the subset")
    p.add_argument("--out", required=True)
    p.add_argument("--env-file", required=True)
    p.add_argument("--cap-usd", type=float, required=True, help="shared by every process using the same --out")
    p.add_argument("--price-in", type=float, required=True)
    p.add_argument("--price-out", type=float, required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--harness", required=True)
    p.add_argument("--attempts", type=int, default=1)
    p.add_argument("--timeout", type=int, required=True)
    p.add_argument("--max-tokens", type=int, default=16000)
    p.add_argument("--max-requests", type=int, default=30, help="per code")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--openai-effort", help="reasoning effort sent on every OpenAI request (launcher DEV-7)")
    p.add_argument("--only-failed", action="store_true",
                   help="skip codes that already have a result not cut short by an API/cap error; failed attempts move to <code>/failed-N")
    a = p.parse_args(argv)
    out = (ROOT / a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    codes = [c["code_name"] for c in json.loads(Path(a.subset).read_text())["codes"] if not a.bins or c["bin"] in a.bins]
    rows = {json.loads(l)["source_code"]: l for l in DATASET.read_text().splitlines()}
    def failed(code):
        rd = out / a.task / slug(code)
        log = (rd / "console.log").read_text() if (rd / "console.log").exists() else ""
        return not (rd / "result.json").exists() or infra_failure(log) is not None
    if a.only_failed:
        codes = [c for c in codes if failed(c)]
        for c in codes:
            rd = out / a.task / slug(c)
            if rd.exists():
                k = 1
                while (rd / f"failed-{k}").exists():
                    k += 1
                (rd / f"failed-{k}").mkdir()
                for f in rd.iterdir():
                    if not f.name.startswith("failed-"):
                        f.rename(rd / f"failed-{k}" / f.name)
    print(f"{len(codes)} codes to run", flush=True)
    jobs = [(i, c) for i, c in enumerate(codes)]

    def work(job):
        i, code = job
        w = i % a.workers
        repo = out / f"worker-{a.task}-{w}" / "repo"
        rd = out / a.task / slug(code)
        rd.mkdir(parents=True, exist_ok=True)
        (rd / "input.jsonl").write_text(rows[code] + "\n")
        env = dict(os.environ, SMOKE_REPO=str(repo), SMOKE_LEDGER=str(rd / "ledger.jsonl"), SMOKE_SCRIPT=f"{a.task}/run.py",
                   SMOKE_ENV_FILE=a.env_file, SMOKE_MAX_TOKENS=str(a.max_tokens), SMOKE_MAX_REQUESTS=str(a.max_requests),
                   SMOKE_SPEND_STATE=str(out / "spend_state.json"), SMOKE_CAP_USD=str(a.cap_usd),
                   SMOKE_PRICE_IN=str(a.price_in), SMOKE_PRICE_OUT=str(a.price_out),
                   **({"SMOKE_OPENAI_EFFORT": a.openai_effort} if a.openai_effort else {}))
        cmd = [str(VENV_PY), str(ROOT / "harness" / "smoke_launcher.py"), "--", "--benchmarks", str(rd / "input.jsonl"),
               "--model", a.model, "--harness", a.harness, "--attempts", str(a.attempts), "--timeout", str(a.timeout),
               "--output", str(rd / "result.json")]
        (rd / "command.json").write_text(json.dumps({
            "argv": cmd[1:], "worker": w, "started_at": datetime.now(timezone.utc).isoformat(),
            "harness_python": str(VENV_PY), "harness_lock_ref": "env/requirements.lock",
            "benchmark_commit": "93208e3468d2aa217dfe645bead0fb963cd8b279 (pristine export per worker)",
            "launcher_env": {k: env[k] for k in ("SMOKE_MAX_TOKENS", "SMOKE_MAX_REQUESTS", "SMOKE_CAP_USD", "SMOKE_PRICE_IN",
                                                 "SMOKE_PRICE_OUT", "SMOKE_OPENAI_EFFORT") if k in env},
            "code": code_state(), "runner_env": env_state()}, indent=2) + "\n")
        with open(rd / "console.log", "w") as log:
            rc = subprocess.run(cmd, cwd=repo, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        print(f"{a.task} {code}: exit {rc}", flush=True)
        return code, rc

    for w in range(min(a.workers, len(jobs))):          # one pristine export per worker; codes in a worker run in turn
        if not (out / f"worker-{a.task}-{w}" / "repo").exists():
            subprocess.run([str(ROOT / "harness" / "prepare_run.sh"), str((out / f"worker-{a.task}-{w}").relative_to(ROOT / "runs"))],
                           check=True, stdout=subprocess.DEVNULL)
    by_worker = [[j for j in jobs if j[0] % a.workers == w] for w in range(a.workers)]
    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(lambda js: [work(j) for j in js], by_worker))
    print("spend:", (out / "spend_state.json").read_text() if (out / "spend_state.json").exists() else "none")


if __name__ == "__main__":
    main()
