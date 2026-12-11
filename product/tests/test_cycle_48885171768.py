"""Operational resume 48885171768 of snapshot 48875081003: audit-readiness.

Run 48875081003 committed a real 7-file delta (keyboard navigation on the query
map, team ref 231ee98f) but produced no audit gate and no accept commit.  This
resume preserves that work, re-verifies it, and makes the snapshot audit-ready.

The test locks the claims this cycle publishes, fail-closed:

* the resume diagnosis classifies the orchestration outcome as
  ``RAW_SNAPSHOT_UNAVAILABLE`` with the mechanism UNOBSERVED (no run/jobs
  snapshot or logs were reachable) and asserts NO cause;
* the durable delta is read from git refs: 7 changed files between the
  predecessor b8190ef9 and the snapshot 231ee98f, matching the diagnosis;
* no auditor gate exists for the resumed run and no accept commit exists for
  it (origin/lab/product was at b8190ef9 when the resume started);
* the audit-readiness instrument now resolves this lineage (it failed closed
  before this cycle) and its unobserved summary follows the measured delta
  classification instead of always claiming a zero delta;
* the keyboard-navigation deliverable still reproduces from the committed
  probe artifact and the shipped page;
* state attribution names this executing run, posture stays fail-closed, and
  the accepted pointer still satisfies both halves of requirement 4.

Cheap by design: git plumbing plus JSON reads; no pipeline import, no network.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "48885171768"
RESUMED_RUN_ID = "48875081003"
PREDECESSOR_RUN_ID = "48791442480"
SNAPSHOT_HEAD = "231ee98fb67d685e445ffa7c8ffa2ff6dfba03f9"
PREDECESSOR_HEAD = "b8190ef9d6fa76645ffdac62c8b0eecb6ea6fd50"

STATE = ROOT / "state" / "product.json"
DIAG = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json")
PROBE_ARTIFACT = ROOT / "results" / "product" / "keyboard_nav" / (
    f"CYCLE_{RESUMED_RUN_ID}.json")
PAGE = ROOT / "product" / "static" / "query.html"
KEYBOARD_TEST = ROOT / "product" / "tests" / "test_keyboard_map_navigation.py"
DOSSIER = ROOT / "results" / "product" / "audit_readiness" / (
    f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def test_resume_diagnosis_asserts_no_unobserved_cause():
    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert diag["raw_snapshot"] is None
    orch = diag["orchestration"]
    assert orch["classification"] == "RAW_SNAPSHOT_UNAVAILABLE"
    assert orch["mechanism_unobserved"] is True
    assert "mechanism" not in orch, "an unobserved run must not assert a cause"
    assert orch["raw_snapshot"] is None
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["accept"]["accept_commit"] is None


def test_durable_delta_agrees_with_git_refs():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    # The snapshot must be in this branch's history (the resume starts from
    # it); comparing to HEAD would rot as soon as the resume commits.
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", SNAPSHOT_HEAD, "HEAD"],
        cwd=str(ROOT)).returncode == 0
    assert _git("rev-parse", f"{SNAPSHOT_HEAD}^") == PREDECESSOR_HEAD
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    changed = _git("diff", "--name-only",
                   f"{PREDECESSOR_HEAD}..{SNAPSHOT_HEAD}").splitlines()
    assert delta["changed_files"] == len(changed) == 7
    assert sorted(delta["changed_paths_sample"]) == sorted(changed)
    # The resumed delta never touched frozen rules.
    frozen = _git("diff", "--name-only",
                  f"{PREDECESSOR_HEAD}..{SNAPSHOT_HEAD}", "--",
                  "product/frozen")
    assert frozen == "", frozen


def test_no_auditor_gate_or_accept_commit_for_the_resumed_run():
    assert not (ROOT / "results" / "audit" / "product" /
                f"CYCLE_{RESUMED_RUN_ID}_GATE.json").exists()
    assert not (ROOT / "reports" / "audit" / "product" /
                f"CYCLE_{RESUMED_RUN_ID}.md").exists()
    log = _git("log", "--all", "--oneline",
               f"--grep=^accept product cycle {RESUMED_RUN_ID}$")
    assert log == "", log
    # The executing run may only carry a gate once an independent audit has
    # really passed; a producer-minted file would be a scope violation.
    executing_gate = (ROOT / "results" / "audit" / "product" /
                      f"CYCLE_{EXECUTING_RUN_ID}_GATE.json")
    if executing_gate.exists():
        gate = _load(executing_gate)
        assert gate["gate"] == "PASS"
        assert gate["safe_to_integrate"] is True


def test_audit_readiness_profile_resolves_and_reports_the_committed_delta():
    from product import audit_readiness
    # Before this cycle select_profile failed closed for this lineage.
    prof = audit_readiness.select_profile(EXECUTING_RUN_ID)
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["mechanism_kind"] == "unobserved"
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 7
    audit_readiness.PROFILE.clear()
    audit_readiness.PROFILE.update(prof)
    check = audit_readiness.check_resumed_diagnosis()
    assert check["status"] == "PASS", check["detail"]
    # The unobserved summary must not claim a zero delta when the refs show a
    # committed one (requirement 33: no false attribution).
    assert "committed durable delta" in check["title"], check["title"]
    assert "zero durable delta" not in check["title"], check["title"]
    # The dossier is the output of the same instrument; when it exists it must
    # name this run and this resumed snapshot (never another run's claims).
    if DOSSIER.is_file():
        dossier = _load(DOSSIER)
        assert dossier["run_id"] == EXECUTING_RUN_ID
        assert dossier["resumed_run_id"] == RESUMED_RUN_ID
        assert dossier["overall_status"] in ("PASS", "PARTIAL")


def test_keyboard_deliverable_is_preserved():
    art = _load(PROBE_ARTIFACT)
    assert art["run_id"] == RESUMED_RUN_ID
    assert art["all_invariants"] is True
    assert all(art["invariants"].values())
    assert KEYBOARD_TEST.is_file()
    html = PAGE.read_text(encoding="utf-8")
    assert 'tabindex="0"' in html
    assert 'role="application"' in html
    assert 'id="kbdStatus"' in html and 'aria-live="polite"' in html
    assert 'cv.addEventListener("keydown",e=>{' in html


def test_state_attributes_the_executing_run_and_stays_fail_closed():
    st = _load(STATE)
    blk = st[f"cycle_{EXECUTING_RUN_ID}_operational_resume"]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["snapshot_run_id"] == int(RESUMED_RUN_ID)
    assert blk["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["snapshot"]["team_ref_head"] == SNAPSHOT_HEAD
    assert blk["snapshot"]["audit_ref_present"] is False
    assert blk["orchestration_failure_of_record"]["mechanism_unobserved"] is True
    # current_cycle_run_id advances with later runs; it must never go back.
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert "KEYBOARD" in hist[RESUMED_RUN_ID]["status"]
    assert "OPERATIONAL_RESUME" in hist[EXECUTING_RUN_ID]["status"]
    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
        ("direction_version", 68),
    ):
        assert st[key] == expected, (key, st[key])


def test_accepted_pointer_still_satisfies_both_halves():
    st = _load(STATE)
    acc_run = str(st["accepted_run_id"]).replace("CYCLE_", "")
    gate_path = ROOT / "results" / "audit" / "product" / (
        f"CYCLE_{acc_run}_GATE.json")
    assert gate_path.is_file(), gate_path
    gate = _load(gate_path)
    assert gate["gate"] == "PASS" and gate["safe_to_integrate"] is True
    assert subprocess.run(
        ["git", "merge-base", "--is-ancestor", st["accepted_commit"], "HEAD"],
        cwd=str(ROOT)).returncode == 0
