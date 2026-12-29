"""Direction v68 operational resume of persisted producer snapshot 52517403268.

Pins the audit-ready, self-verifying deliverable with executable evidence:

1. exact GitHub chain diagnosis of run 52517403268 (team success, audit step 5
   failure, no /audit ref, no gate, integrate skipped, logs HTTP 403);
2. pin-verified remote-ref bootstrap so the probe re-derives the topology on a
   fresh/partial checkout instead of crashing with KeyError('sha');
3. one-command offline auditor re-derivation of the committed diagnosis artifact;
4. shipped v68 P0 rejection/incumbent leg + network-blocked query->bundle->
   answer->counter-authority->clickable-map slice + fail-closed state hygiene.

No frozen gate, rubric, threshold, bar or serve verdict is touched; this module
does not mint an audit gate.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "product" / "resume_snapshot_verify.py"
ARTIFACT = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52520234666_resume_diagnosis.json"
)
JOBS = ROOT / "results" / "product" / "orchestration" / (
    "CYCLE_52517403268_run_jobs.json"
)
_spec = importlib.util.spec_from_file_location("resume_snapshot_verify_52520234666", PROBE)
assert _spec and _spec.loader
rsv = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rsv
_spec.loader.exec_module(rsv)


def test_committed_chain_snapshot_recomputed_to_audit_step_failure_no_gate():
    jobs_doc = json.loads(JOBS.read_text(encoding="utf-8"))
    chain = rsv.classify_chain(jobs_doc)
    assert chain["run_id"] == 52517403268
    assert chain["conclusion"] == "failure"
    assert chain["team_conclusion"] == "success"
    assert chain["audit_conclusion"] == "failure"
    assert chain["audit_failed_steps"] == ["Independent audit"]
    assert chain["audit_skipped_steps"] == [
        "Enforce audit scope and read gate", "Persist audit snapshot"
    ]
    assert chain["integrate_conclusion"] == "skipped"
    assert chain["gate_file_present"] is False
    assert chain["audit_ref_present"] is False
    assert chain["exact_auditor_error_available"] is False
    assert chain["log_access"]["audit"] == "HTTP 403"
    assert chain["classification"] == "AUDIT_STEP_FAILURE_NO_GATE"


def test_ref_bootstrap_pin_verification_and_discrimination_control():
    # A fresh/partial workflow checkout does not carry the pinned historical
    # refs; restore them (ref metadata only, never the working tree) so a single
    # pytest command passes without a prior manual probe invocation.
    bootstrap = rsv.ensure_refs(allow_fetch=True)
    assert bootstrap["pin_ok"] is True
    report = rsv.ensure_refs(allow_fetch=False)
    assert report["pin_ok"] is True
    assert report["pin_mismatches"] == []
    for ref, sha in rsv.EXPECTED_PINNED_REFS.items():
        assert rsv.pinned_ref_ok(ref, sha) is True
        assert rsv.pinned_ref_ok(ref, "0" * 40) is False
        assert rsv.pinned_ref_ok("origin/main", sha) is False
    topo = rsv.diagnose_topology()
    assert topo["ref_bootstrap"]["pin_ok"] is True
    assert topo["prior_snapshot_is_control_only"] is True
    assert topo["refs"]["prior_team_snapshot"]["n_product_files"] == 0
    assert topo["refs"]["accepted_product"]["n_product_files"] > 300
    assert topo["head_descends_from_accepted_base"] is True
    assert topo["scope_clean"] is True
    assert topo["scope_violations"] == []
    assert "no lane deliverable" in topo["root_cause"]


def test_one_command_offline_auditor_rederivation_matches_committed_artifact(tmp_path):
    """The exact command an independent auditor can run with zero network."""
    scratch = tmp_path / "rederived_diagnosis.json"
    proc = subprocess.run(
        [sys.executable, str(PROBE), "--run-id", "52520234666", "--no-fetch",
         "--jobs-json", str(JOBS.relative_to(ROOT)), "--out", str(scratch)],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    recomputed = json.loads(scratch.read_text(encoding="utf-8"))
    committed = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    # Byte-identical apart from wall-clock timing / working-tree status fields
    # and HEAD-dependent topology fields: the historical diagnosis was generated
    # on HEAD 40078277 and committed in 0541a1ea, so current_head/main/root_cause
    # legitimately track the resumed tree while the chain/P0/slice/state verdicts
    # remain frozen. The exact full-tree re-derivation is pinned by
    # test_cycle_52523015346_resume.py against the current-run artifact.
    for doc in (recomputed, committed):
        doc.pop("elapsed_seconds", None)
        doc.pop("auditor_quota_reproduction", None)
        doc["runnable_slice"]["offline_slice"].pop("build_seconds", None)
        doc["pinned_sha256"].pop("state/product.json", None)
        topo = doc["topology"]
        topo.pop("working_tree_delta_paths", None)
        topo.pop("root_cause", None)
        for ref in ("current_head", "main"):
            topo["refs"].pop(ref, None)
    assert recomputed == committed
    assert recomputed["verdict"] == "AUDIT_READY_RESTORED_ACCEPTED_TREE"
    assert recomputed["not_an_audit_gate"] is True
    assert recomputed["chain_failure"]["classification"] == "AUDIT_STEP_FAILURE_NO_GATE"
    assert recomputed["topology"]["ref_bootstrap"]["pin_ok"] is True


def test_shipped_slice_and_fail_closed_posture():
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
    assert sl["offline_slice"]["geometry_preserved_by_enrich"] is True
    assert sl["page_contract"]["pass"] is True
    assert sl["detail_evidence_probe"]["pass"] is True
    state = json.loads((ROOT / "state" / "product.json").read_text(encoding="utf-8"))
    assert rsv.state_hygiene_ok(state) is True
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert not rsv.state_hygiene_ok(dict(state, **{key: True}))


def test_workflow_state_contract_passes():
    proc = subprocess.run(
        [sys.executable, "product/state_contract.py", "--check", "--direction-version", "68"],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
