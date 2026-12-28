"""Unit tests for the OBSERVED_ZERO_DELTA_GUARD mechanism branch.

Run 52221539440 stopped before any gate because the workflow's own delta
guard (``.github/scripts/run-ox-with-retry.sh:108``, control-plane scope,
recorded never edited) announced ``LEX_ZERO_DELTA_REPAIR`` and exited 67.
``product/audit_step_diagnosis.py`` gained a first-class branch for that
failure mode so the mechanism is stated as OBSERVED evidence instead of
falling back to UNOBSERVED.

The guard's signature is deliberately strict, because the public job page of
the ALL-GREEN team job of run 52219304836 renders exactly the same annotation
text: annotation text on its own must never be enough to call the guard
fired.  These tests pin both directions - the real signature classifies, the
stray and partial signatures do not - from synthetic snapshots only, so they
cannot drift with the committed artifacts.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import audit_step_diagnosis as asd  # noqa: E402

GUARD_MESSAGES = [
    "Process completed with exit code 67.",
    "LEX_ZERO_DELTA_REPAIR",
]


def _step(name, conclusion, *, number=1, started=None, completed=None):
    return {"name": name, "status": "completed" if conclusion != "skipped"
            else "skipped", "conclusion": conclusion, "number": number,
            "started_at": started, "completed_at": completed}


def _team_steps(lane_conclusion="failure"):
    return [
        _step("Validate active MVP producer state", "skipped", number=7),
        _step("Run lane cycle", lane_conclusion, number=6,
              started="2026-12-28T03:52:10Z",
              completed="2026-12-28T03:58:41Z"),
        _step("Enforce lane write scope", "skipped", number=9),
        _step("Persist team snapshot", "success", number=10),
    ]


def _audit_steps(ind_conclusion="skipped"):
    return [
        _step("Independent audit", ind_conclusion, number=5,
              started="2026-12-28T04:00:00Z",
              completed="2026-12-28T04:00:05Z"),
        _step("Enforce audit scope and read gate", "skipped", number=6),
        _step("Persist audit snapshot", "skipped", number=7),
    ]


def _snapshot(*, team_conclusion, team_steps, team_annotations=None,
              audit_conclusion="skipped", audit_steps=None,
              audit_annotations=None, logs=403, run_conclusion="failure"):
    jobs = [
        {"id": 11, "name": "team", "run_id": 1, "conclusion": team_conclusion,
         "steps": team_steps},
        {"id": 22, "name": "audit", "run_id": 1, "conclusion": audit_conclusion,
         "steps": audit_steps if audit_steps is not None else _audit_steps()},
        {"id": 33, "name": "integrate", "run_id": 1, "conclusion": "skipped",
         "steps": []},
    ]
    if team_annotations is not None:
        jobs[0]["annotations"] = [
            {"message": m, "source": "public_job_page_html"}
            for m in team_annotations]
    if audit_annotations is not None:
        jobs[1]["annotations"] = [
            {"message": m, "source": "public_job_page_html"}
            for m in audit_annotations]
    return {
        "schema": "github-actions-run-jobs-snapshot/1",
        "run": {"id": 1, "conclusion": run_conclusion, "status": "completed"},
        "jobs": jobs,
        "logs_endpoint_status": logs,
        "annotations_endpoint_status": 404,
    }


def test_full_guard_signature_classifies_as_observed_zero_delta():
    snap = _snapshot(
        team_conclusion="failure",
        team_steps=_team_steps("failure"),
        team_annotations=GUARD_MESSAGES,
    )
    out = asd.classify(snap)
    assert out["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    mech = out["mechanism"]
    assert mech["status"] == "OBSERVED_ZERO_DELTA_GUARD"
    assert mech["exit_code"] == 67
    assert mech["quantum_expired"] is False
    assert mech["annotations_available"] is True
    assert mech["logs_endpoint_status"] == 403
    assert "NOT a provider, auth, timeout or token failure" in mech["claim"]
    assert "NOT a product defect" in mech["claim"]
    assert "nothing to commit" in mech["claim"]
    # The mechanism stays an orchestration observation: no verdict, no gate,
    # no product defect.
    adj = out["adjudication"]
    assert adj["product_defect"] is False
    assert adj["verdict_written"] is False
    assert "rc-67 zero-delta guard" in adj["next_action"]
    assert "delta guard fired" in adj["control_plane_attention"]


def test_stray_annotation_on_a_green_team_job_never_classifies_as_guard():
    """Regression for the observed attribution anomaly on run 52219304836:
    its team job is green end to end yet its public job page renders
    ``LEX_ZERO_DELTA_REPAIR`` anchored to the successful 'Run lane cycle'
    step.  The guard only ever emits that text together with exit 67 on a
    FAILING job, so a green job's annotation must not flip the mechanism."""
    snap = _snapshot(
        team_conclusion="success",
        team_steps=_team_steps("success"),
        team_annotations=["LEX_ZERO_DELTA_REPAIR"],
        audit_conclusion="failure",
        audit_steps=_audit_steps("failure"),
        audit_annotations=["Process completed with exit code 1."],
        run_conclusion="failure",
    )
    out = asd.classify(snap)
    assert out["classification"] == (
        "AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE")
    assert out["mechanism"]["status"] != "OBSERVED_ZERO_DELTA_GUARD"
    assert out["mechanism"]["status"] == "UNOBSERVED"
    assert out["mechanism"]["exit_code"] == 1


def test_annotation_without_exit_67_is_not_called_the_guard():
    """The annotation text alone (exit code 1, no 67) is not the guard's
    signature, so the mechanism must stay UNOBSERVED rather than upgrading on
    a substring match."""
    snap = _snapshot(
        team_conclusion="failure",
        team_steps=_team_steps("failure"),
        team_annotations=["LEX_ZERO_DELTA_REPAIR",
                          "Process completed with exit code 1."],
    )
    out = asd.classify(snap)
    assert out["classification"] == "TEAM_JOB_LANE_CYCLE_STEP_FAILED_NO_GATE"
    assert out["mechanism"]["status"] == "UNOBSERVED"
    assert out["mechanism"]["exit_code"] == 1


def test_failed_job_without_annotations_stays_unobserved():
    snap = _snapshot(
        team_conclusion="failure",
        team_steps=_team_steps("failure"),
    )
    out = asd.classify(snap)
    assert out["mechanism"]["status"] == "UNOBSERVED"
    assert out["mechanism"]["annotations_available"] is False
    assert out["mechanism"]["exit_code"] is None


def test_quantum_expiry_still_takes_precedence_in_vocabulary():
    """A quantum expiry on the producer leg keeps its own observed status;
    the new branch must not hijack it."""
    snap = _snapshot(
        team_conclusion="failure",
        team_steps=_team_steps("failure"),
        team_annotations=["LEX_WORK_QUANTUM_EXPIRED seconds=2700",
                          "Process completed with exit code 78."],
    )
    out = asd.classify(snap)
    assert out["mechanism"]["status"] == "OBSERVED_QUANTUM_EXPIRED"
    assert out["mechanism"]["quantum_seconds"] == 2700
    assert out["mechanism"]["exit_code"] == 78
