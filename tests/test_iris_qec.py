"""Offline tests: no network, no model calls. Not yet executed (see README)."""
import json
from pathlib import Path

import pytest

from iris_qec import benchmark as bm
from iris_qec.circuits import peephole, same_unitary, to_ops, to_text
from iris_qec.claims import KnowledgeManager
from iris_qec.config import Budget, Pricing, RunConfig
from iris_qec.flags import plan_flags
from iris_qec.llm import AnthropicClient, BudgetExceeded, SpendGuard
from iris_qec.pipeline import run, score
from iris_qec.verifier import VerifierGateway
from iris_qec import classical


def test_peephole_cancels_and_drops_trivial():
    assert peephole(to_ops("CX 0 1\nCX 0 1\n")) == []
    assert to_text(peephole(to_ops("Z 0\nH 0\nCX 1 0\n"))) == "H 0\n"   # Z on |0>, CX with |0> control


def test_same_unitary():
    assert same_unitary(to_ops("CX 0 1\nCX 1 0\nCX 0 1\n"), to_ops("SWAP 0 1\n"))
    assert not same_unitary(to_ops("CX 0 1\n"), to_ops("CX 1 0\n"))


def test_b1_seed_valid_on_steane():
    task = bm.load_tasks("B1", ["Steane"])[0]
    gw = VerifierGateway(task, attempt_budget=1)
    verdicts = [gw.diagnose(text) for _, text in classical.seeds("B1", task.generators, task.n, None)]
    assert any(v.valid for v in verdicts)
    assert gw.official_calls == 0


def test_flags_preserve_stabilizers():
    task = bm.load_tasks("B3", ["Steane"])[0]
    gw = VerifierGateway(task, attempt_budget=1)
    for _, text, _ in plan_flags(task, task.baseline_circuit, max_flags=3):
        v = gw.diagnose(text)
        assert v.preserved == v.total


def test_claim_revision(tmp_path):
    km = KnowledgeManager(True)
    c = km.record("x helps", {"task": "B2", "family": "Steane"}, "e1", True)
    assert c.status == "active"
    km.record("x helps", {"task": "B2", "family": "Steane"}, "e2", False)
    assert c.status == "qualified"
    km.save(tmp_path / "c.json")
    assert json.loads((tmp_path / "c.json").read_text())[0]["claim_id"] == c.claim_id


def test_live_client_refused_without_opt_in(monkeypatch):
    monkeypatch.delenv("IRIS_QEC_ALLOW_LIVE", raising=False)
    with pytest.raises(PermissionError):
        AnthropicClient("m", SpendGuard(Budget(), None), lambda r: None, allow_live=True)


def test_spend_guard_blocks_over_cap():
    g = SpendGuard(Budget(max_model_calls=5, max_output_tokens_per_call=100000, max_cost_usd=0.01), Pricing(3, 15, "test"))
    with pytest.raises(BudgetExceeded):
        g.check(prompt_chars=1000)


def test_offline_pipeline_b1_steane(tmp_path):
    cfg = RunConfig(run_id="test-b1", task="B1", codes=["Steane"], model_provider="none")
    cfg.components["llm"] = False
    results = run(cfg, tmp_path)
    assert results[0]["official_calls"] <= 1
    for name in ("run_manifest.json", "trace.jsonl", "artifacts.jsonl", "verifier.jsonl", "results.json", "cost_ledger.json"):
        assert (tmp_path / "test-b1" / name).exists()
    assert score(results)["instances"] == 1


def test_first_completed_attempt_is_reported(tmp_path):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness"))
    from attempts import iris_attempts
    for name, ts, gates in [("retry", "2026-11-01T20:30:00Z", 9), ("crashed/first", "2026-11-01T20:05:00Z", 7)]:
        d = tmp_path / name
        (d / "artifacts").mkdir(parents=True)
        (d / "artifacts" / "a.stim").write_text("H 0\n")
        (d / "artifacts.jsonl").write_text(json.dumps({"artifact_id": "a", "content": {"path": "artifacts/a.stim"},
                                                       "lineage": {"derivation": "llm_generation"}}) + "\n")
        (d / "verifier.jsonl").write_text(json.dumps({"kind": "official", "task_id": "StabilizerBench.B2.Steane", "attempt_id": "a",
                                                      "timestamp": ts, "valid": True, "metrics": {"two_qubit_gates": gates}}) + "\n")
    atts = iris_attempts(tmp_path, "B2")["Steane"]
    assert [a["two_qubit_gates"] for a in atts] == [7, 9]       # time order, regardless of directory order


def test_apply_model_edits():
    from iris_qec.executor import apply_edits
    ops = to_ops("H 0\nCX 0 1\nCX 0 1\nCX 1 2\n")
    out = apply_edits(ops, '{"edits": [{"op": "delete", "lines": [1, 2]}, {"op": "replace", "line": 3, "with": ["CZ 1 2"]},'
                           ' {"op": "insert_after", "line": 0, "gates": ["S 0"]}]}')
    assert to_text(out) == "H 0\nS 0\nCZ 1 2\n"
    assert apply_edits(ops, "not json") is None
    assert apply_edits(ops, '{"edits": [{"op": "replace", "line": 0, "with": ["NOTAGATE 0"]}]}') is None


def test_malformed_candidates_are_rejected_not_crashing():
    task = bm.load_tasks("B1", ["Steane"])[0]
    gw = VerifierGateway(task, attempt_budget=1)
    for bad in ("CZ 0 3 6\n", "Target circuit:\nH 0\n", "H 0\nCX 0\n"):
        v = gw.diagnose(bad)
        assert not v.valid
