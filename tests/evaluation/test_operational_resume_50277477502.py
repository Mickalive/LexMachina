"""Contract tests for the operational resume of snapshot run 50269852695.

Run 50277477502 resumes the persisted producer snapshot of run 50269852695
(team ref 8be1a30fd7e88d41e7ee4659f83c8b73272e28f0).  That snapshot was
published by the always-run 'Persist team snapshot' step after a team job that
FAILED at step 6 'Run lane cycle' with exit code 78
(LEX_WORK_QUANTUM_EXPIRED seconds=2700) AFTER its deliverable was already
complete, so 'Validate active MVP producer state' and 'Enforce lane write
scope' were SKIPPED and audit + integrate never ran: no gate exists and the run
can never be promoted.

This cycle performs operational resume only.  Every assertion below reads
committed bytes or the bytes this run captured; nothing is asserted from
memory or from a narrative.

Two properties make these cases executable BOTH before and after this run's own
additive state pass, so a single file can be re-executed at any point of the
cycle:

* state assertions are CHAIN assertions (each state pass's ``after`` hash is
  the next pass's ``before`` hash, and the latest ``after`` is the current twin
  hash) rather than point hashes of one frozen state file;
* predecessor assertions are read from this run's FREEZE record, whose own
  bytes are pinned by one hard constant below.  Editing the freeze after
  execution would break that constant, which is exactly the property being
  tested.

No pytest import: executable under evaluation/no_pytest_runner.py (pytest
absent in the producer image) and under pytest where available.
"""
from __future__ import annotations

import glob
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RUN = "50277477502"
RESUMED = "50269852695"
PREV_RESUMED = "50262386568"
SNAPSHOT_HEAD = "8be1a30fd7e88d41e7ee4659f83c8b73272e28f0"

FREEZE = ROOT / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
HYPOTHESIS = ROOT / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
CORRECTION = ROOT / (
    f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_PIN_CORRECTION_1.json")

# The one hard pin in this file: the freeze record must keep the exact bytes it
# had when it was committed BEFORE any claim-bearing execution of this run.
FREEZE_SHA256 = (
    "1732fc433caeac4b36c01aebf5d1ec08feb68bac221a999a36ce7336693b004e")

RUN_DIR = ROOT / f"results/evaluation/operational_resume_{RESUMED}"
ORCH = ROOT / "results/evaluation/orchestration"
STATE = ROOT / "state/evaluation.json"
TWIN = ROOT / "evaluation/state/evaluation.json"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _j(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _freeze() -> dict:
    return _j(FREEZE)


# --------------------------------------------------------------------------- #
# freeze-first integrity
# --------------------------------------------------------------------------- #
def test_freeze_record_bytes_unchanged_since_freeze_first_commit():
    """The freeze committed before execution still has exactly those bytes."""
    assert FREEZE.exists(), "freeze record missing"
    got = _sha(FREEZE)
    assert got == FREEZE_SHA256, (
        f"freeze record changed after execution: {got} != {FREEZE_SHA256}")


def test_hypothesis_sha_matches_the_one_recorded_in_the_freeze():
    frz = _freeze()
    want = frz["hypothesis"]["sha256"]
    got = _sha(ROOT / frz["hypothesis"]["path"])
    assert got == want, f"hypothesis drifted: {got} != {want}"


def test_freeze_was_written_with_no_verdict_and_declares_pre_execution():
    frz = _freeze()
    assert frz["verdict"] is None, "freeze must not carry a pre-made verdict"
    assert "BEFORE any claim-bearing execution" in frz["declaration"]
    assert frz["snapshot_head"] == SNAPSHOT_HEAD
    assert frz["resumed_snapshot_run_id"] == RESUMED
    assert len(frz["freeze_barriers"]) >= 5
    assert frz["hypothesis"]["path"].endswith(f"OPERATIONAL_RESUME_{RUN}"
                                              "_HYPOTHESIS_V1.json")


def test_freeze_pin_correction_is_additive_and_disclosed():
    """One pin had a wrong PATH label with the right sha; it is corrected in
    an additive record, never by editing the committed freeze."""
    assert CORRECTION.exists(), "correction record missing"
    c = _j(CORRECTION)
    d = c["defect"]
    assert d["class"] == "FREEZE_PIN_PATH_TYPO"
    assert d["substantive_impact"] == "NONE"
    assert d["sha256_equal"] is True
    assert not (ROOT / d["recorded_path"]).exists()
    assert (ROOT / d["corrected_path"]).exists()
    assert _sha(ROOT / d["corrected_path"]) == d["sha256_recorded_in_freeze"]
    assert c["freeze_record_integrity"]["edited_by_this_correction"] is False
    assert _sha(FREEZE) == FREEZE_SHA256


# --------------------------------------------------------------------------- #
# snapshot verification (the claim this run exists to establish)
# --------------------------------------------------------------------------- #
def test_snapshot_verification_is_auditead_with_all_pins():
    rec = _j(RUN_DIR / f"verification_{RUN}.json")
    assert rec["verdict"] == "SNAPSHOT_50269852695_VERIFIED_AUDIT_READY"
    assert rec["n_pins_ok"] == rec["n_pins"]
    assert rec["n_pins"] >= 27
    assert rec["state_twins_byte_identical"] is True
    assert rec["state_twins_match_freeze_pins"] is True
    assert rec["evidence_refs"]["duplicates"] == 0
    assert rec["evidence_refs"]["n_unresolved"] == 0
    assert rec["snapshot_head_is_ancestor_of_current_head"] is True
    assert rec["snapshot_head_matches_origin_team_ref"] is True
    assert rec["accepted_run_id_changed"] is False
    assert rec["serve_verdict_issued"] is False
    assert rec["bars_moved"] == [] and rec["frozen_edits"] == []


def test_freeze_pin_correction_is_applied_visibly_in_the_verification():
    rec = _j(RUN_DIR / f"verification_{RUN}.json")
    fpc = rec["freeze_pin_corrections"]
    assert fpc["freeze_record_edited"] is False
    assert fpc["n_checks_with_correction_applied"] == 1
    assert fpc["predecessor_artifacts_all_byte_exact_with_corrections"] is True
    assert fpc["freeze_record_sha256_recomputed"] == FREEZE_SHA256
    touched = [c for c in rec["pin_checks"] if c["correction_applied"]]
    assert len(touched) == 1
    assert touched[0]["expected"] == touched[0]["observed"]
    assert touched[0]["path_recorded_in_freeze"] != touched[0]["path_evaluated"]


def test_the_uncorrected_verification_negative_result_is_preserved():
    """26/27 with SNAPSHOT_VERIFICATION_FAILED stays on disk byte-exact."""
    p = RUN_DIR / f"verification_{RUN}_V1_26of27_FREEZE_PATH_TYPO.json"
    assert p.exists(), "the first, uncorrected verification was deleted"
    v1 = _j(p)
    assert v1["verdict"] == "SNAPSHOT_VERIFICATION_FAILED"
    assert v1["n_pins_ok"] == 26 and v1["n_pins"] == 27
    bad = [c for c in v1["pin_checks"] if not c["ok"]]
    assert len(bad) == 1 and bad[0]["name"] == "prior_diagnosis"
    assert bad[0]["observed"] is None


# --------------------------------------------------------------------------- #
# orchestration diagnosis
# --------------------------------------------------------------------------- #
def test_diagnosis_root_cause_is_rc78_after_the_deliverable_completed():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    f = d["failure_under_diagnosis"]
    assert f["run_id"] == RESUMED
    assert f["run_conclusion"] == "failure"
    assert f["team_job"]["conclusion"] == "failure"
    assert f["failing_step"] == "Run lane cycle"
    assert f["failing_step_conclusion"] == "failure"
    assert f["failing_exit_code"] == 78
    assert "LEX_WORK_QUANTUM_EXPIRED seconds=2700" in f["failing_signature"]
    assert f["team_skipped_steps"] == ["Validate active MVP producer state",
                                       "Enforce lane write scope"]
    assert f["persist_step_conclusion"] == "success"
    assert f["audit_skipped"] is True
    assert f["integrate_conclusion"] == "skipped"
    assert f["gate_file_exists"] is False
    assert f["accept_commit_exists"] is False
    assert "orchestration stop" in f["not_a_verdict"]


def test_every_completion_signal_precedes_the_terminal_quantum():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    c = d["deliverable_completed_before_the_stop"]
    assert c["last_contract_test"]["record_verdict"] == "SHIM_PASS"
    assert c["last_contract_test"]["n_passed"] == 12
    assert c["last_contract_test"]["n_failed"] == 0
    assert c["last_nested_evidence_refs"]["record_verdict"] == "ALL_RESOLVE"
    assert c["freeze_pin_sweep"]["expected"] == "pins ok 15 bad 0"
    sig = d["log_signature"]
    assert sig["credential_clean"] is True
    # the binding anchors are the LAST occurrences: the real terminal events
    assert "pid=2533" in sig["quantum_expired_last"]["text"]
    assert sig["quantum_expired_last"]["line_no"] > sig["pins_ok_last"]["line_no"]
    assert sig["pins_ok_last"]["line_no"] > sig["shim_summary_verdict_last"]["line_no"]
    assert sig["exit_78_last"]["line_no"] == sig["quantum_clean_end_last"]["line_no"] + 1
    assert "50269852695/team" in sig["snapshot_push_last"]["text"]


def test_skipped_metadata_field_is_reported_as_stale_but_resolving():
    d = _j(RUN_DIR / f"diagnosis_{RESUMED}.json")
    sm = d["validation_failure_recomputed_this_run"]["stale_metadata"]
    assert sm["verdict"] == "STALE_BUT_RESOLVES"
    assert len(sm["recorded_value"]) == 3
    for item in sm["recomputed"]:
        assert item["in_evidence_refs"] is True, item
        assert item["exists_on_disk"] is True, item
        assert item["sha256"], item


def test_capture_is_credential_clean_and_full_log_not_committed():
    man = _j(ORCH / f"{RUN}_github_api" / "MANIFEST.json")
    assert man["credential_used_in_process_only"] is True
    assert man["credential_written_to_any_file"] is False
    assert man["full_team_log_committed"] is False
    assert man["network_scope"].startswith("read-only GitHub REST")
    cap = ORCH / f"{RUN}_github_api"
    names = [p.name for p in cap.iterdir()]
    assert not any(n.endswith(".log") for n in names), names
    sig = _j(cap / f"team_job_155049158115_signature_extract.json")
    assert sig["credential_clean"] is True
    entry = man["files"][f"team_job_155049158115_signature_extract.json"]
    assert entry["derived_from_full_log"]["committed"] is False
    assert entry["derived_from_full_log"]["sha256"]
    assert entry["derived_from_full_log"]["bytes"] > 400000
    assert sig["log_lines"] > 5000


# --------------------------------------------------------------------------- #
# predecessor claim-bearing artifacts are byte-exact (read from the freeze)
# --------------------------------------------------------------------------- #
def test_all_predecessor_claim_pins_still_rehash_exactly():
    frz = _freeze()
    corr = {}
    if CORRECTION.exists():
        d = _j(CORRECTION)["defect"]
        if d.get("recorded_path") and d.get("corrected_path"):
            corr[d["recorded_path"]] = d["corrected_path"]
    checked = 0
    corrected = 0
    for name, spec in frz["snapshot_pins"].items():
        if not (isinstance(spec, dict) and "path" in spec
                and "sha256" in spec):
            continue
        eff = corr.get(spec["path"], spec["path"])
        corrected += eff != spec["path"]
        p = ROOT / eff
        assert p.exists(), f"pinned predecessor artifact vanished: {name}"
        assert _sha(p) == spec["sha256"], f"predecessor artifact mutated: {name}"
        checked += 1
    assert checked >= 20, checked
    assert corrected <= 1, "corrections must stay surgical"


def test_predecessor_shim_records_and_failed_attempts_are_preserved():
    frz = _freeze()
    names = [k for k in frz["snapshot_pins"] if "pytest_shim" in k]
    assert len(names) >= 5, names
    for k in names:
        spec = frz["snapshot_pins"][k]
        p = ROOT / spec["path"]
        assert p.exists() and _sha(p) == spec["sha256"], k
    final = _j(ROOT / frz["snapshot_pins"]["prior_pytest_shim_final_READ_ONLY"]
               ["path"])
    assert final["verdict"] == "SHIM_PASS"
    assert final["n_passed"] == 12 and final["n_failed"] == 0
    for k in names:
        if "attempt" in k:
            rec = _j(ROOT / frz["snapshot_pins"][k]["path"])
            assert rec["verdict"] in ("SHIM_FAIL", "SHIM_PASS"), k


def test_predecessor_test_files_were_not_edited_to_make_cases_pass():
    frz = _freeze()
    for k in ("committed_test_file_50262386568_READ_ONLY",
              "committed_test_file_50269852695_READ_ONLY"):
        spec = frz["snapshot_pins"][k]
        p = ROOT / spec["path"]
        assert p.exists(), spec["path"]
        assert _sha(p) == spec["sha256"], f"edited to pass: {spec['path']}"


# --------------------------------------------------------------------------- #
# state: additive, chain-linked, duplicate-free, resolving
# --------------------------------------------------------------------------- #
def test_state_twins_are_byte_identical():
    assert STATE.exists() and TWIN.exists()
    assert _sha(STATE) == _sha(TWIN), "state twins diverged"


def test_state_pass_chain_is_additive_and_links():
    """Pre-state: the state still equals the freeze-time twin pins.
    Post-state: every pass's after-hash is the next pass's before-hash and the
    latest after-hash is the current twin hash."""
    cur = RUN_DIR / f"state_update_{RUN}.json"
    passes = sorted(RUN_DIR.glob(f"state_update_{RUN}_PASS*.json"))
    files = passes + ([cur] if cur.exists() else [])
    if not files:
        frz = _freeze()
        want = frz["descriptive_inputs_pinned"]["state_twins_at_freeze"]
        for rel, sha in want.items():
            assert _sha(ROOT / rel) == sha, rel
        return
    data = [(_j(f), f.name) for f in files]
    data.sort(key=lambda t: t[0].get("state_pass") or 0)
    assert len(data) >= 1
    for i in range(len(data) - 1):
        assert data[i][0]["state_sha256_after"] == \
            data[i + 1][0]["state_sha256_before"], (
            f"state chain broken between {data[i][1]} and {data[i + 1][1]}")
    assert data[-1][0]["state_sha256_after"] == _sha(STATE), \
        "latest state pass does not describe the current state file"
    for rec, name in data:
        assert rec["additive_only"] is True, name
        assert rec["no_key_removed"] is True, name
        assert rec["no_ref_removed"] is True, name
        assert rec["accepted_run_id_unchanged"] == 40258497460, name
        assert rec["twins_byte_identical_after"] is True, name


def test_latest_state_pass_keeps_accepted_state_and_posture_flags():
    cur = RUN_DIR / f"state_update_{RUN}.json"
    if not cur.exists():
        return
    rec = _j(cur)
    assert rec["accepted_run_id_unchanged"] == 40258497460
    assert rec["cycle_status"] == "COMPLETE"
    assert rec["continue_recommended"] is False
    assert rec["posture_flags_after"]["human_gate_ready"] is False
    assert rec["posture_flags_after"]["machine_gate_ready"] is False
    assert rec["posture_flags_after"]["packet_admitted"] is False
    assert rec["posture_flags_after"]["ready_for_owner_session"] is False
    assert rec["posture_flags_after"]["owner_decision_required"] is False
    assert rec["twins_byte_identical_after"] is True
    assert rec["evidence_refs_duplicates_after"] == []


def test_evidence_refs_are_duplicate_free_and_resolve_on_disk():
    state = _j(STATE)
    refs = state["evidence_refs"]
    assert len(refs) == len(set(refs)), "duplicate evidence_refs"
    missing = [r for r in refs if not (ROOT / r).exists()]
    assert missing == [], missing[:10]
    assert len(refs) >= 1107


def test_no_state_key_was_removed_by_this_run():
    state = _j(STATE)
    for k in ("accepted_run_id", "cycle_status", "continue_recommended",
              "direction_version", "evidence_refs",
              "operational_resume_50262386568", "evidence_index_corrections_"
              "40187594111"):
        assert k in state, f"state key lost: {k}"
    assert state["direction_version"] == 68
    assert state["cycle_status"] != "INITIALIZED"
    assert state["accepted_run_id"] == 40258497460


# --------------------------------------------------------------------------- #
# v68 ordered work, frozen protocol, write scope
# --------------------------------------------------------------------------- #
def test_v68_ordered_work_pins_are_unchanged():
    frz = _freeze()
    pins = frz["descriptive_inputs_pinned"]["v68_ordered_work_pins"]
    item1 = pins["item_1_correction_note"]
    p1 = ROOT / item1["path"]
    assert p1.exists() and _sha(p1) == item1["sha256"]
    item2 = pins["item_2_precondition_gate"]
    p2 = ROOT / item2["path"]
    assert p2.exists() and _sha(p2) == item2["sha256"]
    assert item2["verdict"] == "NOT_YET_DISCRIMINATING"
    gate = _j(p2)
    assert gate["verdict"] == "NOT_YET_DISCRIMINATING"
    state = _j(STATE)
    stamps = [state.get(f"operational_resume_{RESUMED}"),
              state.get(f"operational_resume_{PREV_RESUMED}")]
    assert any(s and str(s.get("v68_item_2", "")).startswith(
        "NOT_YET_DISCRIMINATING") for s in stamps), \
        "no state stamp carries the held v68 item-2 verdict"


def test_frozen_protocol_pins_are_unchanged():
    frz = _freeze()
    for rel, want in frz["descriptive_inputs_pinned"][
            "frozen_protocol_pins"].items():
        p = ROOT / rel
        assert p.exists(), rel
        assert _sha(p) == want, f"frozen protocol file edited: {rel}"
    state = _j(STATE)
    assert state.get("accepted_run_id") == 40258497460


def test_this_runs_outputs_stay_inside_the_lane_write_scope():
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "data/evaluation/")
    out = []
    for pat in (f"evaluation/OPERATIONAL_RESUME_{RUN}_*.json",
                f"evaluation/operational_resume_{RUN}.py",
                f"tests/evaluation/test_operational_resume_{RUN}.py",
                f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
                f"results/evaluation/orchestration/{RUN}_*",
                f"results/evaluation/operational_resume_{RESUMED}/*"):
        out += glob.glob(str(ROOT / pat))
    assert out, "this run produced no outputs"
    for rel in out:
        rel = str(Path(rel).relative_to(ROOT))
        assert rel.startswith(allowed) or rel == "state/evaluation.json", rel


def test_this_run_never_writes_into_a_predecessor_claim_directory():
    """Only this run's own ids appear under orchestration/ for this cycle."""
    own = sorted(p.name for p in ORCH.glob(f"{RUN}_*"))
    assert own, "no capture output for this run"
    for name in own:
        assert name.startswith(RUN), name
    forbidden = [f"{RESUMED}_pytest_shim.json",
                 f"{PREV_RESUMED}_pytest_shim.json",
                 f"{RESUMED}_nested_evidence_refs.json"]
    for f in forbidden:
        p = ORCH / f
        assert p.exists(), f"predecessor record vanished: {f}"
    # and this run never produced a file under a predecessor's run id
    assert not (ORCH / f"{RESUMED}_pytest_shim_50277477502.json").exists()
