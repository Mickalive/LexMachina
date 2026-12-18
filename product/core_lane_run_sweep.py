#!/usr/bin/env python3
"""Bounded public-API sweep of the recorded ``core-lane.yml`` run population.

Why this exists
---------------
An operational resume diagnoses ONE run.  That is necessary but it cannot
answer the question the next auditor and the control plane actually ask: *is
this a lane-specific failure or a systemic one?*  Product run 50385426712's
audit leg died 16 s after a green team job, exactly like its predecessor, and
:class:`product.audit_fast_fail.recurrence` measures the streak over committed
snapshots only - snapshots exist for a minority of the runs, so a streak of 2
is a lower bound over an unknown denominator.

This instrument supplies the denominator, from one public endpoint only:

1. **Run population** - ``GET /repos/{owner}/{repo}/actions/workflows/
   core-lane.yml/runs`` is paged (bounded, default 3 pages x 100) and reduced
   to a conclusion histogram, a per-lane histogram and the recorded time
   window.  The success list is published verbatim; an empty success list is a
   measured fact, not a claim about why.
2. **Offline denominator** - every committed ``CYCLE_*_run_jobs_raw.json`` is
   re-classified with :func:`product.audit_step_diagnosis.classify`, so the
   share of the population that has a committed jobs snapshot is known instead
   of assumed, and the streak from :mod:`product.audit_fast_fail` is carried
   through rather than re-derived.
3. **Scope discipline** - the sweep reads no job logs, mints no gate, edits
   nothing in ``.github/**`` and labels no run accepted or rejected.  The
   mechanism of any failure stays with
   :mod:`product.audit_step_signature`, which is explicit that the CI error
   line is an INFERENCE_SUPPORTED_BY_LOCAL_REPRODUCTION.

Usage
-----
    python3 product/core_lane_run_sweep.py --run-id 50390358850 \\
        --out results/product/orchestration/CYCLE_50390358850_core_lane_sweep.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product.audit_fast_fail import recurrence  # noqa: E402
from product.audit_step_diagnosis import classify  # noqa: E402
from product.ci_run_evidence import DEFAULT_REPO, http_fetch  # noqa: E402

SCHEMA = "product-core-lane-run-sweep/1"
WORKFLOW = "core-lane.yml"
ORCH = REPO_ROOT / "results" / "product" / "orchestration"
LANE_RE = re.compile(r"^Core\s+(\S+)\s+dirV(\d+)")
MAX_PAGES_DEFAULT = 3


def fetch_runs(repo: str = DEFAULT_REPO, per_page: int = 100,
               max_pages: int = MAX_PAGES_DEFAULT,
               fetch=http_fetch) -> dict[str, Any]:
    """Page the workflow's public run list.  Never raises on HTTP errors."""
    runs: list[dict] = []
    statuses: list[dict] = []
    total_count: int | None = None
    for page in range(1, max_pages + 1):
        url = (f"https://api.github.com/repos/{repo}/actions/workflows/"
               f"{WORKFLOW}/runs?per_page={per_page}&page={page}")
        try:
            status, payload = fetch(url)
        except Exception as exc:  # noqa: BLE001 - network is never fatal here
            statuses.append({"page": page, "error": f"{type(exc).__name__}: {exc}"})
            break
        statuses.append({"page": page, "status": status})
        if status != 200 or not isinstance(payload, dict):
            break
        total_count = payload.get("total_count", total_count)
        batch = payload.get("workflow_runs") or []
        runs.extend(r for r in batch if isinstance(r, dict))
        if len(batch) < per_page:
            break
    return {
        "runs": runs,
        "total_count": total_count,
        "pages_fetched": len(statuses),
        "http": statuses,
        "complete": (total_count is not None and len(runs) >= int(total_count)),
    }


def summarise(runs: list[dict]) -> dict[str, Any]:
    conclusions = Counter(str(r.get("conclusion")) for r in runs)
    lanes: Counter = Counter()
    for r in runs:
        m = LANE_RE.match(str(r.get("name") or ""))
        lanes[m.group(1) if m else "UNPARSED"] += 1
    created = sorted(str(r.get("created_at")) for r in runs if r.get("created_at"))
    successes = [str(r.get("id")) for r in runs if r.get("conclusion") == "success"]
    in_progress = [str(r.get("id")) for r in runs if r.get("conclusion") is None]
    return {
        "fetched_runs": len(runs),
        "conclusion_histogram": dict(sorted(conclusions.items())),
        "lane_histogram": dict(sorted(lanes.items())),
        "success_run_ids": successes,
        "success_count": len(successes),
        "in_progress_run_ids": in_progress,
        "window": {"oldest_created_at": created[0] if created else None,
                   "newest_created_at": created[-1] if created else None},
        "run_ids": [str(r.get("id")) for r in runs],
    }


def committed_snapshot_denominator(run_ids: list[str]) -> dict[str, Any]:
    """How much of the API population has a committed jobs snapshot offline."""
    rows: list[dict] = []
    unparsable: list[str] = []
    for path in sorted(ORCH.glob("CYCLE_*_run_jobs_raw.json")):
        try:
            snap = json.loads(path.read_text(encoding="utf-8"))
            rec = classify(snap)
        except Exception as exc:  # noqa: BLE001 - reported, never fatal
            unparsable.append(f"{path.name}: {type(exc).__name__}: {exc}")
            continue
        run_id = str(rec.get("run_id") or "").strip()
        if not run_id.isdigit():
            m = re.match(r"CYCLE_(\d+)_run_jobs_raw\.json$", path.name)
            if not m:
                unparsable.append(f"{path.name}: run id not derivable")
                continue
            run_id = m.group(1)
        rows.append({"run_id": run_id,
                     "classification": str(rec.get("classification")),
                     "file": path.name})
    hist = Counter(r["classification"] for r in rows)
    api_ids = set(run_ids)
    covered = sorted(r["run_id"] for r in rows if r["run_id"] in api_ids)
    return {
        "committed_snapshots_classified": len(rows),
        "classification_histogram": dict(sorted(hist.items())),
        "snapshots_in_api_population": len(covered),
        "api_runs_without_committed_snapshot": (len(api_ids) - len(covered)
                                                if api_ids else None),
        "unparsable": unparsable,
        "rows": rows,
    }


def latest_committed_snapshot_run_id() -> str | None:
    """Greatest run id that has a committed ``CYCLE_<id>_run_jobs_raw.json``.

    The streak is measured *as of the newest committed snapshot*, not as of
    the executing run: ``recurrence()`` returns ``available: false`` for a
    target that has no snapshot of its own, and a sweep run normally does not
    have one yet.  Naming the as-of id keeps the number reproducible instead
    of silently reading as this run's own streak.
    """
    ids: list[int] = []
    for path in ORCH.glob("CYCLE_*_run_jobs_raw.json"):
        m = re.match(r"CYCLE_(\d+)_run_jobs_raw\.json$", path.name)
        if m:
            ids.append(int(m.group(1)))
    return str(max(ids)) if ids else None


def build(run_id: str, repo: str = DEFAULT_REPO, max_pages: int = MAX_PAGES_DEFAULT,
          fetch=http_fetch) -> dict[str, Any]:
    fetched = fetch_runs(repo=repo, max_pages=max_pages, fetch=fetch)
    population = summarise(fetched["runs"])
    denominator = committed_snapshot_denominator(population["run_ids"])
    streak_target = latest_committed_snapshot_run_id() or run_id
    streak = recurrence(streak_target)
    zero_success = population["success_count"] == 0 and bool(
        population["conclusion_histogram"])
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "run_id": run_id,
        "repo": repo,
        "workflow": WORKFLOW,
        "api_population": {
            "total_count_reported": fetched["total_count"],
            "pages_fetched": fetched["pages_fetched"],
            "complete": fetched["complete"],
            "http": fetched["http"],
            **population,
        },
        "committed_snapshot_denominator": denominator,
        "trailing_streak_from_committed_bytes": {
            k: streak.get(k) for k in
            ("available", "snapshots_classified", "classification",
             "streak_length", "streak_run_ids", "streak_step_seconds",
             "unparsable")
        },
        "finding": {
            "zero_success_in_recorded_population": zero_success,
            "statement": (
                "every recorded run of this workflow in the swept window has "
                "conclusion != success" if zero_success else
                "the recorded population contains at least one success"),
            "denominator_is_api_total_count": fetched["total_count"],
            "note": (
                "the streak above counts only runs with a committed jobs "
                "snapshot, so it is a lower bound over the API population; the "
                "two numbers are published side by side and never merged"),
        },
        "claim_ceiling": (
            "Public unauthenticated run-list API plus committed in-tree "
            "snapshots only. No job log was read, no gate is minted, no run is "
            "labelled accepted or rejected, .github/** is not edited, and no "
            "failure mechanism is asserted here (that stays with "
            "product/audit_step_signature.py, which marks the CI error line an "
            "inference)."),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES_DEFAULT)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    record = build(args.run_id, repo=args.repo, max_pages=args.max_pages)
    out = Path(args.out)
    if not out.is_absolute():
        out = REPO_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "api_population": record["api_population"]["conclusion_histogram"],
        "total_count": record["api_population"]["total_count_reported"],
        "success_count": record["api_population"]["success_count"],
        "committed_snapshots": record["committed_snapshot_denominator"][
            "committed_snapshots_classified"],
        "streak_length": record["trailing_streak_from_committed_bytes"][
            "streak_length"],
        "zero_success_in_recorded_population": record["finding"][
            "zero_success_in_recorded_population"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
