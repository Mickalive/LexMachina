"""Contract tests for operational-resume run 53225440517.

These tests pin the immutable snapshot artifacts of resumed run 53224933813,
the frozen inputs reused without edit, the append-only correction-of-record,
and the state parity contract.  They perform no measurement and no network call.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SNAP_COMMIT = "026a51d6b931bfecbcbf068f66059cb4b952d46d"

SNAP_WRAPPER = REPO / "results/evaluation/minimal_ca_falsify_benchmark/53224933813.json"
SNAP_ENGINE = REPO / "results/evaluation/minimal_ca_falsify_benchmark/53224933813_engine_mapping_free_recall_falsifier.json"
SNAP_REPORT = REPO / "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53224933813.md"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V3.json"
FREEZE_V1 = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1.json"
FREEZE_V2 = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V2.json"
AMENDMENT = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1_1_AMENDMENT.json"
AMENDMENT_V1_2 = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1_2_AMENDMENT.json"
HYPOTHESIS = REPO / "evaluation/OPERATIONAL_RESUME_53225440517_HYPOTHESIS_V1.json"
CORRECTION_JSON = REPO / "results/evaluation/operational_resume_53225440517/correction_of_record_53224933813.json"
CORRECTION_MD = REPO / "reports/evaluation/CORRECTION_OF_RECORD_53224933813.md"

WRAPPER_SRC = REPO / "evaluation/minimal_ca_falsify_benchmark.py"
ENGINE_SRC = REPO / "evaluation/mapping_free_recall_falsifier.py"
ENGINE_HYP = REPO / "evaluation/MAPPING_FREE_RECALL_FALSIFIER_HYPOTHESIS_V1.json"
ENGINE_FREEZE = REPO / "evaluation/MAPPING_FREE_RECALL_FALSIFIER_FREEZE_RECORD.json"
RULES_LABEL = REPO / "evaluation/frozen_bars/RULES_LABEL.json"
RULES_GEOMETRY = REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"

PINS = {
    SNAP_WRAPPER: "612c4a172f9cf3f88e50acf050b8ad771e42cb459af71a1a34ae243da3567a3c",
    SNAP_ENGINE: "be345b8bb74e1fdb6ce846d38e01bada8bf28c2980088a08890534a14b3a1fa7",
    SNAP_REPORT: "0ea8f205f2ddeaa74a08ac0ff19fb3d0e1a39c04eadefa9196c6bfef0988e63a",
    WRAPPER_SRC: "d06909e9f4d965cb205ba660a639abc5ff8cb5f35b9a3ae111812373b2498ba4",
    ENGINE_SRC: "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    ENGINE_HYP: "d1135f9f919140a30dd31250cdb2e782fc3b32a74e39472a24d31560d7de009d",
    ENGINE_FREEZE: "431aa87b8abeaec3b849d66bce7c0d6b1bcb1ea0fdd5f31bef4b3da122d229f5",
    RULES_LABEL: "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    RULES_GEOMETRY: "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_historical_snapshot_and_frozen_inputs_unchanged():
    for path, expected in PINS.items():
        assert path.is_file(), f"missing pinned file {path}"
        assert _sha(path) == expected, f"frozen input changed: {path}"


def test_freeze_record_pins_hypothesis_and_instrument():
    frz = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert frz["run_id"] == "53225440517"
    assert frz["snapshot_commit"] == SNAP_COMMIT
    for key, rel in (("hypothesis", "evaluation/OPERATIONAL_RESUME_53225440517_HYPOTHESIS_V1.json"),
                     ("instrument", "evaluation/operational_resume_53225440517.py"),
                     ("contract_test", "tests/evaluation/test_operational_resume_53225440517.py")):
        p = REPO / rel
        assert frz[key]["path"] == rel
        assert frz[key]["sha256"] == _sha(p), f"freeze pin mismatch for {key}"
    assert FREEZE_V1.is_file(), "pre-execution V1 freeze must be preserved"
    assert FREEZE_V2.is_file(), "V2 freeze must be preserved"
    amend = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    assert amend["amends"] == "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1.json"
    assert amend["hypothesis_sha256_unchanged"] == _sha(HYPOTHESIS)
    amend2 = json.loads(AMENDMENT_V1_2.read_text(encoding="utf-8"))
    assert amend2["amends"] == "evaluation/OPERATIONAL_RESUME_53225440517_FREEZE_V1.json"
    assert amend2["hypothesis_sha256_unchanged"] == _sha(HYPOTHESIS)
    assert amend2["instrument_sha256_after"] == _sha(REPO / "evaluation/operational_resume_53225440517.py")


def test_snapshot_engine_record_valid_and_wrapper_projection_defect_characterized():
    eng = json.loads(SNAP_ENGINE.read_text(encoding="utf-8"))
    assert eng["verdict"] == "PRODUCT_FALSIFIED"
    assert eng["n_questions_measured"] == 3
    assert (eng["n_gates"], eng["n_passed"], eng["n_failed"], eng["n_reported"]) == (18, 11, 4, 3)
    assert eng["input_drift"] == []
    assert eng["packets_measured"] == ["39319405429"]
    for field in ("frozen_hypothesis", "freeze_record", "rehash_before_execution",
                  "rehash_after_execution", "input_drift_invalidates_run",
                  "frozen_spec", "frozen_label_rubric", "analyst_mapping_not_consumed",
                  "retraction_provenance"):
        assert field in eng, f"engine record lost {field}"

    w = json.loads(SNAP_WRAPPER.read_text(encoding="utf-8"))
    assert len(w) == 34
    assert all(isinstance(x, str) for x in w["failed_gates"])
    assert set(w) - set(eng) >= {"falsification_proven", "failed_gates_detail", "reason"}


def test_correction_of_record_recorded_without_overwriting():
    assert CORRECTION_JSON.is_file()
    assert CORRECTION_MD.is_file()
    corr = json.loads(CORRECTION_JSON.read_text(encoding="utf-8"))
    assert corr["corrected_run_id"] == "53224933813"
    ids = {f["id"] for f in corr["findings"]}
    assert ids == {"C1_WRAPPER_RECORD_NONCONFORMANT",
                   "C2_REPORT_PROVENANCE_CLAIM_UNSUPPORTED",
                   "C3_LANE_STATE_STALE_PARITY_FAILURE"}
    assert corr["measurement_unchanged"]["verdict"] == "PRODUCT_FALSIFIED"
    text = CORRECTION_MD.read_text(encoding="utf-8")
    assert "WRAPPER_RECORD_NONCONFORMANT" in text or "non-conformant" in text


def test_state_parity_and_accepted_pointer_preserved():
    root = json.loads((REPO / "state/evaluation.json").read_text(encoding="utf-8"))
    lane = json.loads((REPO / "evaluation/state/evaluation.json").read_text(encoding="utf-8"))
    assert root["accepted_run_id"] == 40258497460
    assert lane["accepted_run_id"] == 40258497460
    assert root["direction_version"] == 68
    assert lane["direction_version"] == 68
    assert root["github_run"] == lane["github_run"] == 53225440517
    for label, state in (("root", root), ("lane", lane)):
        assert state["evidence_refs_n"] == len(state["evidence_refs"]), label
        assert state["audit_status"] == "PENDING_INDEPENDENT_AUDIT", label
        for ref in state["evidence_refs"]:
            assert (REPO / ref).is_file(), f"{label} missing ref {ref}"
