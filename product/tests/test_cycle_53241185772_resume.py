"""Operational resume of run 53236763303 — diagnosis + reveal→map landing leg.

Run 53236763303's producer (team job) succeeded: its state validation and
write-scope steps passed and it persisted snapshot `a01720e9` (two commits
over predecessor `dfd1d947`: map view control + live fixture evidence).  The
independent-audit job then failed at the `Independent audit` step after 16 s
with exit code 1, so the gate-reader and persist steps were skipped, no audit
ref and no gate exist and the snapshot is UNADJUDICATED.

This module pins the resume's claims from committed bytes only:

1. **Diagnosis** - classification `AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE`
   from the committed public run/jobs snapshot; job logs are HTTP 403 so the
   mechanism stays `UNOBSERVED` (no provider/auth/timeout claimed); no gate,
   no audit ref, no accept commit.
2. **Durable delta** - snapshot `a01720e9` is a real committed 8-file delta
   over predecessor `dfd1d947`, not a zero-delta persist.
3. **Prior deliverable re-verified** - the map view controls (10/10 probe
   invariants) and the list→map reveal leg stay green on fixture content.
4. **Small display-only delta** - revealing a filter-hidden authority under an
   active zoom/pan now recomputes `PTS` before `showDetail()` so
   `ensureOnScreen()` finds the restored row and lands it on the visible
   canvas; `reveal_view_probe.js` pins this on synthetic + fixture + offline
   slices with a discrimination control that removes the one recompute line.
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

RUN = "53241185772"
SNAPSHOT_RUN = "53236763303"
PREDECESSOR_RUN = "53075608384"
SNAPSHOT_HEAD = "a01720e9667f93c6fa98ead98a271d1db8e5c744"
PREDECESSOR_HEAD = "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f"

ORCH = ROOT / "results" / "product" / "orchestration"
RAW = ORCH / f"CYCLE_{SNAPSHOT_RUN}_run_jobs_raw.json"
DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_resume_diagnosis.json"
STEP_DIAG = ORCH / f"CYCLE_{SNAPSHOT_RUN}_audit_step_diagnosis.json"
STATE = ROOT / "state" / "product.json"
REPORT = ROOT / "reports" / "product" / f"CYCLE_{RUN}.md"
ARTIFACT = ROOT / "results" / "product" / "reveal_view" / f"CYCLE_{RUN}.json"
PAGE = PRODUCT / "static" / "query.html"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
PROBE = PRODUCT / "reveal_view_probe.js"
NODE = shutil.which("node")
SLICES = sorted((ROOT / "results" / "product" / "offline_slice").glob("40247189361-*/*.bundle.json"))

REVEAL_INVARIANTS = [
    "hidden_after_pan",
    "reveal_brings_point_on_screen",
    "reveal_pans_without_zooming",
    "reveal_keeps_selection_and_clears_notice",
    "identity_reveal_keeps_identity_view",
    "reveal_preserves_bundle_bytes",
]

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/reveal_view_probe.js unavailable",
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
    assert mech["exit_code"] == 1
    # the committed step-diagnosis agrees with the resume diagnosis
    step = _load(STEP_DIAG)
    assert step["classification"] == orch["classification"]
    assert step["audit"]["failed_step"] == "Independent audit"


def test_raw_snapshot_records_the_audit_step_and_unavailable_logs():
    raw = _load(RAW)
    assert raw["schema"] == "lex-github-run-jobs-snapshot/1"
    assert raw["logs_endpoint_status"] == 403
    assert raw["run"]["id"] == 53236763303
    assert raw["run"]["conclusion"] == "failure"
    jobs = {j["name"]: j for j in raw["jobs"]}
    assert jobs["team"]["conclusion"] == "success"
    assert jobs["audit"]["conclusion"] == "failure"
    assert jobs["integrate"]["conclusion"] == "skipped"
    audit_steps = {s["name"]: s for s in jobs["audit"]["steps"]}
    assert audit_steps["Independent audit"]["conclusion"] == "failure"
    assert audit_steps["Enforce audit scope and read gate"]["conclusion"] == "skipped"
    assert audit_steps["Persist audit snapshot"]["conclusion"] == "skipped"


def test_durable_delta_is_the_committed_two_commit_snapshot():
    diag = _load(DIAG)
    delta = diag["durable_delta"]
    assert delta["classification"] == "COMMITTED_DELTA"
    assert delta["snapshot_head"] == SNAPSHOT_HEAD
    assert delta["predecessor_head"] == PREDECESSOR_HEAD
    assert delta["changed_files"] == 8
    sample = delta["changed_paths_sample"]
    assert "product/static/query.html" in sample
    assert "product/map_view_probe.js" in sample
    assert "results/product/map_view/CYCLE_53236763303_live.json" in sample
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
    # no producer-authored gate anywhere for this chain or this resume
    for rel in (
        f"results/audit/product/CYCLE_{SNAPSHOT_RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{SNAPSHOT_RUN}.md",
        f"results/audit/product/CYCLE_{RUN}_GATE.json",
        f"reports/audit/product/CYCLE_{RUN}.md",
    ):
        assert not (ROOT / rel).exists(), rel


def test_reveal_view_probe_passes_on_synthetic_fixture_and_slices():
    synthetic = _node([str(PROBE)])
    assert synthetic["schema"] == "product-reveal-view-probe/1"
    assert synthetic["all_invariants"] is True, synthetic["failed_invariants"]
    assert sorted(synthetic["invariants"]) == sorted(REVEAL_INVARIANTS)
    assert synthetic["states"]["hidden_after_pan"]["target_in_pts"] is False
    assert synthetic["states"]["hidden_after_pan"]["notice"] is True

    fixture = _node([str(PROBE), str(BUNDLE)])
    assert fixture["all_invariants"] is True, fixture["failed_invariants"]
    assert fixture["n_decisions"] == 105
    assert fixture["states"]["hidden_after_pan"]["all_points_off_canvas"] is True
    assert fixture["states"]["reveal_brings_point_on_screen"]["filter_after"] == ""
    assert fixture["states"]["reveal_pans_without_zooming"]["zoom_before"] == \
        fixture["states"]["reveal_pans_without_zooming"]["zoom_after"]

    for slice_bundle in SLICES:
        report = _node([str(PROBE), str(slice_bundle)])
        assert report["all_invariants"] is True, (slice_bundle, report["failed_invariants"])


def test_committed_reveal_view_artifact_is_reproducible():
    assert ARTIFACT.is_file(), ARTIFACT
    recorded = _load(ARTIFACT)
    assert recorded["schema"] == "product-reveal-view-probe/1"
    assert recorded["all_invariants"] is True, recorded["failed_invariants"]
    assert sorted(recorded["invariants"]) == sorted(REVEAL_INVARIANTS)
    fresh = _node([str(PROBE), str(BUNDLE)])
    assert fresh["invariants"] == recorded["invariants"]
    assert fresh["states"] == recorded["states"]
    assert fresh["n_decisions"] == 105


def test_discrimination_control_without_pre_reveal_recompute_is_detected(tmp_path):
    """Removing the one recompute line must leave the revealed point off-canvas."""
    html = PAGE.read_text(encoding="utf-8")
    needle = "  draw();\n  /* Rebuild the panel against the NEW visible map"
    assert html.count(needle) == 1, "pre-reveal draw is not the expected one"
    mutant = tmp_path / "no_pre_reveal_draw.html"
    mutant.write_text(
        html.replace(needle, "  /* Rebuild the panel against the NEW visible map", 1),
        encoding="utf-8",
    )
    broken = _node([str(PROBE), str(BUNDLE), str(mutant)], expect_ok=False)
    assert broken["invariants"]["reveal_brings_point_on_screen"] is False
    assert broken["invariants"]["reveal_pans_without_zooming"] is False
    # the prior leg's own invariants must not be the thing that broke
    assert broken["invariants"]["hidden_after_pan"] is True
    assert broken["invariants"]["reveal_preserves_bundle_bytes"] is True


def test_prior_cycle_deliverables_stay_green_after_the_reveal_fix():
    map_syn = _node([str(PRODUCT / "map_view_probe.js"), "--synthetic"])
    assert map_syn["all_invariants"] is True, map_syn["failed_invariants"]
    assert len(map_syn["invariants"]) == 10

    map_fix = _node([str(PRODUCT / "map_view_probe.js"), str(BUNDLE)])
    assert map_fix["all_invariants"] is True, map_fix["failed_invariants"]
    assert map_fix["invariants"]["identity_default"] is True

    detail = _node([str(PRODUCT / "detail_reveal_probe.js"), str(BUNDLE)])
    assert detail["all_invariants"] is True, detail.get("invariants")
    assert detail["n_decisions"] == 105

    page = subprocess.run(
        [NODE, str(PRODUCT / "verify_query_page.js"), str(BUNDLE)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    assert page.returncode == 0, page.stdout + page.stderr
    match = re.search(r"PASS (\d+) assertions", page.stdout)
    assert match and int(match.group(1)) >= 120, page.stdout
    assert "revealOnMap repaints the hidden decision with its selection ring" in page.stdout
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
    assert block["durable_delta"]["changed_files"] == 8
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
                   "a01720e9", "dfd1d947", "revealOnMap", "reveal_brings_point_on_screen",
                   "No frozen bar", "human_gate_ready"):
        assert needle in html, f"resume report missing {needle!r}"
