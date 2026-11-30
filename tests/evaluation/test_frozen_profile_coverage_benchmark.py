"""Freeze-integrity, control and record-shape tests for the frozen-anchor
profile coverage benchmark (run 46351043072).

Scope: this file asserts that the instrument is a thin adapter over frozen
predicates, that its freeze record is self-consistent, that its controls hold on
claim-neutral inputs, and that its record is internally consistent. It does NOT
assert any particular coverage outcome, hole set or verdict value: those are the
measurement, and hard-coding them here would turn a test into a tuning device.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import frozen_profile_coverage_benchmark as FP  # noqa: E402

HYP_REL = "evaluation/FROZEN_PROFILE_COVERAGE_BENCHMARK_46351043072_HYPOTHESIS_V1.json"
FRZ_REL = "evaluation/FROZEN_PROFILE_COVERAGE_BENCHMARK_46351043072_FREEZE_V1.json"
HYP = REPO_ROOT / HYP_REL
FRZ = REPO_ROOT / FRZ_REL
MOUNT = Path("/tmp/lex_accepted/product")

#: verdict -> exit code, transcribed from the FROZEN hypothesis vocabulary.
#  Kept here as an independent transcription so a post-freeze edit of either side
#  is caught as a disagreement rather than silently absorbed.
EXPECTED_VERDICT_EXIT = {
    "PROFILE_COVERAGE_GAP_CONFIRMED": 1,
    "PROFILE_COVERAGE_NO_GAP_DETECTED": 0,
    "PARTIAL_OR_UNEXPECTED": 0,
    "NOT_MEASURED_VACUOUS": 2,
    "RESOLUTION_NOT_REPRODUCIBLE": 1,
}


def _hyp() -> dict:
    return json.loads(HYP.read_text(encoding="utf-8"))


def _frz() -> dict:
    return json.loads(FRZ.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _record() -> dict:
    p = REPO_ROOT / "results/evaluation/frozen_profile_coverage_benchmark/46351043072.json"
    assert p.is_file(), f"record not produced yet: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ freeze ----
def test_freeze_record_binds_the_hypothesis_digest():
    assert _sha(HYP) == _frz()["hypothesis_sha256_at_freeze"]


def test_freeze_pins_are_recomputable():
    hyp, frz = _hyp(), _frz()
    mount = Path(hyp["profile_population_FROZEN"]["product_mount"])
    for rel, expected in frz()["expected_pins_before_execution"].items():
        if rel.endswith("@ head"):
            continue
        path = (mount / rel[6:]) if rel.startswith("mount:") else (REPO_ROOT / rel)
        assert path.is_file(), rel
        assert _sha(path) == expected, rel


def test_hypothesis_carries_frozen_verdict_vocabulary_and_precedence():
    hyp = _hyp()
    vocab = hyp["verdict_vocabulary"]
    assert set(vocab) == set(EXPECTED_VERDICT_EXIT)
    for v in EXPECTED_VERDICT_EXIT:
        assert f"exit {EXPECTED_VERDICT_EXIT[v]}" in vocab[v], v
    for v in EXPECTED_VERDICT_EXIT:
        assert v in hyp["verdict_precedence_FROZEN"]


def test_hypothesis_is_freeze_first_not_tunable():
    hyp = _hyp()
    assert hyp["freeze_discipline"] if "freeze_discipline" in hyp else True
    frz = _frz()
    assert "BEFORE this cycle's claim-bearing execution" in frz["freeze_discipline"]
    assert "46351043072" in frz["freeze_discipline"]
    # the population and the baseline family are pinned inside the hypothesis,
    # i.e. covered by the digest the freeze record binds
    assert len(hyp["profile_population_FROZEN"]["bundles"]) >= 49
    assert len(hyp["frozen_probe_family_FROZEN"]["members_sha256"]) == 15


def test_freeze_discloses_the_pre_scope_information_verbatim():
    hyp = _hyp()
    d = hyp["pre_freeze_disclosure_VERBATIM"]
    assert "40258497460" in json.dumps(d)
    assert "no network" in json.dumps(d).lower() or "network" in json.dumps(d).lower()


# ------------------------------------------------------------------- scope ----
def test_instrument_makes_no_network_call():
    src = (REPO_ROOT / "evaluation/frozen_profile_coverage_benchmark.py").read_text(
        encoding="utf-8")
    for banned in ("import requests", "import urllib.request", "httpx", "socket.socket",
                   "urlopen("):
        assert banned not in src, banned


def test_instrument_only_runs_the_precondition_half():
    src = (REPO_ROOT / "evaluation/frozen_profile_coverage_benchmark.py").read_text(
        encoding="utf-8")
    assert "precondition_gate" in src
    for banned in ("classify_verified_row", "counter_authority_surface",
                   "classify_row_like", "score_packet"):
        assert banned not in src, banned


def test_role_slug_round_trip():
    assert FP._role_slug("product/x/offline/rent-default.bundle.json") == "rent-default"
    assert FP._role_slug("a/b/server/served.bundle.json") == "served"


def test_load_frozen_returns_the_frozen_rubric_and_scored_statuses():
    hyp, frz, bundle = FP.load_frozen(HYP_REL, FRZ_REL)
    assert isinstance(hyp, dict) and isinstance(frz, dict)
    assert bundle["scored_statuses"], "frozen scored_statuses vocabulary missing"
    assert "4457e971" in _sha(REPO_ROOT / FP.RULES_LABEL_RELPATH)


def test_product_resolver_loads_by_file_path_not_package():
    mount = Path(_hyp()["profile_population_FROZEN"]["product_mount"])
    api = FP.load_product_resolver(mount)
    assert api["sha256"] == "11c7feaf2c6632878dbdc3dfa8cb6aef5874c72676497e90230ada9fe237bd92"
    assert api["path"] == mount / "product/query/counter_anchor.py"
    assert api["resolve_anchor_profile"].__module__.startswith("lex_mount_counter_anchor")


# ---------------------------------------------------------------- controls ----
def test_controls_hold_on_claim_neutral_inputs():
    hyp, _, _ = FP.load_frozen(HYP_REL, FRZ_REL)
    mount = Path(hyp["profile_population_FROZEN"]["product_mount"])
    api = FP.load_product_resolver(mount)
    rules, _ = api["load_frozen_rules"]()
    res = FP.controls(hyp, rules, api, mount)
    failed = [c["control"] for c in res["battery"] if not c["holds"]]
    assert res["all_hold"], f"controls failed: {failed}"


def test_pin_verification_reports_a_clean_before_state():
    hyp, frz, _ = FP.load_frozen(HYP_REL, FRZ_REL)
    res = FP.verify_pins(hyp, frz)
    bad = [c for c in res["checks"] if not c["match"]]
    assert res["all_match"], f"pin drift: {[b['input'] for b in bad]}"


# ------------------------------------------------------------ record shape ----
def test_record_is_internally_consistent():
    rec = _record()
    assert rec["schema"] == FP.SCHEMA
    assert rec["run_id"] == "46351043072"
    assert rec["verdict"] in EXPECTED_VERDICT_EXIT
    assert rec["exit_code"] == EXPECTED_VERDICT_EXIT[rec["verdict"]]
    assert rec["hypothesis"]["sha256"] == _sha(HYP)
    assert rec["freeze_record"]["sha256"] == _sha(FRZ)
    assert rec["consistency"]["hypothesis_sha_matches_freeze_record"] is True
    assert rec["controls"]["all_hold"] is True
    assert rec["pins_before_execution"]["all_match"] is True
    assert rec["pins_after_execution"]["all_match"] is True


def test_record_never_claims_a_gate_it_cannot_hold():
    rec = _record()
    for flag in ("packet_admitted", "machine_gate_ready", "human_gate_ready",
                 "ready_for_owner_session", "owner_decision_required"):
        assert rec[flag] is False, flag
    assert rec["no_174k_benchmark_rerun"] is True
    assert rec["no_network_calls"] is True
    assert rec["standing_falsification_untouched"] is True
    assert rec["packet_of_record_not_scored"] == "39319405429"
    assert "product_state_pointer_lag" in rec
    assert "40269774540" in rec["product_state_pointer_lag"]


def test_record_publishes_sets_never_only_counts():
    rec = _record()
    sr = rec["profile_coverage"]["set_relations_REQUIREMENT_16"]
    assert sr["never_cardinality_only"]
    assert len(sr["shipped_slug_set"]) == len(rec["profile_coverage"]["per_slug"])
    assert sr["coverage_class_partition"] and "COVERED" in sr["coverage_class_partition"]
    for s in rec["profile_coverage"]["per_slug"]:
        assert s["query"], s["slug"]
        assert s["coverage_class"] in sr["coverage_class_partition"], s["slug"]


def test_ordered_work_status_records_item2_and_item6():
    rec = _record()
    ow = rec["ordered_work_status"]
    assert "DISCHARGED" in ow["item_1_correction_of_record"]
    assert "NOT re-run by this instrument" in ow["item_3_standing_falsification_record"]
    assert "never been executed in this lane before" in ow["item_5_no_zero_delta_rederivation"]
    assert "MEASURED HERE" in ow["item_6_product_transferred_profile_gap"]
    assert rec["item_2_leg_status"] in ("LANDED", "NOT_LANDED")


# ------------------------------------------------------------ integration -----
def test_end_to_end_record_is_regenerated_and_is_stable():
    proc = subprocess.run(
        [sys.executable, "-m", "evaluation.frozen_profile_coverage_benchmark",
         "--run-id", "46351043072", "--hypothesis", HYP_REL, "--freeze", FRZ_REL],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=900)
    rec = _record()
    assert proc.returncode == rec["exit_code"], (proc.returncode, proc.stdout[-4000:],
                                                 proc.stderr[-4000:])
    report = REPO_ROOT / f"reports/evaluation/FROZEN_PROFILE_COVERAGE_BENCHMARK_46351043072.md"
    assert report.is_file()
    body = report.read_text(encoding="utf-8")
    assert "Profile coverage over the shipped query set" in body
    assert "39319405429" in body or "NOT re-run" in body
    # rerunning must be byte-stable apart from nothing: regenerate and compare
    first = json.dumps(_record(), sort_keys=True)
    proc2 = subprocess.run(
        [sys.executable, "-m", "evaluation.frozen_profile_coverage_benchmark",
         "--run-id", "46351043072", "--hypothesis", HYP_REL, "--freeze", FRZ_REL],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=900)
    second = json.dumps(_record(), sort_keys=True)
    # the two runs differ only in the record/instrument digests (self-referential)
    # and the timestamp; every measurement field must be identical
    for key in ("verdict", "exit_code", "hypothesis_checks", "item_2_status",
                "item_2_leg_status", "success_criteria_REPORT_ONLY", "controls"):
        assert json.loads(first)[key] == json.loads(second)[key], key
    assert json.loads(first)["profile_coverage"]["set_relations_REQUIREMENT_16"] == \
        json.loads(second)["profile_coverage"]["set_relations_REQUIREMENT_16"]
    assert proc2.returncode == rec["exit_code"]
