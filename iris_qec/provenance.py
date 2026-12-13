"""Provenance for run records: which code and which environment produced a run.

Recorded so a result can be tied to exact source (git commit, uncommitted changes, per-file hashes) and to the
interpreter and package versions that actually ran, plus machine load for time-limited runs.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_GLOBS = ("iris_qec/*.py", "harness/*.py", "harness/*.sh")
PACKAGES = ("stim", "anthropic", "numpy", "httpx2", "pydantic", "python-dotenv", "fastmcp")
LOCKS = {"venv-dev": "env/requirements-dev.lock", "venv": "env/requirements.lock"}


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def code_state() -> dict:
    files = sorted(p for g in SOURCE_GLOBS for p in REPO_ROOT.glob(g))
    hashes = {str(p.relative_to(REPO_ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    combined = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in hashes.items()).encode()).hexdigest()
    dirty = _git("status", "--porcelain", "--", "iris_qec", "harness")
    return {"git_commit": _git("rev-parse", "HEAD"), "uncommitted_changes": bool(dirty) if dirty is not None else None,
            "source_sha256": combined, "files": hashes}


def env_state() -> dict:
    pkgs = {}
    for name in PACKAGES:
        try:
            pkgs[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    venv = Path(sys.prefix).name
    try:
        load = [round(x, 2) for x in os.getloadavg()]
    except OSError:
        load = None
    return {"python_executable": sys.executable, "venv": venv, "lock_ref": LOCKS.get(venv),
            "packages": pkgs, "cpu_count": os.cpu_count(), "loadavg_1_5_15_at_start": load}
