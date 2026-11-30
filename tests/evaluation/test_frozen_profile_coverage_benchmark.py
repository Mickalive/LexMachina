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
import tempfile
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
    # Operational-resume repair 46355907631: `_frz()` returns a dict, so calling
    # it as `frz()` was a TEST defect, not a pin drift. Strip the same `repo:`
    # path label the instrument strips in its disclosed PATCH 1; otherwise the
    # repo rubric pin is looked up at a non-existent `repo:`-prefixed path.
    # No frozen file, digest, threshold or population is edited here.
    for rel, expected in frz["expected_pins_before_execution"].items():
        if rel.endswith("@ head"):
            continue
        if rel.startswith("mount:"):
            path = mount / rel[6:]
        elif rel.startswith("repo:"):
            path = REPO_ROOT / rel[5:]
        else:
            path = REPO_ROOT / rel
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
    # Operational-resume repair 46355907631: the old assertion required the
    # string '40258497460' inside this VERBATIM field, but that run id belongs
    # to a different hypothesis block (item_2_baselines_REFERENCE) and never
    # appeared in the pre-scope disclosure of THIS frozen spec. Assert three
    # substrings that ARE present verbatim in the frozen field instead: the
    # accepted audit gate that was inspected, the no-pre-execution-outcome
    # statement, and the no-network statement. This strengthens the disclosure
    # test without touching the frozen bytes.
    assert "results/audit/product/CYCLE_40284658455_GATE.json (gate=PASS, safe_to_integrate=true, required_fixes=[])" in d
    assert "no resolution outcome, no coverage class, no set relation and no verdict of this run was observed before the freeze" in d
    assert "No network call of any kind is made by this instrument" in d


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
MEASUREMENT_FIELDS = ("verdict", "exit_code", "hypothesis_checks", "item_2_status",
                      "item_2_leg_status", "success_criteria_REPORT_ONLY", "controls")


def test_end_to_end_record_is_regenerated_and_is_stable():
    """Regenerate into SCRATCH dirs only.

    Operational-resume repair 46355907631: the previous version re-ran the
    instrument with default output paths, so the test itself overwrote the
    committed claim-bearing record/report (new timestamp and a host-dependent
    numeric_environment). A validation test must never mutate the evidence it
    validates. Both regeneration runs now go to a TemporaryDirectory; the
    measurement fields are compared across the two scratch runs AND against the
    canonical committed record, and the canonical bytes are proven unchanged.
    """
    canonical = _record()
    canonical_report = REPO_ROOT / "reports/evaluation/FROZEN_PROFILE_COVERAGE_BENCHMARK_46351043072.md"
    canonical_record_path = REPO_ROOT / "results/evaluation/frozen_profile_coverage_benchmark/46351043072.json"
    before = {p: _sha(p) for p in (canonical_record_path, canonical_report)}

    with tempfile.TemporaryDirectory(prefix="lex_fpcb_resume_") as td:
        out_dir = Path(td) / "results"
        report_dir = Path(td) / "reports"
        cmd = [sys.executable, "-m", "evaluation.frozen_profile_coverage_benchmark",
               "--run-id", "46351043072", "--hypothesis", HYP_REL, "--freeze", FRZ_REL,
               "--out-dir", str(out_dir), "--report-dir", str(report_dir)]
        scratch_record = out_dir / "46351043072.json"
        scratch_report = report_dir / "FROZEN_PROFILE_COVERAGE_BENCHMARK_46351043072.md"

        proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True,
                              timeout=900)
        assert scratch_record.is_file(), (proc.returncode, proc.stderr[-4000:])
        rec = json.loads(scratch_record.read_text(encoding="utf-8"))
        assert proc.returncode == rec["exit_code"], (proc.returncode, proc.stdout[-4000:],
                                                     proc.stderr[-4000:])
        assert scratch_report.is_file()
        body = scratch_report.read_text(encoding="utf-8")
        assert "Profile coverage over the shipped query set" in body
        assert "39319405429" in body or "NOT re-run" in body

        # Host/timestamp fields are intentionally NOT compared: the committed
        # record was produced in the producer image (numpy 2.5.5), this resume
        # image has no numeric stack. Every measurement field must agree.
        for key in MEASUREMENT_FIELDS:
            assert rec[key] == canonical[key], key
        assert rec["profile_coverage"]["set_relations_REQUIREMENT_16"] == \
            canonical["profile_coverage"]["set_relations_REQUIREMENT_16"]

        first = rec
        proc2 = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True,
                               timeout=900)
        second = json.loads(scratch_record.read_text(encoding="utf-8"))
        for key in MEASUREMENT_FIELDS:
            assert first[key] == second[key], key
        assert first["profile_coverage"]["set_relations_REQUIREMENT_16"] == \
            second["profile_coverage"]["set_relations_REQUIREMENT_16"]
        assert proc2.returncode == second["exit_code"]

    after = {p: _sha(p) for p in (canonical_record_path, canonical_report)}
    assert before == after, "validation test mutated committed claim-bearing bytes"
