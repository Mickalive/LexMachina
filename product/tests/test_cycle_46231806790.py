"""Run 46231806790 — operational resume, stale-span incumbent fix, audit readiness.

This file owns the run-specific regressions so the published MVP core-suite
counts in ``test_cycle_40154120551.py`` and the evidence-ref counts in
``test_cycle_40143042888.py`` remain untouched.  It reports only: no gate, no
serve verdict, no packet admission and no owner-session claim is made here.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(ROOT / "product")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product import state_contract as sc  # noqa: E402
from product.query import counter_evidence_span as ces  # noqa: E402

RUN = "46231806790"
STATE = ROOT / "state" / "product.json"
SOURCE = ROOT / "product" / "query" / "counter_evidence_span.py"
PROBE = ROOT / "results" / "product" / "regeneration" / f"CYCLE_{RUN}_probe.json"
DIAG = (ROOT / "results" / "product" / "orchestration"
        / "CYCLE_46231640262_resume_diagnosis.json")
RAW = (ROOT / "results" / "product" / "orchestration"
       / "CYCLE_46231640262_run_jobs_raw.json")
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{RUN}_GATE.json"
SOUND = (
    "results/product/offline_slice/20261023T121512Z/corporate-criminal-liability.bundle.json",
    "bstger_SK.2023.49",
)


def _load(rel: str | Path) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _apply(doc: dict) -> dict:
    """The shipped call signature (qid from bundle provenance, default env)."""
    return ces.apply_verified_span_selection(
        copy.deepcopy(doc), qid=(doc.get("provenance") or {}).get("qid")
    )


def test_stale_abstention_span_record_cannot_shield_a_defective_incumbent():
    """A span record is audit history; the frozen D1-D4 predicates decide soundness.

    The committed rent-default row ``gr_gerichte_ERZ 2010 25`` carries a D2
    letterhead incumbent plus a stale ``selected=false / pivot_absent`` span
    record.  With the no-frozen-anchor-profile bundle as the base, the old sweep
    skipped that row entirely and left defective evidence verified.
    """
    base = _load("results/product/offline_slice/40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json")
    donor = _load("results/product/offline_slice/20261024T142517Z/rent-default.bundle.json")
    sound_doc = _load(SOUND[0])
    did = "gr_gerichte_ERZ 2010 25"
    stale = copy.deepcopy(next(d for d in donor["decisions"] if d.get("decision_id") == did))
    sound = copy.deepcopy(next(d for d in sound_doc["decisions"] if d.get("decision_id") == SOUND[1]))
    assert stale.get("counter_evidence_verified") is True
    assert ces.frozen_content_defects(str(stale.get("counter_evidence") or ""), stale) == [
        "D2_letterhead_zone"]
    assert (stale.get("counter_evidence_span") or {}).get("selected") is False

    bundle = copy.deepcopy(base)
    bundle["decisions"].extend([stale, sound])
    before_geo = {d["decision_id"]: (d.get("x"), d.get("y"), d.get("cluster_id"))
                  for d in bundle["decisions"]}
    out = _apply(bundle)
    prov = out["provenance"]["counter_evidence_span"]
    assert prov["applied"] is False
    assert prov["reason"] == "no_frozen_anchor_profile_for_query"
    assert prov["content_filter_applied"] is True
    assert prov["n_downgraded"] == 1
    assert prov["downgraded_ids"] == [did]

    rec = prov["downgrades"][0]
    assert rec["leg"] == "incumbent_sweep"
    assert rec["reason_code"] == "d2_letterhead_zone"
    assert rec["defects"] == ["D2_letterhead_zone"]
    assert rec["before"]["counter_evidence_verified"] is True
    assert rec["after"]["counter_evidence_verified"] is False
    assert rec["span_record"]["selected"] is False
    assert rec["span_record"]["reason_code"] == "pivot_absent"

    after = {d.get("decision_id"): d for d in out["decisions"]}
    assert after[did]["counter_evidence_verified"] is False
    assert after[did]["counter_evidence_unevidenced"] is True
    assert after[did]["counter_evidence_unevidenced_reason"] == "d2_letterhead_zone"
    assert after[SOUND[1]]["counter_evidence_verified"] is True, (
        "the known sound row must never be a false rejection")
    assert ces.frozen_content_defects(
        str(after[SOUND[1]].get("counter_evidence") or ""), after[SOUND[1]]) == []
    assert {d.get("decision_id"): (d.get("x"), d.get("y"), d.get("cluster_id"))
            for d in out["decisions"]} == before_geo
    for row in out["decisions"]:
        if row.get("counter_evidence_verified") is True:
            assert ces.frozen_content_defects(
                str(row.get("counter_evidence") or ""), row) == []


def test_frozen_confirmed_span_record_is_not_falsely_rejected_by_the_sweep():
    """Selected spans are re-checked with the same predicates; clean ones survive."""
    doc = _load("results/product/offline_slice/20261024T142517Z/rent-default.bundle.json")
    did = "gr_gerichte_ERZ 2010 25"
    row = next(d for d in doc["decisions"] if d.get("decision_id") == did)
    clean = copy.deepcopy(row)
    ev = "Selon l'art. 337 CO, le licenciement immediat suppose un juste motif grave."
    clean["language"] = "fr"
    clean["counter_evidence"] = ev
    clean["snippet"] = "Intro. " + ev + " Suite."
    clean["full_text"] = ""
    clean.pop("counter_evidence_unevidenced", None)
    clean.pop("counter_evidence_unevidenced_reason", None)
    clean["counter_evidence_verified"] = True
    clean["counter_evidence_span"] = {
        "version": "counter_span_selection/1", "selected": True, "verified": True,
        "reason_code": "supported_existing_span", "quote": ev, "field": "snippet",
    }
    assert ces.passes_content_filter(ev, clean)[0] is True
    bundle = copy.deepcopy(doc)
    bundle["decisions"] = [clean]
    out = _apply(bundle)
    prov = out["provenance"]["counter_evidence_span"]
    after = out["decisions"][0]
    assert after["counter_evidence_verified"] is True
    assert after["counter_evidence"] == ev
    assert not [r for r in prov.get("downgrades", []) if r["decision_id"] == did]


def test_source_no_longer_has_the_blanket_span_record_skip():
    src = SOURCE.read_text(encoding="utf-8")
    assert 'if d.get("counter_evidence_span"):\n                continue' not in src
    assert "record[\"span_record\"]" in src
    assert '"leg": "incumbent_sweep"' in src


def test_regeneration_probe_reports_the_fixed_path_family():
    d = _load(PROBE)
    assert d["schema"] == "product-regeneration-probe/1"
    assert str(d["run_id"]) == RUN
    assert d["direction_version"] == 68
    assert d["success_rule_met"] is True
    assert all(d["checks"].values())
    assert len(d["inputs"]["regenerated_bundles"]) == 5
    assert d["accepted_family_baseline_totals"]["n_bundles"] == 49
    assert d["accepted_family_baseline_totals"]["n_verified_defective"] == 0
    fam = d["regenerated_family"]
    totals = fam["totals"]
    assert totals["n_bundles"] == 5
    assert totals["n_decisions"] == 500
    assert totals["n_verified"] == 9
    assert totals["n_verified_defective"] == 0
    assert totals["defect_histogram"] == {
        "D1_empty_evidence": 0, "D2_letterhead_zone": 0,
        "D3_markup_residue": 0, "D4_language_marker_mismatch": 0}
    assert all(b["fixed_path_family"] is True for b in fam["bundles"])
    pv = d["packet_v3_reemission"]
    assert all(pv["checks"].values())
    assert pv["totals"]["current_guarded"] == pv["totals"]["accepted_guarded"]
    assert pv["totals"]["current_unguarded"] == pv["totals"]["accepted_unguarded"]
    assert pv["totals"]["current_guarded"]["yield"] == 0.05
    assert pv["totals"]["current_unguarded"]["yield"] == 0.3
    assert pv["v68_rejection_effect_on_v3"]["total_downgrades"] == 0
    replay = d["stale_span_replay"]
    assert replay["before_verified"] is True and replay["after_verified"] is False
    assert replay["n_downgraded"] == 1
    assert replay["sound_row_after_verified"] is True
    assert replay["per_row_record"]["span_record"]["reason_code"] == "pivot_absent"
    for p in d["inputs"]["regenerated_bundles"]:
        assert (ROOT / p["path"]).is_file()
        assert hashlib.sha256((ROOT / p["path"]).read_bytes()).hexdigest() == p["sha256"]


def test_four_defective_rows_and_the_sound_row_are_reported_per_row():
    block = _load(PROBE)["per_row_before_after"]
    rows = block["rows"]
    expected = {
        "gr_gerichte_ERZ 2010 25": (["D2_letterhead_zone"], "pivot_absent"),
        "bge_BGE_110_II_391": (["D2_letterhead_zone"], "pivot_absent"),
        "ge_gerichte_CAPH_107_2004": (["D3_markup_residue"], "d3_markup_residue"),
        "bge_BGE_121_III_260": (
            ["D3_markup_residue", "D4_language_marker_mismatch"], "no_intent_marker"),
        SOUND[1]: ([], None),
    }
    assert {r["decision_id"] for r in rows} == set(expected)
    assert block["all_four_before_verified"] is True
    assert block["all_four_after_unevidenced"] is True
    assert block["sound_row_stays_verified"] is True
    assert block["false_reject_count"] == 0
    for row in rows:
        defects, reason = expected[row["decision_id"]]
        assert row["before"]["counter_evidence_verified"] is True
        assert row["before"]["defects"] == defects
        assert row["after"]["reason_code"] == reason
        assert row["after"]["defects"] == defects
        assert row["after"]["counter_evidence_verified"] is (not bool(defects))


def test_orchestration_failure_is_classified_without_an_invented_mechanism():
    diag = _load(DIAG)
    raw = _load(RAW)
    assert diag["run_id"] == "46231640262"
    assert diag["orchestration"]["classification"] == (
        "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE")
    assert diag["orchestration"]["team"]["failed_step"] == "Run lane cycle"
    assert diag["orchestration"]["team"]["team_snapshot_persisted"] is True
    assert diag["durable_delta"]["classification"] == "ZERO_DURABLE_DELTA"
    assert diag["adjudication"]["status"] == "UNADJUDICATED"
    assert diag["orchestration"]["mechanism"]["status"] == "UNOBSERVED"
    assert diag["orchestration"]["mechanism"]["logs_available"] is False
    assert diag["orchestration"]["observed_failure"]["quantum_expired"] is False
    assert raw["run"]["id"] == 46231640262
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    profile_src = (ROOT / "product" / "audit_readiness.py").read_text(encoding="utf-8")
    assert '"46231806790": {' in profile_src
    assert '"mechanism_kind": "unobserved_with_raw"' in profile_src
    assert '"predecessor_run_id": "40284658455"' in profile_src


def test_state_records_this_run_advances_the_pointer_and_stays_fail_closed():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["current_cycle_run_id"] == int(RUN)
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")
    assert sc.accepted_pointer_evidence(st)["problems"] == []
    sup = st["accepted_run_supersession"]
    assert "CYCLE_40269774540 / 5adaa66d" in sup
    assert "40100397058 predates this accepted chain" in sup
    block = st["cycle_46231806790"]
    assert block["no_gate_minted"] is True
    assert block["accepted_pointer"]["gate_sha256"]
    assert block["posture"] == {
        "human_gate_ready": False, "machine_gate_ready": False,
        "packet_admitted": False, "ready_for_owner_session": False}
    for key in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                "ready_for_owner_session"):
        assert st[key] is False
    assert st["continue_recommended"] is True
    assert st["owner_decision_required"] is False
    history = {str(row["run_id"]): row for row in st["run_history"]}
    assert history["46231640262"]["status"].startswith("TEAM_JOB_LANE_CYCLE_STEP_FAILED")
    assert history[RUN]["status"].startswith("OPERATIONAL_RESUME_P0_GAP_FIX")
    assert not GATE.exists()
    assert not re.search(rf"CYCLE_{RUN}_GATE\.json", json.dumps(st))
