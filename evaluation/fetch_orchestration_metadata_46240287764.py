#!/usr/bin/env python3
"""Fetch PUBLIC orchestration metadata for evaluation run 46240287764.

Inputs are GitHub REST *metadata*, check-run annotations and step conclusions.
Job LOGS are never fetched (they return HTTP 403 without admin rights) and no
log line is quoted anywhere downstream.  Older-chain runs are reused verbatim
from the committed metadata of operational-resume run 46232851043; only the
runs after that snapshot are fetched fresh.  Measurement/network_calls of the
frozen benchmark are unaffected: this is a non-measurement input gather.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results" / "evaluation" / "operational_resume_46240287764" / "api" / \
      "orchestration_metadata_46240287764.json"
PRIOR = REPO / "results" / "evaluation" / "operational_resume_46232851043" / "api" / \
        "orchestration_metadata_46232851043.json"
API = "https://api.github.com/repos/Mickalive/LexMachina"
REUSE_RUNS = ["46227244756", "46231844540", "46231943765", "46232054393",
              "46232242979", "46232420311", "46232632083", "46232851043"]
FETCH_RUNS = ["46236290712", "46236469993", "46240078821", "46240287764"]


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lexmachina-eval-resume"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def main() -> int:
    prev = json.loads(PRIOR.read_text(encoding="utf-8"))
    meta = {"schema": "lex-evaluation-orchestration-metadata/1",
            "run": "46240287764",
            "fetched_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source": "GET api.github.com/repos/Mickalive/LexMachina/actions (public, unauthenticated) "
                      "+ check-run annotations API; job logs are HTTP 403 and are never quoted",
            "log_availability": "HTTP 403 without admin rights (not fetched)",
            "reused_from": PRIOR.relative_to(REPO).as_posix(),
            "reused_run_ids": REUSE_RUNS, "fresh_fetched_run_ids": FETCH_RUNS,
            "runs": {k: prev["runs"][k] for k in REUSE_RUNS if k in prev["runs"]},
            "jobs": {k: prev["jobs"][k] for k in REUSE_RUNS if k in prev["jobs"]},
            "steps": {k: v for k, v in prev["steps"].items()
                      if k.split(":")[0] in REUSE_RUNS},
            "annotations": {}}

    for rid in FETCH_RUNS:
        run = get(f"{API}/actions/runs/{rid}")
        meta["runs"][rid] = {k: run.get(k) for k in
                             ("id", "name", "status", "conclusion", "created_at",
                              "updated_at", "run_started_at", "event", "head_sha",
                              "head_branch", "run_attempt", "html_url")}
        jobs = get(f"{API}/actions/runs/{rid}/jobs").get("jobs", [])
        meta["jobs"][rid] = [{k: j.get(k) for k in
                              ("id", "name", "status", "conclusion", "started_at",
                               "completed_at")} for j in jobs]
        for j in jobs:
            meta["steps"][f"{rid}:{j['name']}"] = [
                {k: s.get(k) for k in ("number", "name", "status", "conclusion",
                                       "started_at", "completed_at")}
                for s in j.get("steps", [])]
        # public check-run annotations: no log line is read
        try:
            crs = get(f"{API}/commits/{run['head_sha']}/check-runs?per_page=100") \
                .get("check_runs", [])
            for c in crs:
                if c.get("name") != "team" or c.get("conclusion") != "failure":
                    continue
                if f"/runs/{rid}/" not in (c.get("details_url") or ""):
                    continue
                if (c.get("output") or {}).get("annotations_count", 0):
                    ann = get(f"{API}/check-runs/{c['id']}/annotations")
                    meta["annotations"][f"{rid}:team"] = [
                        {k: a.get(k) for k in ("path", "start_line", "message",
                                               "annotation_level", "title")}
                        for a in ann]
        except Exception as exc:  # rate limit / missing annotations: disclose, do not fabricate
            meta["annotations"][f"{rid}:team"] = [
                {"message": f"annotation fetch unavailable: {type(exc).__name__}"}]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"written": OUT.relative_to(REPO).as_posix(),
                      "runs": len(meta["runs"]),
                      "annotated": sorted(meta["annotations"])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
