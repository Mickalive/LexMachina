"""Cycle 50112742427 — operational resume of snapshot 50096781094.

What this cycle actually did, pinned here so the independent auditor does not
have to re-derive it:

1. Diagnosed, from fresh public run/jobs data captured under this run id, why
   snapshot 50096781094 stopped before a gate: the independent-audit agent hit
   ``LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2513`` (exit 78) after 2705 s,
   the FIFTH consecutive audit work-quantum expiry in this lane; no gate file,
   no audit ref, UNADJUDICATED.
2. Fixed the validation defect this resume found in the product's own
   one-command dossier: on a fresh runner ``product/audit_readiness.py``
   reported ``overall_status=FAIL / runtime_preflight`` and exited 1 even
   though its bootstrap had succeeded, because the user-site directory does not
   exist at interpreter start so ``site.py`` never puts it on ``sys.path``.
   ``query_env.refresh_user_site()`` re-syncs it and the check now also probes
   in a fresh interpreter (the environment the auditor's commands run in).
3. Published per-check wall times and a dossier budget block, because the
   binding orchestration failure is the auditor's 2700 s quantum.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN_ID = "50112742427"
SNAPSHOT = "50096781094"
ORCH = ROOT / "results" / "product" / "orchestration"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN_ID}_audit_readiness.json")
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN_ID}.md"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --- 1. the orchestration diagnosis, captured under this run id ------------

def test_fresh_diagnosis_of_snapshot_50096781094_is_committed():
    raw = ORCH / f"CYCLE_{SNAPSHOT}_run_jobs_raw.json"
    step = ORCH / f"CYCLE_{SNAPSHOT}_audit_step_diagnosis.json"
    diag = ORCH / f"CYCLE_{SNAPSHOT}_resume_diagnosis.json"
    for path in (raw, step, diag):
        assert path.is_file(), f"missing diagnosis artifact {path}"
    assert _load(raw)["capture"]["captured_by"] == (
        f"operational resume run {RUN_ID}")
    assert _load(step)["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert _load(diag)["run_id"] == SNAPSHOT
    assert _load(diag)["predecessor_run_id"] == "50082822654"


def test_the_fifth_consecutive_audit_quantum_expiry_is_what_is_recorded():
    orch = _load(ORCH / f"CYCLE_{SNAPSHOT}_resume_diagnosis.json")["orchestration"]
    observed = orch["observed_failure"]
    assert observed["job"] == "audit"
    assert observed["quantum_expired"] is True
    assert observed["quantum_seconds"] == 2700
    assert observed["exit_code"] == 78
    assert any("pid=2513" in m for m in observed["messages"])
    assert orch["audit"]["gate_file_written"] is False
    assert orch["audit"]["gate_step"] == "skipped"
    assert orch["team"]["conclusion"] == "success"
    # No cause beyond the public annotations may be asserted.
    assert orch["mechanism"]["logs_available"] is False
    assert orch["mechanism"]["logs_endpoint_status"] == 403
    diag = _load(ORCH / f"CYCLE_{SNAPSHOT}_resume_diagnosis.json")
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert diag["durable_delta"]["changed_files"] == 9


# --- 2. the fresh-runner runtime-preflight defect and its fix --------------

def test_refresh_user_site_adds_the_user_site_without_touching_sys_path():
    from product import query_env
    before = list(sys.path)
    result = query_env.refresh_user_site()
    assert {"enabled", "user_site", "existed", "already_on_sys_path",
            "added", "ok", "reason"} <= set(result)
    assert result["ok"] is True
    assert result["reason"] == query_env.REFRESH_REASON
    # Re-syncing may only add; it never removes or reorders what was importable.
    assert sys.path[:len(before)] == before


def test_the_fresh_runner_sys_path_gap_is_reproducible_and_repaired():
    """Reproduce the observed defect with no network and no install.

    A user-site directory that does not exist when the interpreter starts is
    NOT on ``sys.path``; creating it afterwards does not change that for the
    running process.  ``refresh_user_site()`` is the repair.
    """
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        user_base = str(Path(tmp) / "ub")
        env = dict(os.environ, PYTHONUSERBASE=user_base,
                   PYTHONPATH=str(ROOT))
        probe = (
            "import json, os, site, sys;"
            "from product import query_env;"
            # the bootstrap's install lands here; the directory did not exist
            # at interpreter start, which is why site.py skipped it
            "os.makedirs(site.getusersitepackages(), exist_ok=True);"
            "print(json.dumps({'gap': site.getusersitepackages() not in sys.path,"
            " 'refresh': query_env.refresh_user_site(),"
            " 'after': site.getusersitepackages() in sys.path}))"
        )
        out = subprocess.run([sys.executable, "-c", probe], env=env,
                             capture_output=True, text=True, timeout=120,
                             check=True)
        state = json.loads(out.stdout.strip().splitlines()[-1])
        # The gap exists on a fresh runner (this is what made the dossier
        # report a phantom missing dependency) ...
        assert state["gap"] is True
        # ... and the re-sync closes it in the running process.
        assert state["refresh"]["user_site"].startswith(user_base)
        assert state["refresh"]["existed"] is True
        assert state["refresh"]["added"] is True
        assert state["after"] is True


def test_fresh_process_probe_is_the_decisive_dossier_signal():
    from product.audit_readiness import _fresh_process_probe
    result = _fresh_process_probe()
    assert {"ok", "probe", "seconds", "timed_out"} <= set(result)
    assert result["timed_out"] is False
    # The probe runs a NEW interpreter, which is what pytest and the auditor's
    # own commands see; it must report the pinned runtime when one is present.
    if result["ok"]:
        assert result["probe"]["pytest"] is not None
        assert "numpy" not in result["probe"]["missing"]


# --- 3. the dossier this cycle publishes -----------------------------------

def test_dossier_targets_this_run_and_the_snapshot_with_a_wall_clock_budget():
    assert DOSSIER.is_file(), "the cycle's dossier must be committed"
    dossier = _load(DOSSIER)
    assert dossier["schema"] == "product-audit-readiness/1"
    assert dossier["run_id"] == RUN_ID
    assert dossier["resumed_run_id"] == SNAPSHOT
    assert dossier["resumed_run"]["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert dossier["resumed_run"]["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert dossier["resumed_run"]["adjudication"] == "UNADJUDICATED"
    # Not the overall verdict: the dossier GENERATOR runs this test, so
    # asserting PASS here would be circular (same rule as cycle 50096781094).
    budget = dossier["budget"]
    assert budget["audit_work_quantum_seconds"] == 2700
    assert budget["dossier_wall_seconds"] > 0
    assert budget["budget_ok"] == (budget["dossier_wall_seconds"] < 900)
    per_check = budget["per_check_wall_seconds"]
    assert set(per_check) == {c["id"] for c in dossier["checks"]}
    for check in dossier["checks"]:
        if check["status"] != "SKIP":
            assert isinstance(check.get("wall_seconds"), float)
    pre = next(c for c in dossier["checks"] if c["id"] == "runtime_preflight")
    assert pre["detail"]["fresh_process_probe"]["ok"] is True
    assert REPORT.is_file()


def test_state_pointer_and_fail_closed_posture_for_this_run():
    state = _load(ROOT / "state" / "product.json")
    assert state["current_cycle_run_id"] == int(RUN_ID)
    assert state["direction_version"] == 68
    assert state["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                 "ready_for_owner_session"):
        assert state[flag] is False, f"{flag} must stay fail-closed"
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    block = state[f"cycle_{RUN_ID}_operational_resume"]
    assert block["resumed_snapshot_run_id"] == SNAPSHOT
    assert block["mechanism"] == "OBSERVED_QUANTUM_EXPIRED"
    assert block["runtime_preflight_defect"]["reproduced"] is True
    assert block["runtime_preflight_defect"]["fixed"] is True
    assert any(h["run_id"] == int(RUN_ID) for h in state["run_history"])


def test_no_gate_was_minted_in_the_producer_namespace():
    gate = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN_ID}_GATE.json"
    assert not gate.exists(), "the producer must never mint an audit gate"
