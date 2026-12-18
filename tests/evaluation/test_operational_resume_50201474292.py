"""Contract tests for operational resume run 50201474292 (snapshot 50200808488).

These tests validate the committed verification record, the write-scope
diagnosis, the reproduced-benchmark equality and the state bookkeeping of this
resume pack. They execute no benchmark, no falsifier and no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN_DIR = REPO / "results/evaluation/operational_resume_50200808488"
VERIF = RUN_DIR / "verification.json"
HYP = REPO / "evaluation/OPERATIONAL_RESUME_50201474292_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_V1.json"
INSTR = REPO / "evaluation/operational_resume_50201474292.py"
REPORT = REPO / "reports/evaluation/OPERATIONAL_RESUME_50200808488_AUDIT_READY.md"
SNAP_HEAD = "d4ac6b83922f23a96fb9aa1cff50559eaf5bafe8"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def test_freeze_pins_hypothesis_instrument_and_test():
    freeze = _load(FREEZE)
    amend = _load(REPO / "evaluation/OPERATIONAL_RESUME_50201474292_FREEZE_AMENDMENT_V1.json")
    assert freeze["frozen_before_execution"] is True
    assert freeze["run_id"] == "50201474292"
    assert freeze["resumed_snapshot_run_id"] == "50200808488"
    assert freeze["hypothesis"]["sha256"] == _sha(HYP)
    assert freeze["instrument"]["sha256"] == _sha(INSTR)
    # The test pin is superseded exactly once, by the disclosed amendment chain:
    # freeze pins the attempt-1 test bytes, the amendment records their sha and
    # the amended sha, and this file is the amended bytes.
    assert freeze["test"]["sha256"] == amend["superseded_test_sha256"]
    assert amend["amended_test_sha256"] == _sha(Path(__file__))
    assert amend["freeze_sha256_before_amendment"] == _sha(FREEZE)
    assert amend["amendment_kind"] == "EXPECTATION_CORRECTED_TO_OBSERVED_INPUT_PIN_DRIFT"
    # hypothesis and instrument pins are untouched by the amendment
    assert amend["hypothesis_sha256_unchanged"] == freeze["hypothesis"]["sha256"]
    assert amend["instrument_sha256_unchanged"] == freeze["instrument"]["sha256"]


def test_hypothesis_pins_match_committed_snapshot_bytes():
    pins = _load(HYP)["expected_pins"]
    assert pins["snapshot_head"] == SNAP_HEAD
    assert _sha(REPO / "results/evaluation/retrieval_counter_authority_benchmark/test_50200808488.json") \
        == pins["benchmark_record_sha256"]
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") \
        == pins["correction_note_sha256"]
    assert _sha(REPO / "results/audit/evaluation/CYCLE_50200808488_GATE.json") \
        == pins["producer_authored_gate_sha256"]


def test_verification_verdict_and_core_sections_pass():
    v = _load(VERIF)
    assert v["schema"] == "lex-evaluation-operational-resume/1"
    assert v["run_id"] == "50201474292"
    assert v["resumed_run_id"] == "50200808488"
    assert v["snapshot_head"] == SNAP_HEAD
    assert v["verdict"] == "SNAPSHOT_50200808488_VERIFIED_AUDIT_READY"
    assert v["exit_code"] == 0
    assert v["failed_hypotheses"] == []
    assert v["failed_controls"] == []
    for name in ("H1_write_scope_root_cause", "H2_benchmark_deliverable_reproduces",
                 "H3_preserved_completed_work"):
        assert v[name]["all_pass"] is True, name
    for name, ctrl in v["controls"].items():
        assert ctrl["holds"] if isinstance(ctrl, dict) else ctrl, name


def test_write_scope_root_cause_is_exactly_the_two_auditor_paths():
    v = _load(VERIF)
    h1 = v["H1_write_scope_root_cause"]
    assert sorted(h1["out_of_scope_paths"]) == sorted([
        "reports/audit/evaluation/CYCLE_50200808488.md",
        "results/audit/evaluation/CYCLE_50200808488_GATE.json"])
    assert h1["checks"]["team_failed_only_write_scope"] is True
    assert h1["checks"]["audit_skipped"] is True
    assert h1["checks"]["no_audit_ref_exists"] is True
    assert h1["not_an_audit_verdict"] is True


def test_benchmark_reproduction_matches_committed_record_field_by_field():
    v = _load(VERIF)
    h2 = v["H2_benchmark_deliverable_reproduces"]
    assert h2["all_pass"] is True
    assert h2["top_level"]["verdict"]["committed"] == "BENCHMARK_VALID_NO_FALSIFICATION"
    assert h2["top_level"]["falsification_proven"]["equal"] is True
    for leg in h2["leg_exit_and_verdict"].values():
        for field in leg.values():
            assert field["equal"] is True
    for payload in h2["leg_payloads"].values():
        assert payload["equal"] is True
    assert "OPERATIONAL_VERIFICATION_REPRODUCTION" in h2["classification"]


def test_producer_authored_audit_files_are_disclosed_not_cited_as_audit():
    v = _load(VERIF)
    disp = v["H3_preserved_completed_work"]["disposition_of_producer_authored_audit_files"]
    assert disp["action"].startswith("RETAINED_IN_PLACE")
    assert "not an independent audit" in disp["status"]
    o5 = v["O5_orchestration_chain_reported_only"]
    assert o5["checks"]["no_audit_ref_for_resumed_run"] is True
    assert "NOT ACCEPTED" in o5["requirement_4_status_for_50200808488"]
    assert (REPO / "results/audit/evaluation/CYCLE_50200808488_GATE.json").exists()
    assert (REPO / "reports/audit/evaluation/CYCLE_50200808488.md").exists()


def test_claim_corrections_recorded_without_overwriting_originals():
    v = _load(VERIF)
    o6 = v["O6_claim_corrections"]
    assert o6["checks"]["both_cited_paths_absent_everywhere"] is True
    assert o6["checks"]["real_artifacts_exist"] is True
    assert o6["checks"]["snapshot_state_stamped_predecessor"] is True
    # originals untouched
    assert (REPO / "reports/audit/evaluation/CYCLE_50200808488.md").exists()


def test_state_is_stamped_for_this_run_and_refs_resolve():
    state = _load(REPO / "state/evaluation.json")
    twin = REPO / "evaluation/state/evaluation.json"
    assert twin.read_bytes() == (REPO / "state/evaluation.json").read_bytes()
    assert state["direction_version"] == 68
    assert state["github_run"] == 50201474292
    assert state["proposed_run_id"] == 50201474292
    assert state["resumed_run_id"] == 50200808488
    assert state["evidence_refs_n"] == len(state["evidence_refs"])
    missing = [r for r in state["evidence_refs"]
               if not (REPO / r).exists() and r.startswith(("results/", "reports/", "tests/", "evaluation/"))]
    assert missing == [], missing[:10]
    assert state["cycle_status"] != "INITIALIZED"


def test_item2_precondition_recorded_honestly_and_no_bar_moves():
    """H4 is reported-only; the observed facts are asserted exactly as measured.

    The precondition triple itself reads P1 true / P2 false / P3 false, i.e. the
    frozen decision rule yields NOT_YET_DISCRIMINATING, while the gate's OWN
    verdict this run is INTEGRITY_FAILURE because its frozen input pin
    mount:state/product.json no longer matches the advanced product mount.
    Both facts are asserted; nothing is smoothed over.
    """
    v = _load(VERIF)
    h4 = v["H4_precondition_on_current_mount"]
    assert h4["reported_only"] is True
    assert h4["gating"].startswith("reported-only")
    assert h4["exit_code"] == 2
    assert h4["verdict"] == "INTEGRITY_FAILURE"
    assert v["item2_status"] == "INTEGRITY_FAILURE"
    pre = h4["preconditions"]
    assert pre["P1_rejection_incumbent_leg_landed"] is True
    assert pre["P2_full_flagship_family_regenerated"] is False
    assert pre["P3_packet_of_record_non_vacuous"] is False
    gate = _load(REPO / "results/evaluation/v68_item2_precondition_gate/50201474292.json")
    assert gate["failed_controls"] == ["C1_frozen_family_pins_match"]
    bad = [r for r in gate["pins_before"]["checks"] if not r["match"]]
    assert len(bad) == 1 and bad[0]["input"] == "mount:state/product.json"
    assert gate["pins_before"]["all_match"] is False and gate["pins_after"]["all_match"] is False
    assert gate["pins_before"]["checks"] == gate["pins_after"]["checks"]
    assert gate["falsifier_reexecuted"] is False and gate["network_calls"] == 0
    assert _load(REPO / "state/evaluation.json")["human_gate_ready"] is False
    assert _load(REPO / "state/evaluation.json")["machine_gate_ready"] is False
    assert _load(REPO / "state/evaluation.json")["ready_for_owner_session"] is False


def test_report_exists_and_discloses_operational_not_evidence_status():
    text = REPORT.read_text(encoding="utf-8")
    for phrase in ("OPERATIONAL", "write scope", "PRODUCER-AUTHORED", "NOT_YET_DISCRIMINATING"):
        assert phrase in text, phrase
