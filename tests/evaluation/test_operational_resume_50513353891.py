#!/usr/bin/env python3
"""Contract test for evaluation operational-resume run 50513353891.

OPERATIONAL RESUME of the persisted producer snapshot of run 50513168367
(head 9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f, parent 4d6fea8c the
persisted snapshot of run 50456253190, chain base ad18aed3). The resumed
run 50513168367 failed with ZERO durable delta (rc 67
LEX_ZERO_DELTA_REPAIR) and its chain predecessor 50459435676 failed one
leg earlier with ZERO durable delta as well (rc 78
LEX_WORK_QUANTUM_EXPIRED); neither added any durable file delta, so the
inherited deliverable layer belongs to run 50457330560 (report +
verification + final checks), preserved byte-exact. This test verifies
the preserved bytes and inherited verification claims without re-running
any measurement.

Runs under evaluation/no_pytest_runner.py (plain functions with asserts)
because pytest is absent in the producer image.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN = "50513353891"
RESUMED = "50513168367"
CHAIN_PREV = "50459435676"
PRODUCER = "50457330560"
SNAP_HEAD = "9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f"
SNAP_PARENT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAP_BASE = "ad18aed3e26ce05ca8055cabec79c96517976fc2"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP_PREV = REPO / f"results/evaluation/orchestration/{CHAIN_PREV}_github_api_recheck_{RUN}"
CAP_PROD = REPO / f"results/evaluation/orchestration/{PRODUCER}_github_api_recheck_{RUN}"
CAP_SELF = REPO / f"results/evaluation/orchestration/{RESUMED}_github_api"
HYP_SHA = "09f5bd6b256b7f09827be4bb65273e17aa9f7fc4907cb850cbd45e1c25a224c5"
FRZ_SHA = "cfecb80a337c64e0cba3e47574587ad2a2e5e417887e9dbabd6a3635440af6f4"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
V68_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"
FALSIFIER_SHA = "73f0bc960a0f9728720a49056c8121f8dde03667e5661b13f1a6e2fdb0f8ef4f"
SNAP_REPORT_SHA = "5f9c869bce708ea3de3dfaa5b12055abc1aeb004c49f2f92a3fd74ac155f379a"
SNAP_JSON_SHA = "f1af439464e40778e79fa36eae30cc6de470adee513bb086d0965c6b302eec02"
SNAP_CLAIMS_SHA = "4069114018f3104f160ad9188e8e591248b02708b13dc7ba36fb4411f5458376"
SNAP_FINAL_SHA = "9f6d140ec31a8d5790966a7e924cee40cf48f295c71a2f4042d3637b21300a91"
SNAP_STATE_SHA = "89958586298eaac996c2cb1ca8cb94626de5f99bdea3d92376f565ed56b49429"
GATE_SHA = "60efec2d400a8a391cec60c98c22173094205afd472fa1689437c42450063db6"
RESTORED = {
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json":
        "992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a",
    "evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json":
        "446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f",
    "results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json":
        "ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f",
    "reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md":
        "3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c",
}
FROZEN_BARS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
}


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def _sha_at(commit: str, rel: str) -> str | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


# ------------------------------------------------------------------ freeze
def test_freeze_pair_is_pre_execution_and_byte_stable() -> None:
    hyp_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    frz_p = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    assert hyp_p.is_file() and frz_p.is_file()
    assert _sha(hyp_p) == HYP_SHA
    assert _sha(frz_p) == FRZ_SHA
    hyp = _load(hyp_p)
    assert hyp["produced_by_run_id"] == RUN
    assert hyp["resumed_snapshot_run_id"] == RESUMED
    assert hyp["chain_predecessor_run_id"] == CHAIN_PREV
    assert hyp["last_producer_run_id"] == PRODUCER
    assert hyp["cycle_class"] == "OPERATIONAL_RESUME"
    assert hyp["frozen_before_claim_execution"] is True
    frz = _load(frz_p)
    assert frz["frozen_before_claim_execution"] is True
    assert frz["produced_by_run_id"] == RUN
    assert frz["resumed_snapshot_run_id"] == RESUMED
    assert frz["frozen_sample"]["snapshot_commit"] == SNAP_HEAD
    assert frz["frozen_sample"]["snapshot_parent"] == SNAP_PARENT
    assert frz["frozen_sample"]["diagnosed_runs"] == [RESUMED, CHAIN_PREV,
                                                      PRODUCER]
    assert frz["hypothesis_sha256"] == HYP_SHA
    assert frz["n_pins"] == 46 and len(frz["pins"]) == 46
    sr = frz["success_rules"]
    assert sr["verification_all_pass"] is True
    assert sr["pins_all_match"] is True
    assert sr["item2_expected"] == "NOT_YET_DISCRIMINATING"
    assert sr["item2_executed"] is False
    assert sr["state_integrity"] == "ALL_CHECKS_PASS"
    assert sr["write_scope"] == "PASS"
    assert sr["twins_byte_identical"] is True
    assert sr["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert sr["posture_flags"] == "all false"
    assert sr["gate_authored"] is False
    assert sr["serve_verdict_issued"] is False
    assert sr["frozen_edit"] is False


# ------------------------------------------------------------ preservation
def test_snapshot_preserved_16_checks_green() -> None:
    psv = _load(OUT / f"preserved_snapshot_verification_{RUN}.json")
    assert psv["all_pass"] is True and psv["n_failed"] == 0
    assert psv["failed_checks"] == []
    assert psv["n_checks"] == len(psv["checks"]) and psv["n_checks"] > 0
    assert psv["measurement_rerun"] is False
    assert psv["snapshot_commit"] == SNAP_HEAD
    assert all(c["ok"] is True for c in psv["checks"])
    assert _sha_at(SNAP_HEAD, "state/evaluation.json") == SNAP_STATE_SHA
    assert _load(REPO / "state/evaluation.json")["evidence_refs_n"] == len(
        _load(REPO / "state/evaluation.json")["evidence_refs"])


def test_predecessor_battery_preserved_and_incomplete_honestly() -> None:
    prev = REPO / "results/evaluation/operational_resume_50456253190"
    for name in ("frozen_pins_50457330560.json",
                 "preserved_snapshot_verification_50457330560.json",
                 "snapshot_report_claim_verification_50457330560.json",
                 "item1_claim_reverification_50457330560.json",
                 "item2_gate_execution_50457330560.json",
                 "item3_record_check_50457330560.json",
                 "item4_report_only_50457330560.json",
                 "item5_no_rederivation_50457330560.json"):
        p = prev / name
        assert p.is_file()
        assert _sha(p) == _sha_at(SNAP_HEAD, str(p.relative_to(REPO)))
    # inherited deliverable of the producer run: green and byte-pinned
    ver = _load(prev / "verification_50457330560.json")
    assert ver["all_pass"] is True and ver["n_checks"] == 43
    assert ver["n_failed"] == 0
    assert _sha(prev / "verification_50457330560.json") == SNAP_JSON_SHA
    fin = _load(prev / "final_checks_50457330560.json")
    assert fin["all_pass"] is True and fin["n_checks"] == 43
    assert fin["n_failed"] == 0
    assert _sha(prev / "final_checks_50457330560.json") == SNAP_FINAL_SHA
    # the two zero-delta chain runs authored no battery of their own
    assert not (prev / f"verification_{CHAIN_PREV}.json").exists()
    assert not (prev / f"final_checks_{CHAIN_PREV}.json").exists()
    assert not (OUT / f"verification_{RESUMED}.json").exists()
    assert not (OUT / f"final_checks_{RESUMED}.json").exists()
    for rel, exp in RESTORED.items():
        assert _sha(REPO / rel) == exp == _sha_at(SNAP_HEAD, rel)
    assert _sha(REPO / "results/audit/evaluation/CYCLE_50450623167_GATE.json") == GATE_SHA
    # no audit-namespace gate exists for this chain: nothing was authored
    assert not (REPO / "results/audit/evaluation/CYCLE_50513168367_GATE.json").exists()


# --------------------------------------------------------------- diagnosis
def test_diagnosis_both_runs_from_fresh_captures() -> None:
    d = _load(OUT / "diagnosis.json")
    p = _load(OUT / f"diagnosis_{CHAIN_PREV}.json")
    prod = _load(OUT / f"diagnosis_{PRODUCER}.json")
    # primary: the resumed run 50513168367, zero-delta rc 67
    assert d["verdict"] == "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"
    assert d["producer_failure_rc_class"] == "RC67_LEX_ZERO_DELTA_REPAIR"
    assert d["resumed_run_id"] == RESUMED and d["diagnosed_run_id"] == RESUMED
    assert d["jobs"]["team"]["conclusion"] == "failure"
    assert d["jobs"]["audit"]["conclusion"] == "skipped"
    assert "LEX_ZERO_DELTA_REPAIR" in str(d)
    assert "exit code 67" in str(d)
    # chain predecessor run 50459435676, zero-delta rc 78
    assert p["diagnosed_run_id"] == CHAIN_PREV
    assert p["verdict"] == "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED"
    assert p["producer_failure_rc_class"] == "RC78_LEX_WORK_QUANTUM_EXPIRED"
    # deliverable author run 50457330560: team ok, audit died at step 5
    assert prod["diagnosed_run_id"] == PRODUCER
    assert prod["verdict"] == "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE"
    assert (CAP_SELF / "jobs.json").is_file()
    assert (CAP_PREV / "jobs.json").is_file()
    assert (CAP_PREV / "run.json").is_file()
    assert (CAP_PREV / "MANIFEST.json").is_file()
    assert (CAP_PROD / "jobs.json").is_file()
    assert (CAP_PROD / "MANIFEST.json").is_file()


# ------------------------------------------------------------- v68 items
def test_item1_correction_claims_reproduced_and_report_untouched() -> None:
    i1 = _load(OUT / f"item1_claim_reverification_{RUN}.json")
    assert i1["verdict"] == "ITEM1_CORRECTION_CLAIMS_REPRODUCED"
    assert i1["all_checks_ok"] is True and i1["n_checks"] == 8
    assert i1["n_failed"] == 0 and i1["failed_checks"] == []
    assert _sha(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md") == CORRECTION_SHA
    # this run's chain carries no commit_*.json capture (rate-limited
    # recheck captured run/jobs/MANIFEST only); the item-1 record asserts
    # the existing capture was reused read-only instead
    assert i1["commit_api_capture_reused_read_only"] is True


def test_item2_gate_not_yet_discriminating() -> None:
    ex = _load(OUT / f"item2_gate_execution_{RUN}.json")
    g = _load(REPO / f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json")
    assert ex["all_ok"] is True and ex["instrument_used_unmodified"] is True
    assert ex["verdict"] == "NOT_YET_DISCRIMINATING"
    assert g["preconditions"]["P1_rejection_incumbent_leg_landed"] is True
    assert g["preconditions"]["P2_full_flagship_family_regenerated"] is False
    assert g["preconditions"]["P3_packet_of_record_non_vacuous"] is False
    assert g["failed_controls"] == []
    assert g["falsifier_reexecuted"] is False and g["frozen_bar_moved"] is False
    rel = g["set_relation_REQUIREMENT_16"]["per_role"]["server/served"]
    assert rel == {"frozen": 4, "post_repair": 3, "satisfied": False, "deficit": 1}


def test_v68_items_3_4_5_hold() -> None:
    i3 = _load(OUT / f"item3_record_check_{RUN}.json")
    i4 = _load(OUT / f"item4_report_only_{RUN}.json")
    i5 = _load(OUT / f"item5_no_rederivation_{RUN}.json")
    assert i3["all_ok"] is True and i3["record_sha256"] == V68_SHA
    assert i3["verdict"] == "PRODUCT_FALSIFIED"
    assert i3["superseding_pre_registered_falsification_found"] is False
    assert i3["smallest_executable_falsifier_sha256"] == FALSIFIER_SHA
    assert i4["status"] == "NOT_TRIGGERED" and i4["paths_quoting_the_counts"] == []
    assert i5["all_ok"] is True and i5["cycle_class"] == "OPERATIONAL_RESUME"
    assert i5["re_derived_closed_work"] is False and i5["closed_work_artifacts_touched"] == []


# ----------------------------------------------------- inherited report
def test_inherited_snapshot_report_claims_corrected_not_edited() -> None:
    rep = REPO / "reports/evaluation/OPERATIONAL_RESUME_50456253190_AUDIT_READY.md"
    js = REPO / "results/evaluation/operational_resume_50456253190/verification_50457330560.json"
    assert _sha(rep) == SNAP_REPORT_SHA == _sha_at(SNAP_HEAD, str(rep.relative_to(REPO)))
    assert _sha(js) == SNAP_JSON_SHA == _sha_at(SNAP_HEAD, str(js.relative_to(REPO)))
    # predecessor's claim-verification record preserved byte-stable; this
    # run does not re-run any snapshot-report claim verification
    c = REPO / "results/evaluation/operational_resume_50456253190/snapshot_report_claim_verification_50457330560.json"
    assert c.is_file()
    assert _sha(c) == SNAP_CLAIMS_SHA == _sha_at(SNAP_HEAD, str(c.relative_to(REPO)))


def test_frozen_pins_all_match() -> None:
    fp = _load(OUT / f"frozen_pins_{RUN}.json")
    assert fp["all_present"] is True and fp["all_match"] is True
    assert fp["n_pins"] == 46 and len(fp["pins"]) == fp["n_pins"]
    assert fp["mismatches"] == [] and fp["missing"] == []
    for rel, exp in FROZEN_BARS.items():
        assert _sha(REPO / rel) == exp


def test_reused_test_shim_and_comparison() -> None:
    for suffix in ("post", "final"):
        s = _load(OUT / f"test_shim_{RUN}_{suffix}.json")
        assert s["verdict"] == "SHIM_PASS" and s["n_failed"] == 0
        assert s["n_passed"] == 13 and s["n_unsupported"] == 15
    cmp_ = _load(OUT / f"test_shim_comparison_{RUN}.json")
    assert cmp_["same_counts"] is True
    # no SHIM_FAIL pre-state exists for this zero-delta chain: the reused
    # battery starts green under the predecessor and the absence is disclosed
    assert cmp_["pre_repair_shim"] is None


def test_state_checks_green_and_artifacts_exist() -> None:
    for p in ("pre", "post", "final"):
        assert _load(OUT / f"nested_evidence_refs_{RUN}_{p}.json")["ok"] is True
        g = _load(OUT / f"state_integrity_gate_{RUN}_{p}.json")
        assert g["verdict"] == "ALL_CHECKS_PASS" and g["n_failed"] == 0
        assert _load(OUT / f"state_validation_{RUN}_{p}.json")["passed"] is True
        assert _load(OUT / f"write_scope_{RUN}_{p}.json")["verdict"] == "PASS"
    for suffix in ("", "_post", "_final"):
        assert (OUT / f"state_update_{RUN}{suffix}.json").is_file()
    v = _load(OUT / f"verification_{RUN}.json")
    f = _load(OUT / f"final_checks_{RUN}.json")
    assert v["schema"] == "lex-evaluation-operational-resume-verification/2"
    assert len(v["checks"]) == v["n_checks"] and v["n_checks"] > 0
    assert f["gate"] is None and f["cycle_state"] == "PENDING_INDEPENDENT_AUDIT"
    assert f["serve_verdict_issued"] is False
    assert f["owner_decision_required"] is False
    assert f["continue_recommended"] is False
    assert f["state_sha256"] == _sha(REPO / "state/evaluation.json")
    assert f["twin_sha256"] == _sha(REPO / "evaluation/state/evaluation.json")
    assert _load(OUT / f"test_shim_comparison_{RUN}.json")["same_counts"] is True
    st = _load(REPO / "state/evaluation.json")
    assert st["direction_version"] == 68 and st["cycle_status"] == "COMPLETE"
    assert st["accepted_run_id"] == 40258497460
    assert st["continue_recommended"] is False
    assert st.get("owner_decision_required") is False
    for k in ("ready_for_owner_session", "machine_gate_ready", "human_gate_ready",
              "owner_decision_required", "packet_admitted"):
        assert st.get(k) is False
    assert "serve_verdict_issued" not in st
    blk = st[f"operational_resume_{RESUMED}"]
    assert blk["cycle_status"] == "PENDING_INDEPENDENT_AUDIT"
    assert blk["accepted_as_evidence"] is False
    assert blk["resumed_snapshot_commit"] == SNAP_HEAD
    assert blk["resumed_snapshot_parent"] == SNAP_PARENT
    assert blk["resumed_snapshot_chain_base"] == SNAP_BASE
    assert all(v is False for v in blk["posture"].values())
    refs = st["evidence_refs"]
    assert st["evidence_refs_n"] == len(refs)
    assert all((REPO / r).is_file() for r in refs)
    # inherited omissions closed additively
    for p in ("reports/evaluation/OPERATIONAL_RESUME_50456253190_AUDIT_READY.md",
              "results/evaluation/operational_resume_50456253190/verification_50457330560.json",
              "results/evaluation/operational_resume_50456253190/nested_evidence_refs_50456253190_post.json",
              "results/evaluation/operational_resume_50456253190/state_integrity_gate_50457330560_post.json",
              "results/evaluation/operational_resume_50456253190/state_update_50457330560_post.json",
              "results/evaluation/operational_resume_50456253190/state_validation_50457330560_post.json",
              "results/evaluation/operational_resume_50456253190/write_scope_50457330560_post.json"):
        assert p in refs, p
    # prior state untouched additively
    assert "operational_resume_50456253190" in st
    assert "operational_resume_50451397349" in st
    assert st["evidence_refs_added_count_50457330560"] == 84


def test_report_carries_corrections_and_bounded_hold() -> None:
    p = REPO / f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md"
    txt = p.read_text(encoding="utf-8")
    for tok in ("NOT_YET_DISCRIMINATING", "PENDING_INDEPENDENT_AUDIT",
                "TEAM_RUN_LANE_CYCLE_FAILURE_SNAPSHOT_PERSISTED",
                "TEAM_SNAPSHOT_VALID_AUDIT_STEP5_FAILURE",
                RESUMED, RUN, CHAIN_PREV, PRODUCER,
                "LEX_ZERO_DELTA_REPAIR", "exit code 67",
                "LEX_WORK_QUANTUM_EXPIRED", "exit code 78",
                "46/46", "no gate authored", "no_serve_verdict_issued",
                "posture flags false", "HTTP 403", "step 5"):
        assert tok in txt, f"report missing token: {tok}"
    assert "39965089504" not in txt
    for sha in FROZEN_BARS.values():
        assert sha in txt, f"report missing frozen bar sha: {sha}"
