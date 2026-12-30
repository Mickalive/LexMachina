import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "52660659612"
RESUMED_RUN_ID = "52658875881"
PREDECESSOR_RUN_ID = "52652268852"
DIAG = ROOT / "results/product/orchestration/CYCLE_52658875881_resume_diagnosis.json"
DOSSIER = ROOT / f"results/product/audit_readiness/CYCLE_{RUN_ID}_audit_readiness.json"
REPORT = ROOT / f"reports/product/CYCLE_{RUN_ID}.md"
STATE = ROOT / "state/product.json"
PREDECESSOR_PROXIMITY_PROBE = ROOT / "results/product/proximity/CYCLE_52652268852.json"
PROXIMITY_PROBE = ROOT / "results/product/proximity/CYCLE_52660659612.json"
PAGE = ROOT / "product/static/query.html"
FIXTURE = ROOT / "results/product/CYCLE_fixture_bundle.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_resume_diagnosis_classifies_cache_churn_no_gate_unadjudicated():
    rec = _load(DIAG)
    assert rec["run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["durable_delta"]["classification"] == "CACHE_CHURN_ONLY_COMMITTED_DELTA"
    assert rec["durable_delta"]["changed_files_non_cache"] == 0
    assert rec["durable_delta"]["changed_files_cache"] == 30
    assert rec["adjudication"]["status"] == "UNADJUDICATED"
    assert rec["adjudication"]["audit"]["gate_file_present"] is False
    assert rec["adjudication"]["accept"]["accept_commit"] is None
    # no product deliverable in the delta
    sample = " ".join(rec["durable_delta"].get("changed_paths_sample", []))
    assert "results/product/query_cache/" in sample
    assert "product/static/query.html" not in sample
    assert "state/product.json" not in sample


def test_predecessor_proximity_deliverable_still_green():
    # predecessor probe artifact still internally consistent
    prev = _load(PREDECESSOR_PROXIMITY_PROBE)
    assert prev["failed_invariants"] == []
    # this cycle's probe artifact: 21 invariants incl. counter-authority cue
    rec = _load(PROXIMITY_PROBE)
    assert rec["failed_invariants"] == []
    assert len(rec["invariants"]) >= 21
    assert rec["states"]["counter_badge_check"]["errors"] == 0
    assert rec["states"]["counter_badge_check"]["checked_rows"] >= 6
    assert rec["states"]["fetch_calls"] == 0
    assert rec["states"]["mutation"] == {
        "decisions_unchanged": True, "geometry_unchanged": True}
    inv = rec["invariants"]
    for name in ("distances_match_bundle_coordinates", "shared_terms_genuinely_shared",
                 "hop_opens_neighbour_detail", "cached_reopen_not_slower_than_5x",
                 "no_network", "no_bundle_mutation"):
        assert inv.get(name) is True, name
    st = rec.get("states", {})
    assert len(st.get("neighbor_ids", [])) >= 3
    assert st.get("cached_reopen_ms") is not None
    # fresh probe run against the shipped page
    r = subprocess.run(["node", "product/proximity_probe.js", str(FIXTURE)],
                       cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    fresh = json.loads(r.stdout)
    assert fresh["failed_invariants"] == []
    inv2 = fresh["invariants"]
    assert inv2.get("distances_match_bundle_coordinates") is True
    assert inv2.get("hop_opens_neighbour_detail") is True
    assert inv2.get("counter_neighbour_badge_accurate") is True
    assert inv2.get("counter_neighbour_badge_observed") is True


def test_page_contract_still_passes():
    r = subprocess.run(["node", "product/verify_query_page.js", str(FIXTURE)],
                       cwd=str(ROOT), capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    # +10 retrieval-provenance assertions at cycle 52665430900 (98 -> 108);
    # the 98 that this module originally pinned are a subset and still run.
    assert "PASS 108 assertions" in r.stdout


def test_state_records_resume_and_preserves_fail_closed_posture():
    st = _load(STATE)
    assert st["lane"] == "product"
    assert st["direction_version"] == 68
    assert st["continue_recommended"] is True
    assert st["human_gate_ready"] is False
    assert st["machine_gate_ready"] is False
    assert st["packet_admitted"] is False
    assert st["ready_for_owner_session"] is False
    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"] == "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83"
    block = st["cycle_52660659612_operational_resume"]
    assert block["run_id"] == RUN_ID
    assert block["resumed_run_id"] == RESUMED_RUN_ID
    assert block["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert block["classification"] == "CACHE_CHURN_ONLY_COMMITTED_DELTA"
    assert block["adjudication"] == "UNADJUDICATED"
    assert block["audit_gate_written"] is False
    assert block["gate_verdict"] is None
    # preserved predecessor deliverable named
    assert "52652268852" in json.dumps(block["preserved_deliverable"])
    # no gate file
    assert not (ROOT / "results/audit/product/CYCLE_52660659612_GATE.json").exists()
    assert not (ROOT / "results/audit/product/CYCLE_52658875881_GATE.json").exists()


def test_report_and_dossier_exist_and_are_coherent():
    report = REPORT.read_text(encoding="utf-8")
    for needle in ["52658875881", "52652268852", "CACHE_CHURN_ONLY", "UNADJUDICATED",
                   "no gate", "human_gate_ready", "continue_recommended"]:
        assert needle.lower() in report.lower(), needle
    # dossier may be written after test in the cycle; if present it must agree
    if DOSSIER.exists():
        d = _load(DOSSIER)
        assert d["overall_status"] == "PASS"
        assert d["run_id"] == RUN_ID
        assert d["resumed_run_id"] == RESUMED_RUN_ID


def test_no_audit_namespace_written():
    # producer must not write auditor-owned gate
    assert not (ROOT / "results/audit/product/CYCLE_52660659612_GATE.json").exists()


def test_counter_neighbour_cue_is_display_only_and_frozen_status_derived():
    html = PAGE.read_text(encoding="utf-8")
    assert "contre-autorité étayée" in html
    assert "contre-autorité non étayée" in html
    # cue uses its own proximity styling, not the row's confident status pill
    assert 'pill red prox-counter' not in html
    assert 'prox-counter prox-counter-un' in html
    assert "counterEvidenced(nr)" in html
    assert "isCounter(nr)" in html
