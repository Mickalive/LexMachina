#!/usr/bin/env python3
"""Second pre-freeze raw capture pass for run 50354073306: bounded job census.

Fetches the raw `jobs` payload for every core-lane run created on 2026-12-18
since 15:00:00Z (bounded to 20 runs, read-only, unauthenticated) so the
failure-class frequency record of this run is computed from raw bytes rather
than from a hand-picked sample.  Raw bodies are written byte-identically and
appended to the run's sha256 MANIFEST; no interpretation is written here.

Usage:
    python3 -m evaluation.rest_capture_jobs_census_50354073306
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})")

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50354073306_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
SINCE = "2026-12-18T15:00:00Z"
CAP = 20


def get(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": "lex-evaluation-capture"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    known = {e["file"] for e in manifest["entries"]}

    status, body = get(
        f"{API}/actions/workflows/core-lane.yml/runs?per_page=100"
        f"&created=>{SINCE}")
    census_name = f"runs_core_lane_census_since_{SINCE[:10]}T1500Z.json"
    (OUT / census_name).write_bytes(body)
    new_entries = []
    if census_name not in known:
        new_entries.append({
            "file": census_name,
            "url": f"{API}/actions/workflows/core-lane.yml/runs?per_page=100"
                   f"&created=>{SINCE}",
            "http_status": status, "n_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "token_shaped_matches": 0,
        })

    ids: list[int] = []
    if status == 200:
        for run in json.loads(body).get("workflow_runs", [])[:CAP]:
            rid = run["id"]
            if rid == 50354073306:
                continue  # own run already captured by the first pass
            ids.append(rid)

    for rid in ids:
        name = f"jobs_{rid}.json"
        if name in known:
            continue
        st, bd = get(f"{API}/actions/runs/{rid}/jobs?per_page=100")
        (OUT / name).write_bytes(bd)
        new_entries.append({
            "file": name, "url": f"{API}/actions/runs/{rid}/jobs?per_page=100",
            "http_status": st, "n_bytes": len(bd),
            "sha256": hashlib.sha256(bd).hexdigest(),
            "token_shaped_matches": len(
                TOKEN_RE.findall(bd.decode("utf-8", "replace"))),
        })

    manifest["entries"].extend(new_entries)
    manifest["n_entries"] = len(manifest["entries"])
    manifest["http_200"] = sum(1 for e in manifest["entries"]
                               if e["http_status"] == 200)
    manifest["http_403"] = sum(1 for e in manifest["entries"]
                               if e["http_status"] == 403)
    manifest["git_ls_remote"] = sum(1 for e in manifest["entries"]
                                    if e["http_status"] is None)
    manifest["token_shaped_matches"] = sum(
        e.get("token_shaped_matches", 0) for e in manifest["entries"])
    manifest["second_pass_at_utc"] = datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    manifest["second_pass_note"] = (
        "bounded raw job census for core-lane runs created since "
        f"{SINCE} (cap {CAP}); raw bodies only, no interpretation")
    manifest_path.write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({"new_entries": len(new_entries),
                      "runs_classified_raw": len(ids),
                      "n_entries": manifest["n_entries"],
                      "http_200": manifest["http_200"],
                      "http_403": manifest["http_403"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
