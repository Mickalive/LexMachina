#!/usr/bin/env python3
"""Pre-freeze raw public-REST capture for operational-resume run 50342982623.

Read-only, unauthenticated GitHub REST GETs plus one read-only `git ls-remote`.
No credential is read, used or written. Writes raw byte-identical bodies plus a
sha256 MANIFEST under results/evaluation/orchestration/50342982623_github_api/.

Usage:
    python3 -m evaluation.rest_capture_50342982623
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50342982623_github_api"
API = "https://api.github.com/repos/Mickalive/LexMachina"
TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._-]{20,})")

# Failed run being resumed: team leg succeeded, audit leg failed at step 5.
TARGETS = [
    ("run_50337940969.json", f"{API}/actions/runs/50337940969"),
    ("jobs_50337940969.json", f"{API}/actions/runs/50337940969/jobs?per_page=100"),
    ("annotations_audit_job_155298965712.json",
     f"{API}/check-runs/155298965712/annotations"),
    ("annotations_team_job_155282605774.json",
     f"{API}/check-runs/155282605774/annotations"),
    ("job_logs_155298965712.json", f"{API}/actions/jobs/155298965712/logs"),
    # Predecessor of the resumed run (the audit-leg chain recorded byte-exact there).
    ("jobs_50332727115.json", f"{API}/actions/runs/50332727115/jobs?per_page=100"),
    # Factory-wide audit-leg census: every observable core-lane run.
    ("runs_core_lane_census.json",
     f"{API}/actions/workflows/core-lane.yml/runs?per_page=100"),
    # Sampled audit legs across both lanes and across 3 h of wall time.
    ("jobs_census_50338982651.json", f"{API}/actions/runs/50338982651/jobs?per_page=100"),
    ("jobs_census_50333217024.json", f"{API}/actions/runs/50333217024/jobs?per_page=100"),
    ("jobs_census_50328442359.json", f"{API}/actions/runs/50328442359/jobs?per_page=100"),
    ("jobs_census_50304599037.json", f"{API}/actions/runs/50304599037/jobs?per_page=100"),
    ("jobs_census_50255701565.json", f"{API}/actions/runs/50255701565/jobs?per_page=100"),
    # Frontier-lane census (the other dispatch lane) for cross-lane comparison.
    ("runs_frontier_team_census.json",
     f"{API}/actions/workflows/frontier-team.yml/runs?per_page=100"),
    # This resume run's own dispatch record (written before the freeze).
    ("run_50342982623.json", f"{API}/actions/runs/50342982623"),
    ("jobs_50342982623.json", f"{API}/actions/runs/50342982623/jobs?per_page=100"),
]

# Second pass: annotations for the audit job of a sampled failing census run,
# resolved dynamically from the jobs payload captured above (no guessed ids).
ANNOTATION_SOURCES = ["jobs_census_50338982651.json"]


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
    # Re-entrant: keep byte-identical any entry already captured with a
    # non-error status (rate-limited bodies are re-fetched on the next pass).
    prior: dict[str, dict] = {}
    old_manifest = OUT / "MANIFEST.json"
    if old_manifest.exists():
        try:
            for e in json.loads(old_manifest.read_text(encoding="utf-8"))["entries"]:
                prior[e["file"]] = e
        except (OSError, json.JSONDecodeError, KeyError):
            prior = {}

    def reusable(name: str) -> bool:
        e = prior.get(name)
        return bool(e) and (OUT / name).exists() and e["http_status"] in (200, None)

    entries = []
    for name, url in TARGETS:
        if reusable(name):
            e = dict(prior[name])
            e["reused_from_prior_capture"] = True
            entries.append(e)
            continue
        status, body = get(url)
        (OUT / name).write_bytes(body)
        entries.append({
            "file": name,
            "url": url,
            "http_status": status,
            "n_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "token_shaped_matches": len(TOKEN_RE.findall(body.decode("utf-8", "replace"))),
        })

    # Non-REST raw evidence: full ref inventory of origin (audit-branch census).
    if reusable("ls_remote_origin_refs.txt"):
        e = dict(prior["ls_remote_origin_refs.txt"])
        e["reused_from_prior_capture"] = True
        entries.append(e)
    else:
        ls = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO,
                            capture_output=True)
        ls_bytes = ls.stdout
        (OUT / "ls_remote_origin_refs.txt").write_bytes(ls_bytes)
        entries.append({
            "file": "ls_remote_origin_refs.txt",
            "url": "git ls-remote origin",
            "http_status": None,
            "n_bytes": len(ls_bytes),
            "sha256": hashlib.sha256(ls_bytes).hexdigest(),
            "token_shaped_matches": len(
                TOKEN_RE.findall(ls_bytes.decode("utf-8", "replace"))),
            "note": "read-only local git command, no GitHub state written",
        })

    # Second pass: audit-job annotations of a sampled failing census run, with
    # the check-run id read from the already-captured jobs payload.
    for src in ANNOTATION_SOURCES:
        try:
            payload = json.loads((OUT / src).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        audit_id = next((j["id"] for j in payload.get("jobs", [])
                         if j.get("name") == "audit"), None)
        if audit_id is None:
            continue
        name = f"annotations_audit_job_{audit_id}.json"
        if reusable(name):
            e = dict(prior[name])
            e["reused_from_prior_capture"] = True
            entries.append(e)
            continue
        status, body = get(f"{API}/check-runs/{audit_id}/annotations")
        (OUT / name).write_bytes(body)
        entries.append({
            "file": name,
            "url": f"{API}/check-runs/{audit_id}/annotations",
            "http_status": status,
            "n_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "token_shaped_matches": len(
                TOKEN_RE.findall(body.decode("utf-8", "replace"))),
            "note": f"resolved from {src}",
        })

    manifest = {
        "schema": "lex-evaluation-rest-capture/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": "50342982623",
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "auth": "unauthenticated public GET only; no credential read, used or stored",
        "github_state_written": False,
        "disclosure": (
            "run_50342982623* entries are a pre-freeze snapshot of this run's own dispatch "
            "record; its team job was still in progress at capture time, so those two "
            "entries are partial-by-construction and are never used as a completion claim."),
        "entries": entries,
    }
    (OUT / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"n": len(entries),
                      "statuses": {e["file"]: e["http_status"] for e in entries},
                      "token_matches": sum(e["token_shaped_matches"] for e in entries)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
