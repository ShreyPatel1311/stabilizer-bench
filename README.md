# IRIS-QEC on StabilizerBench

IRIS-QEC is a verifier guided search scaffold for quantum error correction circuits. A language model (Claude Sonnet 5.5)
proposes whole circuits or exact JSON gate edits; every proposal is graded by the oracles of
[StabilizerBench](https://github.com/uw-math-ai/quantum-ai) (Paz et al., arXiv:2604.21287); an incumbent circuit is
replaced only when a task specific key improves; and at most one official submission is made per code.

This repository holds the code, the run records behind every number of the manuscript, and a notebook that reproduces
them offline.

## Results (main campaign, up to 15 verified proposals and 300 s per code)

Scores are percentages of their maximum, the sum of generator counts over the dataset (16,340 for B1, 16,178 for B2 and B3).

| Task | Codes | IRIS-QEC | Best published agent |
|---|---|---|---|
| B1 state preparation | 192 | 166 solved (86.5%), S_cap 82.5% | 80.2% solved |
| B2 circuit optimization | 190 | 186 successes (97.9%), S_qual 37.8% | S_qual 18.0% |
| B3 fault tolerance, paper rule | 190 | S_cap 23.5%, S_qual 2.5% | S_cap 17.5%, S_qual 1.6% |
| B3 fault tolerance, strict rule | 190 | 61 valid circuits, S_cap 14.7% | 29 valid circuits, S_cap 5.2% |

Classical synthesis with Stim (no model) solves every B1 code and reaches S_qual 35.0% on B2. A planning ablation with
gate edits switched off lowers B2 successes from 186 to 136 and valid B3 circuits from 61 to 29.

## Reproducing the results

Everything below runs offline. No model is called and no API key is needed.

```bash
git clone https://github.com/ShreyPatel1311/stabilizer-bench.git
cd stabilizer-bench
git submodule update --init third_party/quantum-ai     # benchmark oracles and the authors' result files, commit 93208e3
python -m venv .venv && . .venv/bin/activate
pip install -r env/requirements-notebook.txt
jupyter notebook reproduce.ipynb                       # or: jupyter nbconvert --to notebook --execute reproduce.ipynb
```

[`reproduce.ipynb`](reproduce.ipynb) re-grades every stored circuit with the benchmark's oracles, rebuilds the tables and
figures of the manuscript (written to `build/`), converts the scores to percentages and checks 22 reported numbers
against the manuscript. The committed copy is executed, so its outputs can be read without running it.

The individual analysis scripts can also be run directly, for example `python harness/paper_tables_15x300.py --out build/tables.md`.

| Script | Produces |
|---|---|
| `harness/paper_tables_15x300.py` | Tables B1, B2, B3 of the main campaign, with the published rows recomputed |
| `harness/b3_paper_rule.py` | B3 under the paper's scoring rule (`--check-published` recomputes the published rows) |
| `harness/mechanistic_b1b2.py` | Revise loop ablation, results by code size, comparison with Stim, failure analysis |
| `harness/planning_ablation.py` | Planning ablation: rewrites only against the final configuration |
| `harness/paper_tables.py`, `harness/paper_tables_b3_full.py` | Appendix: development runs |

## Repository layout

| Path | Content |
|---|---|
| `iris_qec/` | The IRIS-QEC pipeline: verifier gateway, analyst, planner, executor, prompts, claim store, run records |
| `harness/` | Run driver (`llm_pilot.py`), stock harness baseline (`run_baseline.py`) and the analysis scripts above |
| `runs/` | Run records used in the manuscript; see [`runs/README.md`](runs/README.md) |
| `reproduce.ipynb` | Offline reproduction of all tables and figures |
| `tests/` | Offline tests for `iris_qec` (`pytest`) |
| `schemas/` | JSON Schemas of the run records |
| `env/` | Locked requirements of the benchmark and of the development environment, notebook requirements |
| `third_party/quantum-ai` | StabilizerBench, pinned as a git submodule (not redistributed here) |

## Running new searches (uses the Anthropic API)

New runs call the model and cost money, so they are disabled unless `IRIS_QEC_ALLOW_LIVE=1` is set. The launch scripts
in `runs/launch_*.sh` show the exact commands used for each run. They read the API key from a `.env` file whose path is
given in `IRIS_ENV_FILE`; keep that file outside the repository (`.env` files are ignored by git). Example:

```bash
export IRIS_ENV_FILE=~/secrets/anthropic.env    # contains ANTHROPIC_API_KEY=...
bash runs/launch_full_15x300.sh
```

## Notes

- Published agent rows come from the authors' result files in the submodule. They use other model versions, prompts and
  harnesses, so they give context rather than a controlled comparison.
- All results are single runs of each configuration.
- Absolute local paths in the run records were replaced by `<repo>` and `<workspace>` before publication.
