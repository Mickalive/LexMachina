#!/usr/bin/env python3
"""Contract checks for the third operational-resume cycle (run 48909083220).

Side-effect free and cheap. They lock the invariants the audit will re-derive:

  * the producer pins and the persisted 754f252c snapshot pins still hash;
  * the freeze record pins the hypothesis/instrument/reuse/state-updater bytes;
  * the verification instrument stays free of the forbidden re-derivations;
  * every path this cycle plans to write is inside the lane write scope;
  * if the measured result exists, it is the verified verdict with no failed
    control, an exact v68 replay, the prior-run exit-1 diagnosis and a
    still-true correction of record;
  * if the state block exists, accepted_run_id is unchanged, the prior resume
    blocks are preserved and posture is fail-closed.

Runnable as ``python3 tests/evaluation/test_operational_resume_48909083220.py``
and importable as pytest-style ``test_*`` functions.

NOTE: this contract test was absent from the producer freeze commit 7d346407
(the instrument, hypothesis, reuse wrapper and state updater reference it but
the file was never written before the producer's 2704s work-quantum expiry).
The resuming cycle supplies it before executing the frozen instrument; that
supply is disclosed in the freeze record's ``amendment`` block and in
``reports/evaluation/OPERATIONAL_RESUME_48909083220_AUDIT_READY.md``.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN_ID = "48909083220"
SNAPSHOT_COMMIT = "754f252c3fef69256f8e493780fbdf0a96232c2c"
SNAPSHOT_TREE = "ae9c0b113c4f9ee6c7b3ab52d273ab65f42a15a1"
HYP = REPO / "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json"
INSTRUMENT = REPO / "evaluation/operational_resume_48909083220.py"
REUSE = REPO / "evaluation/run_reused_multiling_prov_tests_48909083220.py"
STATE_UPDATER = REPO / "evaluation/update_state_48909083220.py"
RESULT = REPO / f"results/evaluation/operational_resume/{RUN_ID}.json"
STATE = REPO / "state/evaluation.json"
ACCEPTED_RUN_ID = 40258497460
FAILURE_CLASS = "ORCHESTRATION_LANE_CYCLE_AGENT_EXIT_NONZERO_NON_TRANSIENT"

ALLOWED = ("evaluation/", "tests/evaluation/", "results/evaluation/",
           "reports/evaluation/", "data/evaluation/")
ALLOWED_EXACT = ("state/evaluation.json",)

PRIOR_PINS = {
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json":
        "116230f0530f11b3dcf8763da374956d3fae12c34f61be2105df910ef01ccf5e",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1.json":
        "5b15302b923aa2c1e663595a60587bf1da6c97588c4007e3130afa1eb1b74797",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1_1_AMENDMENT.json":
        "0289143dede7348028be2826039c3229b854de84e4d9eddbad767e9075a6d980",
    "evaluation/v68_item2_precondition_gate.py":
        "9c2b78c84abc02c06fd1e0ae6a7dcd5116086621d575369e51f18e17699ed3d2",
    "tests/evaluation/test_v68_item2_precondition_gate.py":
        "554ae61e029b0426c5f329eeb26446657f66348c7c07b1b6d083ed01507ddf07",
    "results/evaluation/v68_item2_precondition_gate/48875118218.json":
        "3aa902ae4651202b42f5225fb342c0c685a19d2024035039592126b2e956eeae",
    "results/evaluation/v68_item2_precondition_gate/"
    "48875118218_first_execution_integrity_failure.json":
        "e761206bcab85357d09bca7da757da57e761b80ca5c5b072df38feedd545d87a",
    "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218.md":
        "6ce4cd9be8c59372fe3b934cbb5764c827716498c6a9c6cb7a0cdf52d7e3d6c0",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
}

SNAPSHOT_PINS = {
    "reports/evaluation/OPERATIONAL_RESUME_48900453851_AUDIT_READY.md":
        "c03fb8a02633b1e564773a14c3ad4a0d50df68e49aac01ac3fba45e404becb9c",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "48891062356_local_reexec.json":
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0",
    "results/evaluation/operational_resume/48900453851.json":
        "61e77683c2c3f73617b46e40b8c5c1431504020b86f2867c39632e01229503dd",
    "results/evaluation/operational_resume/48900453851_v68_replay.json":
        "8a56c10fcc51edf8075fd921628edf60a2af95853392aee8b6b7606db6823a2c",
    "results/evaluation/orchestration/48900453851_fast_mvp_pytest_shim.json":
        "fadd2d4348fa73c047d3228dd2e6db6272ce4180c63fed2706b4cec0100995b6",
    "results/evaluation/orchestration/48900453851_multiling_prov_pytest_shim.json":
        "ffcaaf976f2e984a3314e96d0239e785fc9bdc1aa520e3a2a910cf484376638f",
    "results/evaluation/orchestration/48900453851_reused_tests_multiling_prov.json":
        "7bf730eae13895fa2170e5d9f639f59c5ba0cb6b015dfa686645ebe61841a9aa",
    "state/evaluation.json":
        "d080dae03e00374ec2d6b9d3789eb04092a74b6d6c0bd6d751a57aa11e456aa4",
}


def _sha(rel: str) -> str | None:
    p = REPO / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def _git_blob_sha(rel: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(REPO), "show",
                           f"{SNAPSHOT_COMMIT}:{rel}"],
                          capture_output=True, timeout=120)
    if proc.returncode != 0:
        return None
    return hashlib.sha256(proc.stdout).hexdigest()


def test_prior_pins_exact():
    for rel, expected in PRIOR_PINS.items():
        assert _sha(rel) == expected, f"pin mismatch: {rel}"


def test_snapshot_pins_exact():
    for rel, expected in SNAPSHOT_PINS.items():
        assert _git_blob_sha(rel) == expected, f"snapshot pin mismatch: {rel}"
    tree = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", f"{SNAPSHOT_COMMIT}^{{tree}}"],
        capture_output=True, text=True).stdout.strip()
    assert tree == SNAPSHOT_TREE, tree


def test_freeze_pins_hypothesis_instrument_and_inputs():
    hyp = json.loads(HYP.read_text(encoding="utf-8"))
    frz = json.loads(FREEZE.read_text(encoding="utf-8"))
    assert hyp["run_id"] == RUN_ID and hyp["resumed_run_id"] == "48908307664"
    assert frz["run_id"] == RUN_ID and frz["frozen_before_execution"] is True
    assert frz["hypothesis"]["sha256"] == _sha(
        "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json")
    assert frz["instrument"]["sha256"] == _sha(
        "evaluation/operational_resume_48909083220.py")
    assert frz["state_updater"]["sha256"] == _sha(
        "evaluation/update_state_48909083220.py")
    assert frz["contract_test"]["sha256"] == _sha(
        "tests/evaluation/test_operational_resume_48909083220.py")
    assert frz["resume_dispatch"]["resuming_run_id"] == "48914295720"


def test_instrument_has_no_forbidden_rederivation():
    src = INSTRUMENT.read_text(encoding="utf-8")
    forbidden = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|"
        r"mapping_free_recall_falsifier|d2_path_scope_probe|"
        r"counter_evidence_quality_benchmark)", src)
    assert not forbidden, forbidden
    assert re.findall(r"classify_verified_row\s*\(", src) == []
    assert 'RUN_ID = "48909083220"' in src
    assert REUSE.is_file()


def test_write_scope_planned_paths():
    planned = [
        "evaluation/OPERATIONAL_RESUME_48909083220_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_48909083220_FREEZE_V1.json",
        "evaluation/operational_resume_48909083220.py",
        "evaluation/run_reused_multiling_prov_tests_48909083220.py",
        "evaluation/update_state_48909083220.py",
        "tests/evaluation/test_operational_resume_48909083220.py",
        "results/evaluation/orchestration/48908307664_rest_capture.json",
        "results/evaluation/orchestration/48909083220_rest_capture.json",
        f"results/evaluation/operational_resume/{RUN_ID}.json",
        f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json",
        f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}_AUDIT_READY.md",
        "state/evaluation.json",
    ]
    for rel in planned:
        assert rel in ALLOWED_EXACT or any(rel.startswith(p) for p in ALLOWED), rel


def test_result_if_present_is_verified():
    if not RESULT.is_file():
        return
    rec = json.loads(RESULT.read_text(encoding="utf-8"))
    assert rec["verdict"] == "OPERATIONAL_RESUME_VERIFIED", rec.get("verdict")
    assert rec["exit_code"] == 0
    assert rec["failed_controls"] == []
    assert rec["replay"]["equality"] is True
    assert rec["replay"]["mismatched_fields"] == []
    assert rec["replay"]["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert rec["replay"]["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert rec["replay"]["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    diag = rec["orchestration_diagnosis"]
    assert diag["failure_class"] == FAILURE_CLASS
    assert diag["facts_derived"]["failing_step_duration_s"] == 317
    assert diag["facts_derived"]["annotation_exit_status"] == 1
    assert rec["correction_of_record"]["holds"] is True
    assert rec["new_evidence"] is False and rec["operational_only"] is True
    assert rec["universal_174k_benchmark_rerun"] is False


def test_state_block_if_present():
    if not STATE.is_file():
        return
    st = json.loads(STATE.read_text(encoding="utf-8"))
    if "operational_resume_48909083220" not in st:
        return
    assert st["direction_version"] == 68
    assert st["cycle_status"] not in (None, "INITIALIZED")
    assert st["accepted_run_id"] == ACCEPTED_RUN_ID
    assert "operational_resume_48900453851" in st
    for k in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
              "ready_for_owner_session", "owner_decision_required"):
        assert st.get(k) is False, k
    block = st["operational_resume_48909083220"]
    assert block["new_evidence"] is False
    assert block["accepted_run_id_unchanged"] == ACCEPTED_RUN_ID
    assert block["correction_of_record"]["holds"] is True


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {t.__name__}: {exc}")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
