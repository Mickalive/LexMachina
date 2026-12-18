"""Cycle 50346146787 - fast-fail diagnosis of the recurring audit-step death.

Why this test file exists
-------------------------
Run 50341527624's team job was green end to end and its audit job still
produced no gate: the ``Independent audit`` step failed after 16.0 s with exit
code 1.  The previous run failed the same step after 17.0 s.  ``product/
audit_fast_fail.py`` turns that from a story into three recomputable numbers -
pre-flight gates indicated, retry-wrapper auth-class coverage, and the trailing
streak of identically classified committed snapshots - and this file pins all
three, including the discriminating halves (mutate the input and the number
must move), so the next resume cannot quietly re-narrate them.

Scope: orchestration forensics over committed public run/jobs snapshots plus a
read-only inspection of ``.github/**``.  No gate is minted, no run is accepted
or rejected, no frozen bar, rubric or verdict contract is read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import audit_fast_fail as aff  # noqa: E402
from product import audit_step_diagnosis as asd  # noqa: E402

RUN_ID = "50341527624"
RAW = aff.ORCH / f"CYCLE_{RUN_ID}_run_jobs_raw.json"
ART = aff.ORCH / f"CYCLE_{RUN_ID}_audit_fast_fail.json"
WRAPPER = aff.WRAPPER


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _without_timestamps(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if k != "generated_at"}


# ---------------------------------------------------------------------------
# 1. The committed artifact reproduces from the committed snapshot
# ---------------------------------------------------------------------------

def test_artifact_reproduces_from_the_committed_snapshot() -> None:
    assert RAW.is_file(), "the run/jobs snapshot is the instrument's input"
    assert ART.is_file(), "the cycle must publish its diagnosis artifact"
    fresh = aff.build(RUN_ID, _load(RAW))
    assert _without_timestamps(fresh) == _without_timestamps(_load(ART))


def test_the_fast_fail_shape_is_what_the_instrument_is_for() -> None:
    art = _load(ART)
    assert art["fast_fail"] is True
    assert art["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
    )
    assert art["independent_audit_step_seconds"] <= aff.FAST_FAIL_SECONDS
    assert art["exit_code"] == 1
    assert art["logs_endpoint_status"] == 403
    assert art["gate_file_written"] is False
    assert art["integration"]["conclusion"] == "skipped"
    # The mechanism stays unobserved: no log body was read.
    assert art["mechanism_status"] == "UNOBSERVED"


# ---------------------------------------------------------------------------
# 2. The streak is measured from bytes, not narrated
# ---------------------------------------------------------------------------

def test_recurrence_is_recomputed_from_every_committed_snapshot() -> None:
    art = _load(ART)["recurrence"]
    assert art["available"] is True
    assert art["unparsable"] == []
    # Recompute independently: classify every committed snapshot here.
    rows = []
    target = int(RUN_ID)
    for path in aff.ORCH.glob("CYCLE_*_run_jobs_raw.json"):
        snap = _load(path)
        rec = asd.classify(snap)
        run_id = str(rec["run_id"] or "")
        if not run_id.isdigit():
            run_id = path.name[len("CYCLE_"):].split("_", 1)[0]
        # Reproducibility is as-of the artifact's own run: later snapshots
        # must not retroactively change a historical artifact's recount.
        if int(run_id) <= target:
            rows.append((int(run_id), rec["classification"]))
    rows.sort()
    streak = [r for r in rows if r[0] <= target]
    tail = []
    for row in reversed(streak):
        if row[0] == target:
            tail.append(row)
            continue
        if row[1] == streak[-1][1]:
            tail.append(row)
        else:
            break
    tail.reverse()
    assert art["snapshots_classified"] == len(rows)
    assert art["streak_run_ids"] == [str(r[0]) for r in tail]
    assert art["streak_length"] == len(tail)
    # The measured fact this cycle publishes: the same audit-step death
    # repeats, fast, on every committed run of the trailing streak.
    assert art["streak_length"] >= 5
    assert art["streak_run_ids"][-1] == RUN_ID
    assert all(s is not None and s <= aff.FAST_FAIL_SECONDS
               for s in art["streak_step_seconds"])


# ---------------------------------------------------------------------------
# 3. The retry wrapper's transient contract (read-only inspection)
# ---------------------------------------------------------------------------

def test_auth_class_failures_are_not_retried_by_the_wrapper() -> None:
    cov = aff.wrapper_retry_coverage(WRAPPER)
    assert cov["available"] is True
    assert cov["network_re_present"] is True
    coverage = cov["transient_signature_coverage"]
    assert coverage["http_429"] is True
    assert coverage["http_503"] is True
    assert coverage["connection_reset"] is True
    assert coverage["http_401"] is False
    assert coverage["http_403"] is False
    assert coverage["http_404"] is False
    assert cov["auth_class_retried"] is False
    # Recorded, never edited: the lane does not touch .github/**.
    assert cov["path"] == ".github/scripts/run-ox-with-retry.sh"


def test_coverage_measurement_is_discriminating(tmp_path: Path) -> None:
    """A wrapper whose NETWORK_RE covers 401 must read auth_class_retried=True."""
    covered = tmp_path / "run-ox-with-retry.sh"
    covered.write_text(
        "NETWORK_RE='(HTTP[^0-9]*(401|403|404|429|500)|timeout)'\n",
        encoding="utf-8",
    )
    cov = aff.wrapper_retry_coverage(covered)
    assert cov["transient_signature_coverage"]["http_401"] is True
    assert cov["auth_class_retried"] is True

    missing = tmp_path / "no_network_re.sh"
    missing.write_text("#!/usr/bin/env bash\necho hi\n", encoding="utf-8")
    cov2 = aff.wrapper_retry_coverage(missing)
    assert cov2["network_re_present"] is False
    assert cov2["auth_class_retried"] is False

    absent = aff.wrapper_retry_coverage(tmp_path / "absent.sh")
    assert absent["available"] is False


# ---------------------------------------------------------------------------
# 4. Pre-flight gates: absence of evidence, labelled as such
# ---------------------------------------------------------------------------

def test_no_wrapper_pre_flight_gate_is_indicated() -> None:
    gates = aff.preflight_gate_indications(_load(RAW))
    assert gates["captured_annotation_messages"] >= 1
    assert gates["markers_indicated"] == []
    assert gates["any_pre_flight_gate_indicated"] is False
    assert "ABSENCE-OF-EVIDENCE" in gates["deduction"]


def test_pre_flight_indication_is_discriminating() -> None:
    synthetic = {
        "jobs": [],
        "annotations": {"123": [{"message": "::error::LEX_NO_HEALTHY_FREE_TOOL_MODEL"}]},
    }
    gates = aff.preflight_gate_indications(synthetic)
    assert gates["any_pre_flight_gate_indicated"] is True
    assert gates["markers_indicated"] == ["LEX_NO_HEALTHY_FREE_TOOL_MODEL"]

    none_captured = {"jobs": [], "annotations": {}}
    assert aff.preflight_gate_indications(none_captured)[
        "any_pre_flight_gate_indicated"] is False


# ---------------------------------------------------------------------------
# 5. Claim discipline: hedged, and never an auditor-namespace write
# ---------------------------------------------------------------------------

def test_claim_is_hedged_and_mints_no_gate() -> None:
    art = _load(ART)
    claim = art["claim"]
    assert claim.startswith("INFERENCE, NOT A LOG-BACKED CAUSE")
    assert "NO LOG BODY WAS READ" in claim
    assert "not a product defect" in claim
    assert "control-plane scope" in art["control_plane"]
    assert "gate is minted" in art["claim_ceiling"].lower()
    # The producer never writes the auditor namespace and never mints a gate.
    assert not (REPO_ROOT / "results" / "audit" / "product"
                / f"CYCLE_{RUN_ID}_GATE.json").exists()
    # Every path this instrument writes stays in the product-owned namespace.
    out = aff.ORCH / f"CYCLE_{RUN_ID}_audit_fast_fail.json"
    assert out.is_file() and out.is_relative_to(REPO_ROOT / "results" / "product")


def test_the_instrument_refuses_a_missing_snapshot(tmp_path: Path) -> None:
    rc = aff.main(["--run-id", "0", "--raw", str(tmp_path / "absent.json"),
                   "--out", str(tmp_path / "out.json")])
    assert rc == 2
    assert not (tmp_path / "out.json").exists()


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
