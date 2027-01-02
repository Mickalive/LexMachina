"""Operational resume of run 53241185772 — diagnosis + filter match list leg.

Run 53241185772's producer (team job) succeeded: state validation and
write-scope steps passed and it persisted snapshot `83531e0b` (one committed
9-file delta over `a01720e9`: the reveal→map landing leg).  The independent
audit job then failed at the `Independent audit` step after 16 s; the
gate-reader and persist steps were skipped, job logs are HTTP 403, so the
mechanism stays UNOBSERVED, no audit ref and no gate exist, and the snapshot
is UNADJUDICATED.

This module pins the resume's claims from committed bytes only:

1. **Diagnosis** - classification `AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE`
   from the committed public run/jobs snapshot; mechanism `UNOBSERVED` (403
   logs, no quantum, no exit code invented); no gate, no audit ref, no accept
   commit.
2. **Durable delta** - snapshot `83531e0b` is a real committed 9-file delta
   over predecessor `a01720e9`, not a zero-delta persist.
3. **Prior deliverable re-verified** - the reveal→map landing leg (6/6 probe
   invariants), map view control (10/10) and page contract stay green.
4. **This cycle's runnable delta** - the toolbar filter now enumerates its
   matches ("search within current result set", QUERY_MAP_MVP §9) from the
   very PTS draw() paints, one click from the decision panel;
   `filter_match_list_probe.js` pins 8 invariants on synthetic + fixture +
   four offline slices with a discrimination control that removes the one
   render call.
5. **Posture** - no gate written, no audit namespace touched, accepted pointer
   unchanged with both halves, fail-closed flags false, direction v68.

No network, no LLM, no frozen bar scored, no gate minted or adjudication made.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.state_contract import accepted_pointer_evidence  # noqa: E402

RUN = "53242568284"
SNAPSHOT_RUN = "53241185772"
PREDECESSOR_RUN = "53236763303"
SNAPSHOT_HEAD = "83531e0bf20fec2a428ffda2876fa1ea7b96040b"
PREDECESSOR_HEAD = "a01720e9667f93c6fa98ead98a271d1db8e5c744"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{RUN}_audit_readiness.json")
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
ARTIFACT = ROOT / "results" / "product" / "filter_match_list" / f"CYCLE_{RUN}.json"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE = PRODUCT / "filter_match_list_probe.js"
NODE = shutil.which("node")
SLICES = sorted((ROOT / "results" / "product" / "offline_slice").glob("40247189361-*/*.bundle.json"))

MATCH_LIST_INVARIANTS = [
    "no_list_without_filter",
    "filter_names_exact_matches",
    "hit_opens_the_detail_panel",
    "list_agrees_with_map_count",
    "neutral_filter_clears_list",
    "empty_result_disclosure",
    "truncation_disclosure",
    "filter_preserves_bundle_bytes",
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/filter_match_list_probe.js unavailable",
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _node(args: list[str], *, expect_ok: bool = True) -> dict:
    proc = subprocess.run([NODE, *args], capture_output=True, text=True,
                          cwd=str(ROOT), timeout=300)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode == 1, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_resume_diagnosis_classifies_audit_step_failure_without_inventing_a_mechanism():
    diag = _load(DIAG)
    orch = diag["orchestration"]
    assert diag["schema"] == "product-resume-snapshot-diagnosis/1"
    assert diag["run_id"] == SNAPSHOT_RUN
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN
    assert orch["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    team = orch["team"]
    assert team["conclusion"] == "success"
    assert team["team_snapshot_persisted"] is True
    assert team["producer_state_validation_step_conclusion"] == "success"
    assert team["write_scope_step_conclusion"] == "success"
    audit = orch["audit"]
    assert audit["conclusion"] == "failure"
    assert audit["failed_step"] == "Independent audit"
    assert audit["independent_audit_step_seconds"] == 16.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] is None
    assert orch["integrate"]["conclusion"] == "skipped"
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["audit"]["failed_step"] == "Independent audit"


def test_raw_snapshot_records_the_audit_step_and_unavailable_logs():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53241185772
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["resilience"]["conclusion"] == "success"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"
    team_steps = {s["name"]: s for s in jobs["team"]["steps"]}
    assert team_steps["Validate active MVP producer state"]["conclusion"] == "success"
    assert team_steps["Enforce lane write scope"]["conclusion"] == "success"
    assert team_steps["Persist team snapshot"]["conclusion"] == "success"


def test_durable_delta_is_the_committed_snapshot():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 9
    sample = delta["changed_paths_sample"]
    assert "product/static/query.html" in sample
    assert "product/reveal_view_probe.js" in sample
    assert "reports/product/CYCLE_53241185772.md" in sample
    assert "state/product.json" in sample


def test_adjudication_stays_unadjudicated_and_no_gate_exists():
    diag = _load(DIAG)
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["audit"]["gate_verdict"] is None
    assert adj["accept"]["accept_commit"] is None
    # no producer-authored gate or audit report anywhere for this chain or this resume
    for rel in (
        f"results/audit/product/CYCLE_{SNAPSHOT_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{SNAPSHOT_RUN}.md",
        f"results/audit/product/CYCLE_{RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN}.md",
    ):
        assert not (ROOT / rel).exists(), rel


def test_filter_match_list_probe_passes_on_synthetic_fixture_and_slices():
    synthetic = _node([str(PROBE)])
    assert synthetic["schema"] == "product-filter-match-list-probe/1"
    assert synthetic["all_invariants"] is True, synthetic["failed_invariants"]
    assert sorted(synthetic["invariants"]) == sorted(MATCH_LIST_INVARIANTS)
    assert synthetic["states"]["truncation_disclosure"]["listed"] == 40
    assert synthetic["states"]["truncation_disclosure"]["pts"] == 45

    fixture = _node([str(PROBE), str(BUNDLE)])
    assert fixture["all_invariants"] is True, fixture["failed_invariants"]
    assert fixture["n_decisions"] == 105
    agree = fixture["states"]["list_agrees_with_map_count"]
    assert agree["heading"] == agree["pts"] == agree["result_count"]
    assert fixture["states"]["no_list_without_filter"]["html"] == ""

    for slice_bundle in SLICES:
        report = _node([str(PROBE), str(slice_bundle)])
        assert report["all_invariants"] is True, (slice_bundle, report["failed_invariants"])


def test_committed_filter_match_list_artifact_is_reproducible():
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = _load(ARTIFACT)
    assert recorded["schema"] == "product-filter-match-list-probe/1"
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(MATCH_LIST_INVARIANTS)
    fresh = _node([str(PROBE), str(BUNDLE)])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["states"] == recorded["states"]
    assert fresh["n_decisions"] == 105


def test_discrimination_control_without_the_list_render_is_detected(tmp_path):
    """Removing the one render call must leave the panel permanently empty."""
    html = PAGE.read_text(encoding="utf-8")
    needle = """  /* Enumerate the SAME matches draw() just painted (MVP §9 "search within
     current result set"): called here, never from its own listener, so the
     list, the count and the canvas are one computation per frame. */
  renderFilterResults();
"""
    assert html.count(needle) == 1, "list render call is not the expected one"
    mutant = tmp_path / "no_filter_list.html"
    mutant.write_text(html.replace(needle, "", 1), encoding="utf-8")
    broken = _node([str(PROBE), str(BUNDLE), str(mutant)], expect_ok=False)
    inv = broken["invariants"]
    # the render call is load-bearing for the list leg...
    assert inv["filter_names_exact_matches"] is False
    assert inv["list_agrees_with_map_count"] is False
    assert inv["empty_result_disclosure"] is False
    assert inv["truncation_disclosure"] is False
    # ...while the vacuous neutral checks and the bundle invariants stay true,
    # proving the failure is the list leg, not a page that stopped booting.
    assert inv["no_list_without_filter"] is True
    assert inv["neutral_filter_clears_list"] is True
    assert inv["filter_preserves_bundle_bytes"] is True


def test_prior_cycle_deliverables_stay_green_after_the_list_leg():
    reveal = _node([str(PRODUCT / "reveal_view_probe.js"), str(BUNDLE)])
    assert reveal["all_invariants"] is True, reveal["failed_invariants"]

    map_syn = _node([str(PRODUCT / "map_view_probe.js"), "--synthetic"])
    assert map_syn["all_invariants"] is True, map_syn["failed_invariants"]
    assert len(map_syn["invariants"]) == 10

    detail = _node([str(PRODUCT / "detail_reveal_probe.js"), str(BUNDLE)])
    assert detail["all_invariants"] is True, detail.get("invariants")

    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 128, page.stdout
    assert "the sidebar exposes a filter-results panel" in page.stdout
    assert "a listed hit opens the same decision panel a map click opens" in page.stdout
    assert '"Ajuster" restores the identity view' in page.stdout


def test_state_records_the_resume_and_keeps_fail_closed_posture():
    st = _load(STATE)
    assert st["direction_version"] == 68
    assert st["current_cycle_run_id"] == RUN
    assert st["continue_recommended"] is True
    for flag in ("human_gate_ready", "machine_gate_ready",
                 "packet_admitted", "ready_for_owner_session"):
        assert st[flag] is False, flag
    block = st[f"cycle_{RUN}_operational_resume"]
    assert block["run_id"] == int(RUN)
    assert block["resumed_snapshot"]["run_id"] == int(SNAPSHOT_RUN)
    assert block["predecessor_run_id"] == int(PREDECESSOR_RUN)
    assert block["classification"] == "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    assert block["failed_job"] == "audit"
    assert block["mechanism"] == "UNOBSERVED"
    assert block["durable_delta"]["classification"] == "COMMITTED_DELTA"
    assert block["durable_delta"]["changed_files"] == 9
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert block["adjudication"]["gate_minted"] is False
    assert block["audit_namespace_written"] is False
    pointer = accepted_pointer_evidence(st, ROOT)
    assert not pointer["problems"], pointer
    assert pointer["gate_ok"] is True and pointer["accept_commit_present"] is True
    history = [e for e in st["run_history"] if e.get("run_id") == int(RUN)]
    assert len(history) == 1
    assert history[0]["audit_gate"] == "NONE_YET"


def test_report_publishes_the_resume_without_acceptance_or_extra_claims():
    html = REPORT.read_text(encoding="utf-8")
    for needle in (RUN, SNAPSHOT_RUN, PREDECESSOR_RUN,
                   "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE",
                   "UNADJUDICATED", "UNOBSERVED", "Independent audit", "16",
                   "83531e0b", "a01720e9", "renderFilterResults",
                   "filter_names_exact_matches", "No frozen bar",
                   "human_gate_ready",
                   "unobserved_logs_unavailable", "HTTP 403",
                   "audit_readiness", "PASS 9/9",
                   "215", "era-pinned", "test_cycle_53241185772_resume",
                   "No other test changed status"):
        assert needle in html, f"resume report missing {needle!r}"
    # the report must not convert the dossier's PASS into an acceptance
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED",
                      "accepted_this_cycle\": true"):
        assert forbidden not in html, forbidden


def test_audit_readiness_profile_is_pinned_and_the_dossier_is_green():
    """The dossier must describe THIS run, this snapshot and no other.

    ``select_profile`` fails closed on unknown runs, the profile pins the
    resumed snapshot (not a stale predecessor), and the committed dossier
    is an all-PASS run of the nine mandatory checks with the fifth
    mechanism kind - observed job facts from the raw run/jobs snapshot,
    UNOBSERVED mechanism from the HTTP 403 logs endpoint.
    """
    from product import audit_readiness as ar

    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == SNAPSHOT_RUN
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "unobserved_logs_unavailable"
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 9
    assert prof["quantum_seconds"] is None and prof["exit_code"] is None
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN}.py"
    assert prof["state_block"] == f"cycle_{RUN}_operational_resume"
    assert Path(prof["raw"]).is_file() and Path(prof["resume_diag"]).is_file()
    assert Path(prof["current_report"]).is_file()
    assert Path(prof["inherited_report"]).is_file()
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN
    assert dossier["resumed_run_id"] == SNAPSHOT_RUN
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN
    assert dossier["direction_version"] == 68
    assert dossier["overall_status"] == "PASS"
    assert dossier["failed_checks"] == []
    assert dossier["skipped_checks"] == []
    assert len(dossier["checks"]) == 9
    assert all(c["status"] == "PASS" for c in dossier["checks"])
    ids = [c["id"] for c in dossier["checks"]]
    assert ids == ["runtime_preflight", "state_contract", "posture",
                   "resumed_diagnosis", "claim_artifacts", "cycle_test",
                   "progressive_smoke", "mvp_core_tests", "audit_namespace"]
    rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
    assert rd["detail"]["mechanism_kind"] == "unobserved_logs_unavailable"
    assert rd["detail"]["problems"] == []
    assert rd["detail"]["changed_files"] == 9
    resumed = dossier["resumed_run"]
    assert resumed["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert resumed["mechanism"] == "UNOBSERVED"
    assert resumed["quantum_seconds"] is None and resumed["exit_code"] is None
    assert resumed["durable_delta"] == "COMMITTED_DELTA"
    assert resumed["adjudication"] == "UNADJUDICATED"
    c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
    for needle in ("Independent audit", "16.0 s", "UNOBSERVED",
                   "HTTP 403", "no cause, exit code or work-quantum claim"):
        assert needle in c1["claim"], needle
    c2 = next(c for c in dossier["claims"] if c["id"] == "C2")
    assert "9-file durable delta" in c2["claim"] and "UNADJUDICATED" in c2["claim"]
    # no gate, no acceptance anywhere in the dossier
    blob = json.dumps(dossier)
    assert "GATE.json" not in blob or "minted no audit gate" in blob
    assert dossier["failed_checks"] == []
