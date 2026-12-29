"""Operational resume of persisted producer snapshot 52520234666 (run 52523015346).

Pins the audit-ready chain diagnosis with executable, offline evidence:

1. exact GitHub chain classification of failed run 52520234666 (team success,
   audit step 5 failure, no /audit ref, no gate, integrate skipped, logs 403);
2. root-cause classification of the audit failure as FREE_MODEL_QUOTA_EXHAUSTION
   from a committed local reproduction (discrimination controls included);
3. one-command offline re-derivation of the committed current-run diagnosis;
4. shipped v68 P0 rejection/incumbent leg, network-blocked query->bundle->
   answer->counter-authority->clickable-map slice, and fail-closed state hygiene.

No frozen gate, rubric, threshold, bar or serve verdict is touched; this module
does not mint an audit gate.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "product" / "resume_snapshot_verify.py"
JOBS = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52520234666_run_jobs.json"
)
REPRO = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52520234666_free_quota_reproduction.json"
)
ARTIFACT = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52523015346_resume_diagnosis.json"
)
_spec = importlib.util.spec_from_file_location("resume_snapshot_verify_52523015346", PROBE)
assert _spec and _spec.loader
rsv = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rsv
_spec.loader.exec_module(rsv)


def _canonical(doc: dict) -> dict:
    """Strip wall-clock timing and dirty-tree path lists only."""
    doc = copy.deepcopy(doc)
    doc.pop("elapsed_seconds", None)
    doc["runnable_slice"]["offline_slice"].pop("build_seconds", None)
    doc["topology"].pop("working_tree_delta_paths", None)
    return doc


def test_chain_classification_recomputed_from_committed_github_snapshot():
    jobs_doc = json.loads(JOBS.read_text(encoding="utf-8"))
    chain = rsv.classify_chain(jobs_doc)
    assert chain["run_id"] == 52520234666
    assert chain["team_conclusion"] == "success"
    assert chain["audit_conclusion"] == "failure"
    assert chain["audit_failed_steps"] == ["Independent audit"]
    assert chain["audit_skipped_steps"] == [
        "Enforce audit scope and read gate", "Persist audit snapshot"
    ]
    assert chain["integrate_conclusion"] == "skipped"
    assert chain["gate_file_present"] is False
    assert chain["audit_ref_present"] is False
    assert chain["classification"] == "AUDIT_STEP_FAILURE_NO_GATE"


def test_free_quota_reproduction_and_discrimination_controls():
    repro = json.loads(REPRO.read_text(encoding="utf-8"))
    out = rsv.classify_free_quota_reproduction(repro)
    assert out["classification"] == "FREE_MODEL_QUOTA_EXHAUSTION"
    assert out["pass"] is True
    assert out["n_attempts"] == 3
    assert out["models"] == ["opencode/big-pickle", "opencode/mimo-v2.6-flash-free"]
    assert out["model_health_last_checked_run_id"] == 52523090676
    assert out["wrapper_classification"].startswith("NON_TRANSIENT")

    bad_error = copy.deepcopy(repro)
    bad_error["attempts"][0]["error"] = "some other error"
    assert rsv.classify_free_quota_reproduction(bad_error)["pass"] is False

    single_model = copy.deepcopy(repro)
    single_model["attempts"] = repro["attempts"][:1]
    assert rsv.classify_free_quota_reproduction(single_model)["pass"] is False

    no_probe = copy.deepcopy(repro)
    no_probe["healthy_probe_controls"] = []
    assert rsv.classify_free_quota_reproduction(no_probe)["pass"] is False


def test_one_command_offline_auditor_rederivation_matches_committed_artifact(tmp_path):
    bootstrap = rsv.ensure_refs(allow_fetch=True)
    assert bootstrap["pin_ok"] is True
    scratch = tmp_path / "rederived_52523015346.json"
    proc = subprocess.run(
        [sys.executable, str(PROBE), "--run-id", "52523015346", "--no-fetch",
         "--jobs-json", str(JOBS.relative_to(ROOT)),
         "--repro-json", str(REPRO.relative_to(ROOT)), "--out", str(scratch)],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _canonical(json.loads(scratch.read_text(encoding="utf-8"))) == _canonical(
        json.loads(ARTIFACT.read_text(encoding="utf-8"))
    )


def test_shipped_v68_slice_p0_and_fail_closed_posture():
    p0 = rsv.verify_p0_rejection_leg()
    assert p0["pass"] is True
    assert [r["decision_id"] for r in p0["defective_rows"]] == [d[1] for d in rsv.DEFECTIVE]
    assert all(r["verified_after"] is False and r["downgraded"] for r in p0["defective_rows"])
    assert p0["sound_row"]["decision_id"] == "bstger_SK.2023.49"
    assert p0["sound_row"]["verified_after"] is True
    sl = rsv.verify_runnable_slice()
    assert sl["pass"] is True
    assert sl["offline_slice"]["n_decisions"] == 100
    assert sl["offline_slice"]["answer_status"] == "ready"
    assert sl["page_contract"]["pass"] is True
    assert sl["detail_evidence_probe"]["pass"] is True
    state = json.loads((ROOT / "state" / "product.json").read_text(encoding="utf-8"))
    assert rsv.state_hygiene_ok(state) is True
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert rsv.state_hygiene_ok(dict(state, **{key: True})) is False


def test_workflow_state_contract_passes():
    proc = subprocess.run(
        [sys.executable, "product/state_contract.py", "--check", "--direction-version", "68"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
