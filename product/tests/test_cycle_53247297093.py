"""Operational resume of run 53242568284 — diagnosis + filter excerpt leg.

Run 53242568284's producer (team job) succeeded: state validation and
write-scope steps passed and it persisted snapshot `ebc83ecc` (a committed
12-file delta over predecessor team ref `83531e0b`, itself the resume of
53241185772).  Its independent audit job then failed at `Independent audit`
after 17 s with gate/persist steps skipped.  Public run/jobs data gives team
success + audit-step failure; the job-logs endpoint is HTTP 403, so the
provider/auth/timeout mechanism stays UNOBSERVED — the public check-run
annotation records only exit code 1 and no work quantum expired.  No gate, no
audit ref and no accept commit exist, so the snapshot is UNADJUDICATED.

This module pins the resume's claims from committed bytes only: diagnosis,
durable delta, unadjudicated status, this cycle's runnable excerpt leg, the
bounded audit-readiness dossier, and the fail-closed state/posture.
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

RUN = "53247297093"
SNAPSHOT_RUN = "53242568284"
PREDECESSOR_RUN = "53241185772"
SNAPSHOT_HEAD = "ebc83ecc02aa260250a25e1b3bcaea632c67b037"
PREDECESSOR_HEAD = "83531e0bf20fec2a428ffda2876fa1ea7b96040b"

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

OLD_INVARIANTS = [
    "no_list_without_filter",
    "filter_names_exact_matches",
    "hit_opens_the_detail_panel",
    "list_agrees_with_map_count",
    "neutral_filter_clears_list",
    "empty_result_disclosure",
    "truncation_disclosure",
    "filter_preserves_bundle_bytes",
]
EXCERPT_INVARIANTS = [
    "hit_excerpt_shows_matched_term",
    "hit_excerpt_strips_markup_and_escapes_html",
    "hit_excerpt_bounds_long_evidence",
    "hit_excerpt_matches_local_evidence",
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


def test_raw_snapshot_records_team_success_audit_failure_and_annotation_exit_code():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53242568284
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
    # The public check-run annotation is observed raw data: exit code only,
    # never a mechanism claim.  It is attached to the audit job.
    audit_id = str(jobs["audit"]["id"])
    msgs = [a.get("message", "") for a in (raw.get("annotations") or {}).get(audit_id, [])]
    assert any("exit code 1" in m for m in msgs), msgs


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
    assert audit["independent_audit_step_seconds"] == 17.0
    assert audit["gate_step"] == "skipped"
    assert audit["persist_step"] == "skipped"
    assert audit["gate_file_written"] is False
    mech = orch["mechanism"]
    assert mech["status"] == "UNOBSERVED"
    assert mech["logs_available"] is False
    assert mech["logs_endpoint_status"] == 403
    assert mech["annotations_available"] is True
    assert mech["quantum_expired"] is False
    assert mech["exit_code"] == 1
    assert "no provider, auth, timeout or token mechanism is claimed" in mech["claim"]
    assert orch["integrate"]["conclusion"] == "skipped"
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["audit"]["failed_step"] == "Independent audit"
    assert step["observed_failure"]["exit_code"] == 1
    assert step["observed_failure"]["annotations_available"] is True
    assert step["mechanism"]["quantum_expired"] is False


def test_durable_delta_is_the_committed_snapshot_and_stays_unadjudicated():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 12
    sample = delta["changed_paths_sample"]
    for rel in ("product/static/query.html", "product/filter_match_list_probe.js",
                "product/audit_readiness.py", "reports/product/CYCLE_53242568284.md"):
        assert rel in sample, rel
    adj = diag["adjudication"]
    assert adj["status"] == "UNADJUDICATED"
    assert adj["accepted"] is False
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert adj["audit"]["audit_ref_present"] is False
    assert adj["audit"]["gate_file_present"] is False
    assert adj["accept"]["accept_commit"] is None
    for rel in (
        f"results/audit/product/CYCLE_{SNAPSHOT_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{SNAPSHOT_RUN}.md",
        f"results/audit/product/CYCLE_{RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN}.md",
    ):
        assert not (ROOT / rel).exists(), rel


def test_filter_match_list_probe_still_passes_its_eight_old_invariants():
    synthetic = _node([str(PROBE)])
    assert synthetic["all_invariants"] is True, synthetic["failed_invariants"]
    assert sorted(synthetic["invariants"]) == sorted(OLD_INVARIANTS)
    fixture = _node([str(PROBE), str(BUNDLE)])
    assert fixture["all_invariants"] is True, fixture["failed_invariants"]
    assert sorted(fixture["invariants"]) == sorted(OLD_INVARIANTS)
    for slice_bundle in SLICES:
        report = _node([str(PROBE), str(slice_bundle)])
        assert report["all_invariants"] is True, (slice_bundle, report["failed_invariants"])


def test_excerpt_leg_renders_bounded_escaped_matched_evidence():
    synthetic = _node([str(PROBE)])
    assert sorted(synthetic["excerpt_invariants"]) == sorted(EXCERPT_INVARIANTS)
    assert all(synthetic["excerpt_invariants"].values()), synthetic["excerpt_invariants"]
    assert synthetic["excerpt_states"]["hit_excerpt_shows_matched_term"]["has_term"] is True
    assert synthetic["excerpt_states"]["hit_excerpt_strips_markup_and_escapes_html"][
        "escaped_script"] is True
    assert synthetic["excerpt_states"]["hit_excerpt_bounds_long_evidence"][
        "plain_len"] <= 165

    fixture = _node([str(PROBE), str(BUNDLE)])
    assert fixture["all_invariants"] is True, fixture["failed_invariants"]
    assert all(fixture["excerpt_invariants"].values()), fixture["excerpt_invariants"]
    for slice_bundle in SLICES:
        report = _node([str(PROBE), str(slice_bundle)])
        assert report["all_invariants"] is True, (slice_bundle, report["failed_invariants"])
        assert all(report["excerpt_invariants"].values()), (
            slice_bundle, report["excerpt_invariants"])


def test_committed_excerpt_probe_artifact_is_reproducible():
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = _load(ARTIFACT)
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(OLD_INVARIANTS)
    assert sorted(recorded["excerpt_invariants"]) == sorted(EXCERPT_INVARIANTS)
    fresh = _node([str(PROBE), str(BUNDLE)])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["excerpt_invariants"] == recorded["excerpt_invariants"]
    assert fresh["states"] == recorded["states"]
    assert fresh["excerpt_states"] == recorded["excerpt_states"]


def test_discrimination_control_without_the_excerpt_call_fails_only_the_excerpt_leg(tmp_path):
    """Removing the excerpt call must leave the old list invariants intact."""
    html = PAGE.read_text(encoding="utf-8")
    needle = "  const ex=filterHitExcerpt(p,q);\n"
    assert html.count(needle) == 1, "excerpt call is not the expected one"
    mutant = tmp_path / "no_excerpt.html"
    mutant.write_text(html.replace(needle, '  const ex="";\n', 1), encoding="utf-8")
    broken = _node([str(PROBE), str(BUNDLE), str(mutant)], expect_ok=False)
    assert broken["invariants"] == {
        name: True for name in OLD_INVARIANTS
    }
    assert broken["excerpt_invariants"]["hit_excerpt_shows_matched_term"] is False
    assert broken["excerpt_invariants"][
        "hit_excerpt_strips_markup_and_escapes_html"] is False
    assert broken["excerpt_invariants"][
        "hit_excerpt_matches_local_evidence"] is False


def test_prior_probes_and_page_contract_stay_green():
    reveal = _node([str(PRODUCT / "reveal_view_probe.js"), str(BUNDLE)])
    assert reveal["all_invariants"] is True, reveal["failed_invariants"]
    map_syn = _node([str(PRODUCT / "map_view_probe.js"), "--synthetic"])
    assert map_syn["all_invariants"] is True and len(map_syn["invariants"]) == 10
    detail = _node([str(PRODUCT / "detail_reveal_probe.js"), str(BUNDLE)])
    assert detail["all_invariants"] is True, detail.get("invariants")
    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 131, page.stdout
    assert "a filter match row shows the matched evidence excerpt" in page.stdout
    assert "the filter excerpt strips highlight markup and escapes HTML" in page.stdout
    assert "the filter excerpt is bounded with an ellipsis on long evidence" in page.stdout


def test_audit_readiness_profile_is_pinned_and_dossier_is_green():
    from product import audit_readiness as ar

    prof = ar.select_profile(RUN)
    assert prof["resumed_run_id"] == SNAPSHOT_RUN
    assert prof["predecessor_run_id"] == PREDECESSOR_RUN
    assert prof["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert prof["failed_job"] == "audit"
    assert prof["mechanism_kind"] == "unobserved_logs_unavailable"
    assert prof["annotations_available"] is True
    assert prof["exit_code"] == 1
    assert prof["delta_kind"] == "committed"
    assert prof["changed_files"] == 12
    assert prof["quantum_seconds"] is None
    assert prof["cycle_test"] == f"product/tests/test_cycle_{RUN}.py"
    assert prof["state_block"] == f"cycle_{RUN}_operational_resume"
    for key in ("raw", "resume_diag", "current_report", "inherited_report"):
        assert Path(prof[key]).is_file(), (key, prof[key])
    with pytest.raises(SystemExit):
        ar.select_profile("99999999999")

    dossier = _load(DOSSIER)
    assert dossier["run_id"] == RUN
    assert dossier["resumed_run_id"] == SNAPSHOT_RUN
    assert dossier["predecessor_run_id"] == PREDECESSOR_RUN
    assert dossier["direction_version"] == 68
    assert dossier["failed_checks"] == []
    if dossier.get("skipped_checks"):
        # Bootstrap phase: the dossier is being (re)generated and its own
        # cycle-test check is skipped; the final committed dossier must be
        # full PASS (checked below when re-run with no skipped checks).
        assert set(dossier["skipped_checks"]) <= {
            "cycle_test", "progressive_smoke", "mvp_core_tests"}
    else:
        assert dossier["overall_status"] == "PASS"
        assert len(dossier["checks"]) == 9
        assert all(c["status"] == "PASS" for c in dossier["checks"])
        ids = [c["id"] for c in dossier["checks"]]
        assert ids == ["runtime_preflight", "state_contract", "posture",
                       "resumed_diagnosis", "claim_artifacts", "cycle_test",
                       "progressive_smoke", "mvp_core_tests", "audit_namespace"]
        rd = next(c for c in dossier["checks"] if c["id"] == "resumed_diagnosis")
        assert rd["detail"]["mechanism_kind"] == "unobserved_logs_unavailable"
        assert rd["detail"]["problems"] == []
        assert rd["detail"]["changed_files"] == 12
        resumed = dossier["resumed_run"]
        assert resumed["classification"] == (
            "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
        assert resumed["mechanism"] == "UNOBSERVED"
        assert resumed["exit_code"] == 1
        assert resumed["quantum_seconds"] is None
        assert resumed["durable_delta"] == "COMMITTED_DELTA"
        assert resumed["adjudication"] == "UNADJUDICATED"
        c1 = next(c for c in dossier["claims"] if c["id"] == "C1")
        for needle in ("Independent audit", "17.0 s", "UNOBSERVED",
                       "HTTP 403", "exit code 1", "no cause is asserted"):
            assert needle in c1["claim"], needle
    assert "ACCEPTED" not in json.dumps(dossier)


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
    assert block["durable_delta"]["changed_files"] == 12
    assert block["adjudication"]["status"] == "UNADJUDICATED"
    assert block["adjudication"]["accepted_this_cycle"] is False
    assert block["adjudication"]["gate_minted"] is False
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
                   "UNADJUDICATED", "UNOBSERVED", "Independent audit", "17",
                   SNAPSHOT_HEAD[:8], PREDECESSOR_HEAD[:8], "renderFilterResults",
                   "filterHitExcerpt", "filterHitRow", "exit code 1",
                   "HTTP 403", "unobserved_logs_unavailable", "PASS 9/9",
                   "human_gate_ready", "No frozen bar"):
        assert needle in html, f"resume report missing {needle!r}"
    for forbidden in ("human_gate_ready=true", "machine_gate_ready=true",
                      "packet_admitted=true", "ACCEPTED", "accepted_this_cycle\": true"):
        assert forbidden not in html, forbidden
