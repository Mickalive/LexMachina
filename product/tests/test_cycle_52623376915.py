"""Re-derivation test for product cycle 52623376915 (operational resume).

The cycle's claims are re-checked from the committed bytes only:

* the public run/jobs/annotations snapshot of run 52621264154 and the machine
  resume diagnosis derived from it;
* the local reproduction record of the failing audit invocation (log hash,
  zero audit-namespace writes, external-timeout rc wording);
* the new ``observed_annotation`` mechanism kind and its profile wiring in
  the audit-readiness dossier;
* the systemic facts (zero ``cycle/core/**/audit`` refs, no accept commit
  since ``7be4480e``) that make the resumed run UNADJUDICATED.
"""

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ORCH = REPO / "results/product/orchestration"
RAW = ORCH / "CYCLE_52621264154_team_step_raw.json"
DIAG = ORCH / "CYCLE_52621264154_resume_diagnosis.json"
REPRO_LOG = ORCH / "CYCLE_52621264154_audit_invocation_repro.log"
REPRO = ORCH / "CYCLE_52621264154_audit_invocation_repro.json"
SMOKE = (REPO / "results/product/progressive_smoke"
         / "CYCLE_52623376915_progressive_smoke.json")


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def test_raw_snapshot_observes_audit_step_failure():
    raw = _load(RAW)
    assert raw["schema"] == "product-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403  # admin-only; no log line exists
    run = raw["run"]
    assert run["id"] == 52621264154
    assert run["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"]["conclusion"] == "failure"
    # the observed step duration (22:02:24Z -> 22:02:41Z)
    assert steps["Independent audit"]["started_at"].endswith("22:02:24Z")
    assert steps["Independent audit"]["completed_at"].endswith("22:02:41Z")
    assert steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert steps["Persist audit snapshot"]["conclusion"] == "skipped"
    # the only annotation is the bare exit code: no scope guard, no quantum
    audit_id = str(jobs["audit"]["id"])
    messages = [a.get("message", "") for a in raw["annotations"][audit_id]]
    assert messages == ["Process completed with exit code 1."]


def test_resume_diagnosis_classification_and_delta():
    d = _load(DIAG)
    assert d["run_id"] == "52621264154"
    assert d["predecessor_run_id"] == "52615908720"
    orch = d["orchestration"]
    assert orch["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert orch["audit"]["failed_step"] == "Independent audit"
    assert orch["audit"]["independent_audit_step_seconds"] == 17.0
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["audit"]["persist_step"] == "skipped"
    assert orch["team"]["conclusion"] == "success"
    # no provider/auth/timeout/quantum mechanism is claimed
    assert orch["mechanism"]["status"] == "UNOBSERVED"
    assert orch["mechanism"]["exit_code"] == 1
    delta = d["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"].startswith("748d1979")
    assert delta["changed_files"] == 3
    allowed = ("product/", "tests/product/", "results/product/",
               "reports/product/", "state/product.json", "data/product/")
    for p in delta["changed_paths_sample"]:
        assert p.startswith(allowed), p
    adj = d["adjudication"]
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_no_gate_or_audit_namespace_write():
    # this cycle must never mint a gate or write the auditor namespace
    assert not (REPO / "results/audit/product/CYCLE_52623376915_GATE.json").exists()
    assert not (REPO / "reports/audit/product/CYCLE_52623376915.md").exists()


def test_audit_invocation_repro_record():
    repro = _load(REPRO)
    assert repro["schema"] == "product-audit-invocation-repro/1"
    assert repro["target_run_id"] == "52621264154"
    failure = repro["target_failure_of_record"]
    assert failure["failed_step"] == "Independent audit"
    assert failure["exit_code"] == 1
    assert failure["logs_endpoint_status"] == 403
    rep = repro["reproduction"]
    # the committed wrapper/agent path is runnable and did real work
    assert rep["observed_agent_banner_present"] is True
    assert rep["observed_model_line_present"] is True
    assert rep["gate_files_written"] == 0
    assert rep["audit_namespace_writes"] == 0
    # rc 143 is the external timeout's own signal, not a CI signature
    assert "external timeout" in rep["termination"]
    # the committed log matches its recorded hash
    raw = REPRO_LOG.read_bytes()
    assert rep["log_sha256"] == hashlib.sha256(raw).hexdigest()
    assert rep["log_lines"] == len(raw.decode("utf-8", "replace").splitlines())
    # explicit claim ceiling: it does not classify the CI failure
    assert any("does NOT reproduce" in c for c in repro["what_this_does_not_prove"])


def test_observed_annotation_mechanism_kind_is_wired():
    from product import audit_readiness as ar
    kind = ar.PROFILES["52623376915"]["mechanism_kind"]
    assert kind == "observed_annotation"
    assert ar.PROFILES["52623376915"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert ar.PROFILES["52623376915"]["state_block"] == (
        "cycle_52623376915_operational_resume")
    # the branch exists and is reachable
    import inspect
    src = inspect.getsource(ar.check_resumed_diagnosis)
    assert 'mechanism_kind == "observed_annotation"' in src


def test_vertical_slice_smoke_record_is_pass():
    smoke = _load(SMOKE)
    assert smoke["schema"] == "product-progressive-smoke/1"
    assert smoke["run_id"] == "52623376915"
    assert smoke["verdict"] == "PASS"
    assert smoke["checks_passed"] == smoke["checks_total"]
    assert smoke["failures"] == []
    assert smoke["budgets"]["server_boot_lt_60s"] is True
    assert smoke["budgets"]["start_lt_120s"] is True
    assert smoke["claim_ceiling"]  # no latency claim beyond the local budget
