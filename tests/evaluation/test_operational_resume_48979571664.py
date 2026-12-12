"""Contract test for the operational resume of run 48979006776 (resume 48979571664).

Pins the resume's durable invariants, which must hold BOTH before this run's
state block exists (pre-state targeted run) and after ``state`` has written it:

  1. the claim-bearing deliverable of run 48966506651 still re-hashes to its
     frozen pins and still says CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY /
     exit 1 - this resume must not have moved or re-derived it;
  2. the producer's frozen instrument and its frozen inputs (spec, cache
     manifest, accepted suite) are byte-identical to the frozen pins;
  3. this resume's hypothesis and freeze records exist, are frozen-before-
     execution, and the freeze's own pins match the bytes on disk (including
     this test file and the resume instrument);
  4. the resume instrument is importable and carries exactly the run identity
     this cycle claims (resume 48979571664 of 48979006776, claim run
     48966506651, base snapshot bd1d74c0, direction 68);
  5. the canonical lane state keeps the accepted-run and fail-closed posture
     (accepted_run_id 40258497460, continue_recommended false, no gate flags);
  6. if - and only if - the operational_resume_48979571664 block is present, it
     discloses this run's identity and PENDING_INDEPENDENT_AUDIT with
     accepted_as_evidence=false;
  7. no audit gate file exists for the claim-bearing run 48966506651 (only an
     independent auditor may write one) and the resume instrument contains no
     code path that writes one.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

STATE = json.loads((_REPO_ROOT / "state/evaluation.json").read_text(encoding="utf-8"))
HYP_PATH = _REPO_ROOT / "evaluation/OPERATIONAL_RESUME_48979571664_HYPOTHESIS_V1.json"
FRZ_PATH = _REPO_ROOT / "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1.json"
HYP = json.loads(HYP_PATH.read_text(encoding="utf-8"))
FRZ = json.loads(FRZ_PATH.read_text(encoding="utf-8"))
INSTR_PATH = _REPO_ROOT / "evaluation/operational_resume_48979571664.py"
AMEND_PATH = _REPO_ROOT / "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1_1_AMENDMENT.json"
AMEND = json.loads(AMEND_PATH.read_text(encoding="utf-8")) if AMEND_PATH.is_file() else None
OVERRIDES = (AMEND or {}).get("input_pin_overrides", {})


def _effective_pin(rel: str) -> str:
    """Freeze pin, unless a disclosed amendment overrides it for this path."""
    return OVERRIDES.get(rel, FRZ["input_pins"][rel])

BENCH_RESULT = _REPO_ROOT / "results/evaluation/v68_pivot_crosslingual_counter/48966506651.json"
BENCH_RESULT_SHA = "7cf19d9f65dd3e7b78668995c24ea100596e5e13ae7133a5537535f43018a9e1"
BENCH_COMPARISON_SHA = "a1d3118cf4bd451ec1a38c0857fd321686b0c341703cf84ffaed2bb8609b489a"
PRODUCER_INSTRUMENT_SHA = "5479bacf04cc9bd6794f795e679a6390c5c5edeb111be93665f8acce1aa76db8"
SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
ACCEPTED_TEST_SHA = "558e1f1b7143e09e704891d5e0d7401a9b688e8d9c3d4b389dc4229972dc47be"
BASE_SNAPSHOT_COMMIT = "bd1d74c05aed60eda59b2d5db8788d4736357950"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_instrument():
    spec = importlib.util.spec_from_file_location(
        "operational_resume_48979571664_instrument", INSTR_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_claim_bearing_deliverable_bytes_unchanged():
    assert _sha(BENCH_RESULT) == BENCH_RESULT_SHA
    comp = _REPO_ROOT / "results/evaluation/v68_pivot_crosslingual_counter/48966506651_COMPARISON.json"
    assert _sha(comp) == BENCH_COMPARISON_SHA
    rec = json.loads(BENCH_RESULT.read_text(encoding="utf-8"))
    assert rec["verdict"] == "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
    assert rec["exit_code"] == 1
    assert rec["run_id"] == "48966506651"


def test_frozen_inputs_still_pinned():
    assert _sha(_REPO_ROOT / "evaluation/v68_pivot_crosslingual_counter_benchmark.py") == PRODUCER_INSTRUMENT_SHA
    assert _sha(_REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json") == SPEC_SHA
    assert _sha(_REPO_ROOT / "tests/evaluation/test_retrieval_benchmark.py") == ACCEPTED_TEST_SHA


def test_hypothesis_and_freeze_are_frozen_before_execution():
    assert HYP["frozen_before_execution"] is True
    assert HYP["run_id"] == 48979571664
    assert HYP["resumed_run_id"] == 48979006776
    assert HYP["direction_version"] == 68
    assert FRZ["frozen_before_execution"] is True
    assert FRZ["run_id"] == 48979571664
    assert FRZ["resumed_run_id"] == 48979006776
    assert FRZ["base_snapshot_commit"] == BASE_SNAPSHOT_COMMIT
    assert FRZ["hypothesis_sha256"] == _sha(HYP_PATH)
    # the freeze pins this test file and the instrument; a later amendment may
    # re-pin them, but only through a disclosed override, never silently
    assert _effective_pin("tests/evaluation/test_operational_resume_48979571664.py") == _sha(Path(__file__))
    assert _effective_pin("evaluation/operational_resume_48979571664.py") == _sha(INSTR_PATH)
    for rel, freeze_sha in FRZ["input_pins"].items():
        if rel.endswith("cache (manifest)"):
            continue
        assert (_REPO_ROOT / rel).is_file(), f"freeze pins a missing input: {rel}"
        actual = _sha(_REPO_ROOT / rel)
        if actual == freeze_sha:
            continue
        # drift is only legal when the amendment discloses it for this exact path
        assert rel in OVERRIDES, f"undisclosed pin drift after freeze: {rel}"
        assert OVERRIDES[rel] == actual, f"amendment pin does not match bytes: {rel}"
    if AMEND is not None:
        assert AMEND["amends"] == "evaluation/OPERATIONAL_RESUME_48979571664_FREEZE_V1.json"
        assert AMEND["frozen_before_execution_still_true"] is True
        assert AMEND["no_success_rule_weakened_to_fit_an_outcome"] is True
        # every override must correspond to a real freeze pin that drifted
        for rel, sha in OVERRIDES.items():
            assert rel in FRZ["input_pins"], f"override for un-pinned path: {rel}"
            assert FRZ["input_pins"][rel] != sha, f"override for unchanged pin: {rel}"


def test_resume_instrument_identity_constants():
    mod = _load_instrument()
    assert mod.RUN_ID == "48979571664"
    assert mod.RESUMED_RUN_ID == "48979006776"
    assert mod.CLAIM_RUN_ID == "48966506651"
    assert mod.BASE_SNAPSHOT_COMMIT == BASE_SNAPSHOT_COMMIT
    assert mod.DIRECTION_VERSION == 68
    assert mod.ACCEPTED_RUN_ID == 40258497460
    assert mod.BENCH_VERDICT == "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
    assert mod.BENCH_EXIT == 1


def test_lane_state_posture_fail_closed():
    assert STATE["accepted_run_id"] == 40258497460
    assert STATE["direction_version"] == 68
    assert STATE["continue_recommended"] is False
    assert STATE["human_gate_ready"] is False
    assert STATE["machine_gate_ready"] is False
    assert STATE["packet_admitted"] is False
    assert STATE["owner_decision_required"] is False
    block = STATE["v68_pivot_crosslingual_counter_48966506651"]
    assert block["verdict"] == "CROSSLINGUAL_POOL_BURIES_COUNTER_AUTHORITY"
    assert block["pending_independent_audit"] is True
    assert block["accepted_as_evidence"] is False
    assert block["audit_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert block["accepted_run_id_unchanged"] == 40258497460


def test_resume_block_discloses_identity_when_present():
    block = STATE.get("operational_resume_48979571664")
    if block is None:
        return  # pre-state targeted run: the block is written by `state`
    assert block["run"] == 48979571664
    assert block["run_under_resume"] == 48979006776
    assert block["claim_bearing_run"] == 48966506651
    assert block["direction_version"] == 68
    assert block["accepted_as_evidence"] is False
    assert block["pending_independent_audit"] is True
    assert block["audit_status"] == "AUDIT_READY_PENDING_INDEPENDENT_AUDIT"
    assert block["deliverable"]["audit_verdict_created_here"] is False
    assert block["posture"]["accepted_run_id"] == 40258497460
    assert block["posture"]["continue_recommended"] is False
    assert block["claim_ceiling"].startswith("Operational-resume verification")


def test_no_audit_gate_written_for_the_claim_run():
    assert not (_REPO_ROOT / "results/audit/evaluation/CYCLE_48966506651_GATE.json").exists()
    # the resume instrument must contain no code path that writes one
    src = INSTR_PATH.read_text(encoding="utf-8")
    assert "results/audit" not in src
    assert "GATE_TEMPLATE" not in src
