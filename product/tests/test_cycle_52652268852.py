"""Cycle 52652268852: operational resume of snapshot 52650372176 + proximity box.

Run 52650372176 SUCCEEDED as a producer: its team job was green and persisted
the 10-file operational-resume delta (``6f15967e``), then its independent-audit
job FAILED at the ``Independent audit`` step (exit code 1; gate-reader and
audit-persist skipped; integrate skipped; no /audit ref, no gate).  The audit
job log fetched this cycle (logs endpoint HTTP 200) shows the pool selecting
``opencode/deepseek-v4.1-flash-free`` and the upstream answering
``Error: Free usage limit reached.`` followed by the wrapper's
``OpenCode failed without transient/auth signature (rc=1)`` — the same
MODEL_FREE_USAGE_LIMIT_REACHED class that killed the audit legs of 52615908720,
52635740205 and 52646926074.  Recurring control-plane class, recorded not
edited; no work quantum reached; both runs stay UNADJUDICATED.

This cycle preserves that snapshot and adds one FAST-MVP product delta on the
shipped clickable map: a query-conditioned PROXIMITY EXPLANATION box in the
decision detail panel (QUERY_MAP_MVP §7), adapted from the legacy 174k page's
nearest-neighbour/proximity UX but computed from the bundle itself — bundle
x/y for the neighbours, bundle local text for the shared terms, cached local
index, zero network, zero bundle mutation.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52652268852"
RESUMED_RUN_ID = "52650372176"
PREDECESSOR_RUN_ID = "52646926074"
RESUMED_SNAPSHOT_HEAD = "6f15967ef05d711015b4a308735f0ac5546ad4b5"
FREE_USAGE_CLASS = "MODEL_FREE_USAGE_LIMIT_REACHED"
DIAG_CLASS = "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
DIRECTION_VERSION = 68

STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_{RESUMED_RUN_ID}_team_step_raw.json"
STEP_DIAG = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_{RESUMED_RUN_ID}_audit_step_diagnosis.json"
RESUME_DIAG = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_resume_diagnosis.json"
LOG_EV = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json"
LOGS_DIR = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_logs"
LOG = LOGS_DIR / f"{RESUMED_RUN_ID}_audit.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
PROX_ARTIFACT = (ROOT / "results" / "product" / "proximity"
                 / f"CYCLE_{EXECUTING_RUN_ID}.json")
PROBE = ROOT / "product" / "proximity_probe.js"
VERIFY = ROOT / "product" / "verify_query_page.js"
QUERY_HTML = ROOT / "product" / "static" / "query.html"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
NODE = shutil.which("node")

STATE_BLOCK = f"cycle_{EXECUTING_RUN_ID}_operational_resume"
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{EXECUTING_RUN_ID}_GATE.json"
RESUMED_GATE = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED_RUN_ID}_GATE.json")

STATE_BLOCK_PATHS = (
    "product/proximity_probe.js",
    "product/static/query.html",
    "product/tests/test_cycle_52652268852.py",
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _node(args: list[str]) -> subprocess.CompletedProcess:
    assert NODE, "node is required for this cycle's probes"
    return subprocess.run([NODE, *args], cwd=str(ROOT), capture_output=True,
                          text=True, timeout=300, check=False)


# ------------------------------------------------- committed diagnosis inputs

def test_raw_snapshot_of_the_resumed_run_is_committed():
    snap = _load(RAW)
    assert snap["schema"] == "github-actions-run-jobs-snapshot/1"
    assert snap["run"]["id"] == int(RESUMED_RUN_ID)
    assert snap["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in snap["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    steps = {s["name"]: s["conclusion"] for s in jobs["audit"]["steps"]}
    assert steps["Independent audit"] == "failure"
    assert steps["Enforce audit scope and read gate"] == "skipped"
    assert steps["Persist audit snapshot"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    # no token material may be committed beside the snapshot
    text = RAW.read_text(encoding="utf-8")
    assert "ghp_" not in text and "github_pat_" not in text


def test_audit_step_diagnosis_names_the_observable_failure():
    d = _load(STEP_DIAG)
    assert d["classification"] == DIAG_CLASS
    assert d["run_conclusion"] == "failure"
    assert d["team"]["conclusion"] == "success"
    assert d["team"]["team_snapshot_persisted"] is True
    assert d["audit"]["failed_step"] == "Independent audit"
    assert d["audit"]["gate_file_written"] is False
    assert d["integrate"]["conclusion"] == "skipped"
    assert d["mechanism"]["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert d["mechanism"]["logs_endpoint_status"] == 200
    assert d["adjudication"]["product_defect"] is False
    assert d["adjudication"]["verdict_written"] is False
    assert d["adjudication"]["requires_product_repair"] is False


def test_audit_job_log_is_committed_and_classified_free_usage():
    assert LOG.is_file(), "the fetched audit job log must be committed"
    assert LOG.stat().st_size > 1000
    ev = _load(LOG_EV)
    assert ev["schema"] == "product-lane-cycle-log-evidence/1"
    assert ev["logs_endpoint_status"] == 200
    entry = ev["runs"][RESUMED_RUN_ID]
    assert entry["classification"] == FREE_USAGE_CLASS
    assert entry["log_kind"] == "independent_audit"
    assert entry["markers"]["free_usage_limit"] is True
    assert entry["markers"]["quantum_expired"] is False
    assert entry["markers"]["zero_delta_guard"] is False
    assert entry["exit_codes"] == [1]
    assert entry["model_pool"]["size"] == "4"
    assert entry["model_pool"]["selected"].startswith("opencode/")
    # the pool line and the free-quota sentence are in the committed bytes
    raw = LOG.read_text(encoding="utf-8", errors="replace")
    assert "LEX_MODEL_POOL" in raw
    assert "Free usage limit reached" in raw
    assert "failed without transient/auth signature (rc=1)" in raw


def test_resume_diagnosis_proves_the_preserved_delta():
    d = _load(RESUME_DIAG)
    assert d["run_id"] == RESUMED_RUN_ID
    assert d["orchestration"]["classification"] == DIAG_CLASS
    delta = d["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == RESUMED_SNAPSHOT_HEAD
    assert delta["changed_files"] > 0
    assert any(p.startswith("product/") for p in delta["changed_paths_sample"])
    assert d["adjudication"]["status"] == "UNADJUDICATED"
    assert d["adjudication"]["accepted"] is False
    assert d["adjudication"]["audit"]["audit_ref_present"] is False
    assert d["adjudication"]["audit"]["gate_file_present"] is False
    assert d["adjudication"]["accept"]["accept_commit"] is None


# ------------------------------------------- the cycle's runnable product delta

def test_query_html_ships_the_proximity_explanation():
    html = QUERY_HTML.read_text(encoding="utf-8")
    assert "Pourquoi ici" in html
    assert 'id="proximityBox"' in html
    assert "function proximityBlock" in html
    assert "function nearestNeighbors" in html
    assert "function sharedTerms" in html
    # display-only: the box must state that it is not a legal qualification
    # and that it makes no network request
    assert "pas une qualification juridique" in html
    assert "aucune requête réseau" in html


def test_proximity_probe_artifact_is_all_green():
    art = _load(PROX_ARTIFACT)
    assert art["probe"] == "proximity_probe/1"
    assert art["bundle"].endswith("CYCLE_fixture_bundle.json")
    assert art["failed_invariants"] == [], art["failed_invariants"]
    assert art["invariants"] and all(v is True for v in art["invariants"].values())
    st = art["states"]
    assert st["fetch_calls"] == 0, "the box must never fetch"
    assert st["mutation"]["decisions_unchanged"] is True
    assert st["mutation"]["geometry_unchanged"] is True
    assert len(st["neighbor_ids"]) == 6
    assert len(st["distances"]) == 6
    assert st["shared_term_rows"] >= 1
    assert st["shared_term_rows"] + st["honest_empty_rows"] == 6
    # measured, engineering-budget numbers only
    assert isinstance(st["first_open_ms"], int) and st["first_open_ms"] >= 0
    assert isinstance(st["cached_reopen_ms"], int) and st["cached_reopen_ms"] >= 0


def test_proximity_probe_reproduces_on_a_fresh_run():
    if not NODE:
        pytest.skip("node unavailable")
    proc = _node([str(PROBE), str(FIXTURE), "--out",
                  "/tmp/opencode/proximity_probe_rerun.json"])
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    rerun = _load(Path("/tmp/opencode/proximity_probe_rerun.json"))
    committed = _load(PROX_ARTIFACT)
    assert rerun["failed_invariants"] == []
    # the deterministic parts must match the committed artifact byte for byte
    for key in ("invariants", "neighbor_ids", "distances",
                "shared_term_rows", "honest_empty_rows", "hop_target"):
        assert rerun["states"].get(key, rerun["invariants"].get(key)) == \
            committed["states"].get(key, committed["invariants"].get(key)), key


def test_page_contract_still_passes_with_the_new_box():
    if not NODE:
        pytest.skip("node unavailable")
    proc = _node([str(VERIFY), str(FIXTURE)])
    assert proc.returncode == 0, proc.stdout[-3000:]
    assert "PASS" in proc.stdout
    assert "FAIL" not in proc.stdout.split("PASS")[0]


# ------------------------------------------------- preserved prior deliverables

def test_prior_answer_citation_deliverable_still_verifies():
    if not NODE:
        pytest.skip("node unavailable")
    probe = ROOT / "product" / "answer_citation_probe.js"
    target = (ROOT / "results" / "product" / "gate_packet" / "38839347028"
              / "questions" / "de-kapitalverletzung.bundle.json")
    assert probe.is_file() and target.is_file()
    proc = _node([str(probe), str(target)])
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-1000:]
    out = json.loads(proc.stdout)
    assert out["bundle_mutated"] is False
    assert out["network_calls"] == 0
    assert out["cited_filter_matches"] is True


def test_resumed_cycle_tests_stay_green():
    if not NODE:
        pytest.skip("node unavailable")
    for name in ("test_cycle_52650372176.py", "test_cycle_52646926074.py"):
        proc = subprocess.run(
            [sys.executable, "-m", "pytest",
             str(ROOT / "product" / "tests" / name), "-q", "--maxfail=1"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=900,
            check=False)
        assert proc.returncode == 0, f"{name}: {proc.stdout[-3000:]}"


# ------------------------------------------------------------- state and scope

def test_state_block_records_this_cycle():
    state = _load(STATE)
    assert state["direction_version"] == DIRECTION_VERSION
    # Later operational resumes legitimately advance current_cycle_run_id past
    # this cycle; the pointer must remain an int and never move backwards.
    assert isinstance(state["current_cycle_run_id"], int)
    assert state["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    block = state[STATE_BLOCK]
    assert block["resumed_run"] == RESUMED_RUN_ID
    assert FREE_USAGE_CLASS in json.dumps(block)
    assert DIAG_CLASS in json.dumps(block)
    assert block["mode"].startswith("OPERATIONAL RESUME")
    blob = (json.dumps(block) + " " + str(state.get("next_recommendation", ""))).lower()
    assert "proximity" in blob
    assert "proximity explanation" in blob or "proximity box" in blob
    # fail-closed posture is never relaxed by a resume cycle
    assert state["continue_recommended"] is True
    assert state["human_gate_ready"] is False
    assert state["machine_gate_ready"] is False
    assert state["packet_admitted"] is False
    assert state["ready_for_owner_session"] is False
    assert state["owner_decision_required"] is False


def test_accepted_pointer_unchanged_and_no_gate_minted():
    state = _load(STATE)
    assert state["accepted_run_id"] == "CYCLE_40284658455"
    assert state["accepted_commit"].startswith("7be4480e")
    assert not GATE.is_file(), "the producer must never mint a gate"
    assert not RESUMED_GATE.is_file()
    audit_dir = ROOT / "results" / "audit" / "product"
    assert not any(audit_dir.glob(f"CYCLE_{EXECUTING_RUN_ID}*"))


def test_report_of_record_exists_and_states_the_diagnosis():
    text = REPORT.read_text(encoding="utf-8")
    assert f"CYCLE_{EXECUTING_RUN_ID}" in text
    assert RESUMED_RUN_ID in text
    assert FREE_USAGE_CLASS in text
    assert DIAG_CLASS in text
    assert RESUMED_SNAPSHOT_HEAD[:8] in text
    assert "UNADJUDICATED" in text
    assert "Pourquoi ici" in text
    assert "human_gate_ready" in text


def test_state_contract_still_holds():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "product" / "state_contract.py"), "--check",
         "--direction-version", str(DIRECTION_VERSION), "--json"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=300, check=False)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]


# ------------------------------------------------------- audit-readiness dossier

def test_audit_readiness_dossier_is_committed_and_passing():
    if not DOSSIER.is_file():
        pytest.skip("dossier is generated later in this same cycle "
                    "(bootstrap window); strict pins activate once committed")
    rec = _load(DOSSIER)
    assert rec["run_id"] == EXECUTING_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["profile"] == RESUMED_RUN_ID
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["skipped_checks"] == []
    assert rec["overall_status"] == "PASS"
    assert rec["direction_version"] == DIRECTION_VERSION
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["frozen_bar_scored"] is False
    statuses = {c["id"]: c["status"] for c in rec["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "cycle_test",
                "progressive_smoke", "mvp_core_tests", "audit_namespace"):
        assert statuses.get(cid) == "PASS", (cid, statuses.get(cid))
