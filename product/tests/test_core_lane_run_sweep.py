"""Offline tests for the public-API core-lane run sweep (cycle 50390358850).

The sweep answers the denominator question a single-run resume cannot: how
many runs of ``core-lane.yml`` exist, how many of them succeeded, and how much
of that population has a committed jobs snapshot in this tree.  These tests
exercise the module with a stubbed HTTP layer (no network, no token) and pin
the committed sweep artifact of record.

Nothing here reads a job log, mints a gate, edits ``.github/**`` or labels a
run accepted or rejected.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import core_lane_run_sweep as sweep  # noqa: E402

ARTIFACT = (REPO_ROOT / "results" / "product" / "orchestration"
            / "CYCLE_50390358850_core_lane_sweep.json")
RUN_ID = "50390358850"


def _run(run_id: int, name: str, conclusion: str | None,
         created: str = "2026-12-01T00:00:00Z") -> dict:
    return {"id": run_id, "name": name, "conclusion": conclusion,
            "created_at": created}


def _stub(pages: list[tuple[int, dict]], calls: list[str]):
    def fetch(url: str, timeout: float = 20.0):
        calls.append(url)
        page = int(url.rsplit("page=", 1)[-1])
        status, payload = pages[page - 1]
        return status, payload
    return fetch


def test_fetch_runs_pages_until_exhausted_and_reports_completeness() -> None:
    calls: list[str] = []
    pages = [
        (200, {"total_count": 120,
               "workflow_runs": [_run(i, f"Core product dirV68 repair0",
                                      "failure") for i in range(100)]}),
        (200, {"total_count": 120,
               "workflow_runs": [_run(100 + i, "Core evaluation dirV68 repair0",
                                      "failure") for i in range(20)]}),
    ]
    got = sweep.fetch_runs(max_pages=3, fetch=_stub(pages, calls))
    assert got["total_count"] == 120
    assert len(got["runs"]) == 120
    assert got["complete"] is True
    assert got["pages_fetched"] == 2
    assert [h.get("status") for h in got["http"]] == [200, 200]
    # page 3 was never requested: the second page was short.
    assert len(calls) == 2


def test_fetch_runs_is_honest_about_http_failure() -> None:
    got = sweep.fetch_runs(max_pages=3, fetch=_stub([(403, {})], []))
    assert got["runs"] == []
    assert got["complete"] is False
    assert got["http"] == [{"page": 1, "status": 403}]


def test_summarise_counts_conclusions_lanes_and_successes() -> None:
    runs = [
        _run(1, "Core product dirV68 repair0", "failure"),
        _run(2, "Core evaluation dirV68 repair0", "failure"),
        _run(3, "Core product dirV68 repair1", "success"),
        _run(4, "Something else entirely", None),
    ]
    out = sweep.summarise(runs)
    assert out["fetched_runs"] == 4
    assert out["conclusion_histogram"] == {"failure": 2, "success": 1, "None": 1}
    assert out["lane_histogram"] == {"UNPARSED": 1, "evaluation": 1, "product": 2}
    assert out["success_count"] == 1
    assert out["success_run_ids"] == ["3"]
    assert out["in_progress_run_ids"] == ["4"]
    assert out["window"]["oldest_created_at"] == out["window"]["newest_created_at"]


def test_latest_committed_snapshot_run_id_is_derived_from_filenames() -> None:
    latest = sweep.latest_committed_snapshot_run_id()
    assert latest is not None and latest.isdigit()
    # The denominator id must be a run this tree actually carries a snapshot
    # for, and it must not silently jump ahead of the committed population.
    assert (sweep.ORCH / f"CYCLE_{latest}_run_jobs_raw.json").is_file()


def test_committed_snapshot_denominator_classifies_every_snapshot() -> None:
    api_ids = ["50385426712", "50383070599", "50390358850"]
    out = sweep.committed_snapshot_denominator(api_ids)
    total = sum(out["classification_histogram"].values())
    assert out["committed_snapshots_classified"] == total
    assert total >= 50
    assert out["unparsable"] == []
    # Coverage is derived from the filesystem, never from a frozen integer.
    # The count legitimately grows every time this lane commits another
    # ``CYCLE_<id>_run_jobs_raw.json`` — cycle 50390358850 added the third
    # one and broke the previous literal ``== 2`` pin — so a hard-coded
    # expectation here would fail the suite for a reason that has nothing to
    # do with the instrument.  The assertions below still prove the sweep
    # counts exactly the snapshots that exist and publishes the remainder.
    expected_covered = sum(
        (sweep.ORCH / f"CYCLE_{rid}_run_jobs_raw.json").is_file()
        for rid in api_ids)
    assert out["snapshots_in_api_population"] == expected_covered
    assert (out["api_runs_without_committed_snapshot"]
            == len(api_ids) - expected_covered)
    assert ("AUDIT_JOB_INDEPENDENT_AUDIT_STEP_FAILED_NO_GATE"
            in out["classification_histogram"])


def test_committed_sweep_artifact_measures_zero_success_over_the_population() -> None:
    art = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    assert art["schema"] == "product-core-lane-run-sweep/1"
    assert art["run_id"] == RUN_ID
    api = art["api_population"]
    assert api["total_count_reported"] == 94
    assert api["complete"] is True
    assert api["http"] == [{"page": 1, "status": 200}]
    assert api["success_count"] == 0
    assert api["success_run_ids"] == []
    assert api["conclusion_histogram"] == {"None": 4, "failure": 90}
    assert api["window"]["oldest_created_at"] == "2026-11-26T11:34:32Z"
    assert api["window"]["newest_created_at"] == "2026-12-18T21:17:59Z"
    assert api["lane_histogram"]["product"] == 52
    assert api["lane_histogram"]["evaluation"] == 40

    denom = art["committed_snapshot_denominator"]
    assert denom["committed_snapshots_classified"] == 49
    assert sum(denom["classification_histogram"].values()) == 49

    streak = art["trailing_streak_from_committed_bytes"]
    assert streak["streak_length"] == 2
    assert streak["streak_run_ids"] == ["50383070599", "50385426712"]
    assert streak["streak_step_seconds"] == [17.0, 16.0]

    finding = art["finding"]
    assert finding["zero_success_in_recorded_population"] is True
    assert finding["denominator_is_api_total_count"] == 94
    # The two denominators are published side by side, never merged.
    assert "lower bound" in finding["note"]
    assert "no gate is minted" in art["claim_ceiling"]
