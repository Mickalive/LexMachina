"""Cycle 52646926074: answer-citation audit delta + resume of zero-delta run 52644388345.

Run 52644388345 was dispatched as an operational resume of 52637201617.  Its
team job FAILED in ``Run lane cycle`` with the workflow annotation
``LEX_ZERO_DELTA_REPAIR`` (exit 67) because the agent restored its trial edits
before exiting; the always-run persist step then published an unchanged tree,
so the team ref equals predecessor 52637201617's ref (1508afd0) ->
``ZERO_DURABLE_DELTA``.  Its job log also quotes the previous cycle's report,
which contains ``Free usage limit reached`` and ``failed without transient/auth
signature (rc=1)``; the old unanchored parser misread that quoted history as a
fresh free-quota failure.  The parser is now line-anchored to tooling output.

This cycle ships a durable, runnable FAST-MVP delta in the existing query page
(the accepted window/rendering contract is unchanged):
  * answer.cited_decision_ids is authoritative for "cited in the answer";
  * rows the answer cites whose counter_status is not "cited" get a distinct
    solid map ring (r+5.8, colour #1d7a46), a "citée dans la réponse" pill in
    tooltip/detail, and are included by the "Citées" filter;
  * cited ids absent from the bundle are disclosed in #answerMeta (escaped)
    instead of silently filtered out.

The test locks the probe's measurements on the served packet + fixture, a
mutant-page discrimination control, the diagnosis/log evidence and the
audit-readiness dossier.  No gate is minted; posture stays fail-closed.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXECUTING_RUN_ID = "52646926074"
RESUMED_RUN_ID = "52644388345"
PREDECESSOR_RUN_ID = "52637201617"
ZERO_DELTA_CLASS = "AGENT_FINISHED_ZERO_DURABLE_DELTA"
FREE_USAGE_CLASS = "MODEL_FREE_USAGE_LIMIT_REACHED"
DIAG_CLASS = "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"

STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{EXECUTING_RUN_ID}.md"
ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{RESUMED_RUN_ID}_team_step_raw.json"
DIAG = ORCH / f"CYCLE_{RESUMED_RUN_ID}_resume_diagnosis.json"
LOG_EV = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json"
LOGS_DIR = ORCH / f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_logs"
LOG = LOGS_DIR / f"{RESUMED_RUN_ID}_team_lane_cycle.log"
DOSSIER = (ROOT / "results" / "product" / "audit_readiness"
           / f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json")
PROBE = ROOT / "product" / "answer_citation_probe.js"
VERIFY = ROOT / "product" / "verify_query_page.js"
FIXTURE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SERVE_PACKET = ROOT / "results" / "product" / "gate_packet" / "38839347028"
NODE = shutil.which("node")

STATE_BLOCK = f"cycle_{EXECUTING_RUN_ID}_operational_resume"
GATE = ROOT / "results" / "audit" / "product" / f"CYCLE_{EXECUTING_RUN_ID}_GATE.json"
RESUMED_GATE = (ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RESUMED_RUN_ID}_GATE.json")

RING_DISABLE_OLD = ('if(answerCited.has(p.decision_id)&&'
                    'p.counter_status!=="cited"){ctx.lineWidth=1.8;')
RING_DISABLE_NEW = ('if(false&&answerCited.has(p.decision_id)&&'
                    'p.counter_status!=="cited"){ctx.lineWidth=1.8;')
FILTER_OLD = ('if(v.cf==="cited"&&d.counter_status!=="cited"'
              '&&!citedByAnswer(d))return false;')
FILTER_REVERTED = 'if(v.cf==="cited"&&d.counter_status!=="cited")return false;'
MISSING_OLD = 'if(missing.length){'
MISSING_DISABLED = 'if(false&&missing.length){'

EXPECTED = {
    "de-kapitalverletzung": {
        "divergent": ["bvger_A-417_2013", "bvger_A-7441_2014",
                      "bvger_A-4147_2016"],
        "rings": 3,
        "older": {"red": 24, "amber": 1, "gold": 1, "discovery": 40,
                  "dashed_other": 0},
    },
    "fr-bail-entretien": {
        "divergent": [],
        "rings": 0,
        "older": {"red": 11, "amber": 4, "gold": 6, "discovery": 40,
                  "dashed_other": 0},
    },
    "it-responsabilita-medica": {
        "divergent": ["ti_gerichte_12.2013.100_d20130517"],
        "rings": 1,
        "older": {"red": 14, "amber": 11, "gold": 4, "discovery": 40,
                  "dashed_other": 0},
    },
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def _probe(bundle_path: Path, html_path: Path | None = None) -> dict:
    cmd = [NODE, str(PROBE), str(bundle_path)]
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                          timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = (ROOT / "product" / "static" / "query.html").read_text(
        encoding="utf-8")
    assert html.count(old) == 1, old
    mutated = html.replace(old, new, 1)
    assert mutated != html
    path = tmp_path / name
    path.write_text(mutated, encoding="utf-8")
    return path


needs_node = pytest.mark.skipif(NODE is None, reason="node runtime unavailable")


# --------------------------------------------------- answer-citation probe


@needs_node
@pytest.mark.skipif(not SERVE_PACKET.is_dir(),
                    reason="served gate packet 38839347028 not present")
@pytest.mark.parametrize("question", sorted(EXPECTED))
def test_answer_citation_is_visible_on_map_tooltip_detail_and_filter(question):
    bundle_path = SERVE_PACKET / "questions" / f"{question}.bundle.json"
    bundle = _load(bundle_path)
    report = _probe(bundle_path)
    want = EXPECTED[question]

    assert report["schema"] == "product-answer-citation-probe/1"
    assert report["n_decisions"] == len(bundle["decisions"])
    assert report["answer_cited_ids"] == bundle["answer"]["cited_decision_ids"]
    assert report["missing_cited_ids"] == []
    assert report["divergent_cited_ids"] == want["divergent"]
    assert report["expected_answer_ring_count"] == want["rings"]
    assert report["answer_ring_count"] == want["rings"]
    assert report["answer_ring_centers_match"] is True
    assert all(abs(r - 10.8) < 1e-9 for r in report["answer_ring_radii"])

    # Answer-cited non-status rows get the explicit pill; status-cited rows
    # keep the existing gold "citée" pill and are not double-marked.
    assert all(report["tooltip_answer_pill"][rid] is True
               for rid in want["divergent"])
    assert all(report["detail_answer_pill"][rid] is True
               for rid in want["divergent"])
    for rid, state in report["tooltip_plain_cited_pill"].items():
        assert state == {"plain": True, "answer": False}, rid
    for rid, state in report["detail_status_cited"].items():
        assert state == {"plain": True, "answer": False}, rid

    # The "Citées" filter now follows the authoritative union, not just
    # counter_status.
    assert report["cited_filter_matches"] is True, report
    assert all(rid in report["cited_filter_ids"] for rid in want["divergent"])

    # The accepted v55 counters/deferred marks are UNCHANGED.
    assert report["older_counts"] == want["older"]
    assert report["geometry_point_stable"] is True
    assert report["bundle_mutated"] is False
    assert report["network_calls"] == 0
    assert report["answer_meta_has_missing_warning"] is False


@needs_node
def test_fixture_bundle_has_no_divergence_and_remains_unmutated():
    report = _probe(FIXTURE)
    assert report["divergent_cited_ids"] == []
    assert report["answer_ring_count"] == 0
    assert report["answer_ring_centers_match"] is True
    assert report["cited_filter_matches"] is True
    assert report["answer_meta_has_missing_warning"] is False
    assert report["geometry_point_stable"] is True
    assert report["bundle_mutated"] is False
    assert report["network_calls"] == 0


@needs_node
def test_missing_cited_ids_are_disclosed_and_escaped(tmp_path):
    bundle = _load(FIXTURE)
    hostile = "ghost_<img src=x onerror=1>"
    bundle["answer"]["cited_decision_ids"] = (
        list(bundle["answer"]["cited_decision_ids"]) + ["ghost_missing_1", hostile])
    path = tmp_path / "missing_bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")

    report = _probe(path)
    assert report["missing_cited_ids"] == ["ghost_missing_1", hostile]
    assert report["answer_meta_has_missing_warning"] is True
    # The probe checks for esc(id): a raw <img> would make this False.
    assert report["missing_ids_mentioned"] == [True, True]
    assert report["missing_ids_linked"] == []
    assert report["answer_ring_count"] == 0
    assert report["cited_filter_matches"] is True
    assert report["bundle_mutated"] is False
    assert report["network_calls"] == 0


@needs_node
@pytest.mark.skipif(not SERVE_PACKET.is_dir(),
                    reason="served gate packet 38839347028 not present")
def test_mutant_pages_discriminate_ring_filter_and_disclosure(tmp_path):
    bundle_path = SERVE_PACKET / "questions" / "de-kapitalverletzung.bundle.json"
    real = _probe(bundle_path)
    assert real["answer_ring_count"] == 3

    no_ring_html = _mutant(tmp_path, RING_DISABLE_OLD, RING_DISABLE_NEW,
                           "no_ring.html")
    no_ring = _probe(bundle_path, no_ring_html)
    assert no_ring["answer_ring_count"] == 0
    assert no_ring["expected_answer_ring_count"] == 3
    assert no_ring["answer_ring_centers_match"] is False
    # The rest of the delta still works on this mutant: not a dead page.
    assert no_ring["cited_filter_matches"] is True
    assert all(no_ring["tooltip_answer_pill"].values())

    old_filter_html = _mutant(tmp_path, FILTER_OLD, FILTER_REVERTED,
                              "old_filter.html")
    old_filter = _probe(bundle_path, old_filter_html)
    assert old_filter["cited_filter_matches"] is False
    for rid in EXPECTED["de-kapitalverletzung"]["divergent"]:
        assert rid not in old_filter["cited_filter_ids"]

    missing = _load(FIXTURE)
    missing["answer"]["cited_decision_ids"] = list(
        missing["answer"]["cited_decision_ids"]) + ["ghost_missing_1"]
    missing_path = tmp_path / "missing.json"
    missing_path.write_text(json.dumps(missing), encoding="utf-8")
    assert _probe(missing_path)["answer_meta_has_missing_warning"] is True
    silent_html = _mutant(tmp_path, MISSING_OLD, MISSING_DISABLED,
                          "silent_missing.html")
    silent = _probe(missing_path, silent_html)
    assert silent["answer_meta_has_missing_warning"] is False
    assert silent["missing_ids_mentioned"] == [False]


@needs_node
def test_historical_page_contract_is_still_pass_98():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(FIXTURE)], cwd=str(ROOT),
        capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # +10 retrieval-provenance assertions at cycle 52665430900 (98 -> 108);
    # every answer-citation assertion in this module is still required.
    assert "PASS 108 assertions" in proc.stdout, proc.stdout[-400:]


# ----------------------------------------- diagnosis of failed run 52644388345


def test_resume_diagnosis_pins_zero_delta_team_failure():
    raw = _load(RAW)
    assert raw["schema"] == "github-actions-run-jobs-snapshot/1"
    assert raw["run"]["id"] == int(RESUMED_RUN_ID)
    assert raw["run"]["conclusion"] == "failure"
    assert raw["logs_endpoint_status"] == 200
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "failure"
    assert jobs["audit"]["conclusion"] == "skipped"
    assert jobs["integrate"]["conclusion"] == "skipped"
    failed = [s["name"] for s in jobs["team"]["steps"]
              if s["conclusion"] == "failure"]
    assert failed == ["Run lane cycle"]
    persist = next(s for s in jobs["team"]["steps"]
                   if s["name"] == "Persist team snapshot")
    assert persist["conclusion"] == "success"
    ann = raw["annotations"]["162913881238"]
    msgs = " | ".join(a["message"] for a in ann)
    assert "LEX_ZERO_DELTA_REPAIR" in msgs
    assert "exit code 67" in msgs

    diag = _load(DIAG)
    assert diag["run_id"] == RESUMED_RUN_ID
    assert diag["predecessor_run_id"] == PREDECESSOR_RUN_ID
    orch = diag["orchestration"]
    assert orch["classification"] == DIAG_CLASS
    assert orch["team"]["failed_step"] == "Run lane cycle"
    assert orch["team"]["failed_step_seconds"] == 887.0
    assert orch["team"]["team_snapshot_persisted"] is True
    assert orch["audit"]["conclusion"] == "skipped"
    assert orch["audit"]["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert mech["logs_available"] is True
    assert mech["logs_endpoint_status"] == 200
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 67

    delta = diag["durable_delta"]
    assert delta["classification"] == "ZERO_DURABLE_DELTA"
    assert delta["changed_files"] == 0
    assert delta["snapshot_head"] == delta["predecessor_head"]
    assert delta["snapshot_head"].startswith("1508afd0")

    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False

    # Re-derivation from the committed raw snapshot must agree.
    from product import audit_step_diagnosis as asd
    fresh = asd.classify(raw)
    assert fresh["classification"] == DIAG_CLASS
    assert fresh["mechanism"]["status"] == "OBSERVED_LOGS_AVAILABLE_NO_QUANTUM"
    assert fresh["mechanism"]["exit_code"] == 67
    assert fresh["team"]["failed_step_seconds"] == 887.0


def test_lane_cycle_log_parser_is_line_anchored_and_preserves_known_classes():
    from product import lane_cycle_log_evidence as lcle
    log_text = LOG.read_text(encoding="utf-8", errors="replace")
    # Quoted history is present in this log...
    assert "Free usage limit reached" in log_text
    assert "failed without transient" in log_text
    # ...but must NOT classify the run as a free-quota failure.
    parsed = lcle.parse_lane_cycle_log(log_text)
    assert parsed["classification"] == ZERO_DELTA_CLASS
    assert parsed["exit_codes"] == [67]
    markers = parsed["markers"]
    assert markers["zero_delta_guard"] is True
    assert markers["free_usage_limit"] is False
    assert markers["non_transient_failure"] is False
    assert markers["quantum_expired"] is False
    assert markers["persist_nothing_to_commit"] is True

    # The real free-usage audit logs and gateway rejection logs still classify
    # exactly as before (the anchoring only drops quoted-history matches).
    prev = ROOT / "results" / "product" / "orchestration"
    audit = (prev / "CYCLE_52637201617_lane_cycle_logs"
             / "52635740205_audit.log").read_text(encoding="utf-8",
                                                  errors="replace")
    assert lcle.parse_lane_cycle_log(audit)["classification"] == FREE_USAGE_CLASS
    for name in ("40263308953_team_lane_cycle.log",
                 "40263483436_team_lane_cycle.log"):
        text = (prev / "CYCLE_40263666190_lane_cycle_logs" / name).read_text(
            encoding="utf-8", errors="replace")
        assert (lcle.parse_lane_cycle_log(text)["classification"]
                == "MODEL_UPSTREAM_REJECTED_REQUEST_PARAMETER"), name
    zero = (prev / "CYCLE_40263666190_lane_cycle_logs"
            / "40262401687_team_lane_cycle.log").read_text(
        encoding="utf-8", errors="replace")
    assert lcle.parse_lane_cycle_log(zero)["classification"] == ZERO_DELTA_CLASS


def test_lane_cycle_log_evidence_names_the_zero_delta_class_and_matches_bytes():
    ev = _load(LOG_EV)
    assert ev["schema"] == "product-lane-cycle-log-evidence/1"
    assert ev["resuming_run_id"] == EXECUTING_RUN_ID
    assert ev["logs_endpoint_status"] == 200
    assert ev["observed_failure_classes"] == [ZERO_DELTA_CLASS]
    entry = ev["runs"][RESUMED_RUN_ID]
    assert entry["classification"] == ZERO_DELTA_CLASS
    assert entry["log_kind"] == "team_lane_cycle"
    assert entry["exit_codes"] == [67]
    assert entry["markers"]["zero_delta_guard"] is True
    assert entry["markers"]["free_usage_limit"] is False
    raw_bytes = LOG.read_bytes()
    assert entry["bytes"] == len(raw_bytes)
    assert entry["sha256"] == hashlib.sha256(raw_bytes).hexdigest()
    assert entry["file"] == str(LOG.relative_to(ROOT))
    assert "ghs_" not in json.dumps(ev)
    assert "ghs_" not in raw_bytes.decode("utf-8", errors="replace")


# ---------------------------------------------------- audit-readiness dossier


def test_audit_readiness_profile_and_in_process_run():
    from product import audit_readiness as ar
    prof = ar.select_profile(EXECUTING_RUN_ID)
    assert prof["mechanism_kind"] == "observed_log"
    assert prof["lane_cycle_classification"] == ZERO_DELTA_CLASS
    assert prof["classification"] == DIAG_CLASS
    assert prof["resumed_run_id"] == RESUMED_RUN_ID
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert prof["failed_job"] == "team"
    assert prof["delta_kind"] == "zero"
    assert prof["changed_files"] == 0
    assert prof["exit_code"] == 67
    assert prof["cycle_test"] == f"product/tests/test_cycle_{EXECUTING_RUN_ID}.py"
    assert prof["state_block"] == STATE_BLOCK
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    rec = ar.run(EXECUTING_RUN_ID, include_tests=False, include_smoke=False)
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["overall_status"] in ("PASS", "PARTIAL")
    assert rec["run_id"] == EXECUTING_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["profile"] == RESUMED_RUN_ID
    assert set(rec["skipped_checks"]) == {
        "cycle_test", "progressive_smoke", "mvp_core_tests"}
    by_id = {c["id"]: c for c in rec["checks"]}
    for cid in ("runtime_preflight", "state_contract", "posture",
                "resumed_diagnosis", "claim_artifacts", "audit_namespace"):
        assert by_id[cid]["status"] == "PASS", cid
    assert by_id["resumed_diagnosis"]["detail"]["mechanism_kind"] == "observed_log"
    assert by_id["resumed_diagnosis"]["detail"]["delta_kind"] == "zero"
    assert by_id["resumed_diagnosis"]["detail"]["failed_job"] == "team"

    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert RESUMED_RUN_ID in c1["claim"]
    assert "LEX_ZERO_DELTA_REPAIR" in c1["claim"]
    assert "unchanged working tree" in c1["claim"]
    assert "no work quantum was reached" in c1["claim"]
    assert "quoted history" in c1["claim"]
    c2 = next(c for c in rec["claims"] if c["id"] == "C2")
    assert "ZERO_DURABLE_DELTA" in c2["claim"]
    assert "UNADJUDICATED" in c2["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False


def test_committed_audit_readiness_dossier_is_fail_closed():
    if not DOSSIER.is_file():
        pytest.skip("dossier is generated later in this same cycle "
                    "(bootstrap window); strict pins activate once committed")
    rec = _load(DOSSIER)
    assert rec["run_id"] == EXECUTING_RUN_ID
    assert rec["resumed_run_id"] == RESUMED_RUN_ID
    assert rec["predecessor_run_id"] == PREDECESSOR_RUN_ID
    assert rec["profile"] == RESUMED_RUN_ID
    assert rec["failed_checks"] == [], rec["failed_checks"]
    assert rec["overall_status"] == "PASS"
    by_id = {c["id"]: c for c in rec["checks"]}
    assert all(c["status"] == "PASS" for c in rec["checks"])
    evidence = " ".join(by_id["resumed_diagnosis"]["evidence"])
    assert f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json" in evidence
    c1 = next(c for c in rec["claims"] if c["id"] == "C1")
    assert "LEX_ZERO_DELTA_REPAIR" in c1["claim"]
    assert "quoted history" in c1["claim"]
    assert rec["posture"]["gate_minted"] is False
    assert rec["posture"]["run_label"] == "UNADJUDICATED"
    assert rec["posture"]["human_gate_ready"] is False
    assert rec["posture"]["machine_gate_ready"] is False
    assert rec["audit_entry_points"]["current_report"] == (
        f"reports/product/CYCLE_{EXECUTING_RUN_ID}.md")
    assert "ghs_" not in json.dumps(rec)


# ------------------------------------------------------------------- state


def test_state_records_this_resume_fail_closed_and_keeps_the_accepted_pointer():
    st = _load(STATE)
    assert isinstance(st["current_cycle_run_id"], int)
    # Later operational resumes legitimately advance current_cycle_run_id past
    # this cycle's run; the type check stays, the pointer pin is >= (same
    # amendment pattern as test_cycle_40263666190_resume.py and
    # test_cycle_40269774540_repair.py).
    assert st["current_cycle_run_id"] >= int(EXECUTING_RUN_ID)
    assert st["direction_version"] == 68
    assert st["cycle_status"] != "INITIALIZED"
    assert st["lane"] == "product"

    blk = st[STATE_BLOCK]
    assert blk["run_id"] == int(EXECUTING_RUN_ID)
    assert blk["repair_round"] == 0
    assert blk["direction_version"] == 68
    assert blk["resumed_snapshot"]["run_id"] == int(RESUMED_RUN_ID)
    assert blk["resumed_snapshot"]["predecessor_run_id"] == int(PREDECESSOR_RUN_ID)
    assert blk["resumed_snapshot"]["team_ref_head"].startswith("1508afd0")
    for key in ("diagnosis", "raw_snapshot", "log_evidence",
                "audit_readiness_dossier"):
        ref = blk[key]
        assert ref.startswith("results/product/"), (key, ref)
        if key != "audit_readiness_dossier":
            assert (ROOT / ref).is_file(), ref
    assert ZERO_DELTA_CLASS in json.dumps(blk)
    assert blk["observed_mechanism"]["classification"] == DIAG_CLASS
    assert blk["observed_mechanism"]["failed_job"] == "team"
    assert blk["observed_mechanism"]["quantum_expired"] is False
    assert blk["answer_citation_delta"]["page"] == "product/static/query.html"
    assert blk["answer_citation_delta"]["probe"] == "product/answer_citation_probe.js"
    assert blk["answer_citation_delta"]["served_packet_divergent_cited"] == {
        "de-kapitalverletzung": 3, "fr-bail-entretien": 0,
        "it-responsabilita-medica": 1,
    }

    for key, expected in (
        ("continue_recommended", True),
        ("human_gate_ready", False),
        ("machine_gate_ready", False),
        ("packet_admitted", False),
        ("ready_for_owner_session", False),
    ):
        assert st[key] is expected, (key, st[key])

    assert st["accepted_run_id"] == "CYCLE_40284658455"
    assert st["accepted_commit"].startswith("7be4480e")

    hist = {str(h.get("run_id")): h for h in st.get("run_history") or []}
    assert RESUMED_RUN_ID in hist
    resumed = hist[RESUMED_RUN_ID]
    assert resumed["audit_gate"] == "NONE_YET"
    assert "UNADJUDICATED" in resumed["summary"]
    assert "ZERO_DURABLE_DELTA" in resumed["summary"]
    assert EXECUTING_RUN_ID in hist
    mine = hist[EXECUTING_RUN_ID]
    assert "OPERATIONAL_RESUME" in mine["status"]
    assert mine["audit_gate"] == "NONE_YET"
    assert "UNADJUDICATED" in mine["summary"]
    assert ZERO_DELTA_CLASS in json.dumps(mine)
    for run in (RESUMED_RUN_ID, EXECUTING_RUN_ID):
        assert "PASS" not in str(hist[run].get("audit_gate")).upper()

    nxt = st["next_recommendation"]
    assert "NEXT:" in nxt
    assert "audit" in nxt.lower()
    assert "citation" in nxt.lower()
    refs = " ".join(str(r) for r in st.get("evidence_refs") or [])
    for needle in (f"CYCLE_{EXECUTING_RUN_ID}_audit_readiness.json",
                   f"CYCLE_{EXECUTING_RUN_ID}_lane_cycle_log_evidence.json",
                   f"CYCLE_{EXECUTING_RUN_ID}.md",
                   f"test_cycle_{EXECUTING_RUN_ID}.py",
                   "answer_citation_probe.js"):
        assert needle in refs, needle


# ------------------------------------------------------------- no gate mint


def test_no_gate_minted_and_no_audit_namespace_write():
    assert not GATE.exists(), "producer must never mint an audit gate"
    assert not RESUMED_GATE.exists(), "the resumed run has no gate either"
    for run in (EXECUTING_RUN_ID, RESUMED_RUN_ID):
        refs = _git("ls-remote", "--heads", "origin",
                    f"refs/heads/cycle/core/product/{run}/audit")
        assert refs == "", f"unexpected /audit ref for {run}: {refs}"
    if DOSSIER.is_file():
        rec = _load(DOSSIER)
        assert rec["posture"]["gate_minted"] is False
        assert rec["posture"]["audit_write_scope"].startswith("producer wrote")


# ------------------------------------------------------------ report of record


def test_report_of_record_names_this_run_and_observed_classes():
    text = REPORT.read_text(encoding="utf-8")
    for needle in (EXECUTING_RUN_ID, RESUMED_RUN_ID, PREDECESSOR_RUN_ID,
                   ZERO_DELTA_CLASS, "LEX_ZERO_DELTA_REPAIR", DIAG_CLASS,
                   "Free usage limit", "UNADJUDICATED", "UNADJUDICATED",
                   "human_gate_ready", "continue_recommended",
                   "cited_decision_ids", "answer_citation_probe.js",
                   "ZERO_DURABLE_DELTA"):
        assert needle in text, needle
    assert "ghs_" not in text, "runner token leaked into report"
