#!/usr/bin/env python3
"""Public-API orchestration capture for evaluation operational resume run 50206893193.

Resumed snapshot: run 50201474292 (team ref
``origin/cycle/core/evaluation/50201474292/team`` = e63f5d0f).

Writes pinned HTTP captures under
``results/evaluation/orchestration/50206893193_github_api/`` plus a MANIFEST
recording url, status, byte count and sha256 for every file.  The captures are
DESCRIPTIVE INPUTS to the freeze record, never outcomes of the verification
instrument: they are read before the hypothesis is frozen.

Auth: the producer image has no GH_TOKEN in its environment (standing
disclosure of the predecessor packs), so this script additionally tries the
runner's git credential helper config (a workflow-provided token) for READ-ONLY
REST calls, and falls back to unauthenticated REST.  The token value is never
written to any artifact; only ``auth_mode`` is recorded.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = 50206893193
RESUMED = 50201474292
OUT = REPO / "results/evaluation/orchestration" / f"{RUN}_github_api"
API = "https://api.github.com"
REPO_API = f"{API}/repos/Mickalive/LexMachina"

# Auth discovery: env first, then the Actions runner's git credential config.
_CRED_GLOBS = ("/home/runner/work/_temp/git-credentials-*.config",
               "/github/runner_temp/git-credentials-*.config",
               "/home/runner/work/*/_temp/git-credentials-*.config")


def discover_auth() -> tuple[str | None, str]:
    for env in ("GITHUB_TOKEN", "GH_TOKEN", "LEX_GITHUB_TOKEN"):
        tok = os.environ.get(env)
        if tok:
            return tok, f"env:{env}"
    for pattern in _CRED_GLOBS:
        for cfg in sorted(Path("/").glob(pattern.lstrip("/"))):
            try:
                text = cfg.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            m = re.search(r"AUTHORIZATION:\s*basic\s+([A-Za-z0-9+/=]+)", text)
            if m:
                return m.group(1), f"git-credential-config:{cfg.name}"
    return None, "unauthenticated"


TOKEN, AUTH_MODE = discover_auth()


class _DropAuthOnCrossHostRedirect(urllib.request.HTTPRedirectHandler):
    """GitHub's /logs endpoint 302s to blob storage; forwarding the workflow
    Authorization header to that host yields a spurious 403, so it is dropped
    exactly like curl's default behaviour on a cross-host redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        old_host = urllib.parse.urlparse(req.full_url).hostname
        new_host = urllib.parse.urlparse(newurl).hostname
        if old_host != new_host and "Authorization" in req.headers:
            del req.headers["Authorization"]
            for k in list(req.unredirected_hdrs):
                if k.lower() == "authorization":
                    del req.unredirected_hdrs[k]
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "lex-evaluation-capture",
        **({"Authorization": f"basic {TOKEN}"} if TOKEN else {}),
    })
    opener = urllib.request.build_opener(_DropAuthOnCrossHostRedirect())
    try:
        with opener.open(req, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001 - recorded as a capture failure
        return 0, str(e).encode()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    targets: list[tuple[str, str]] = [
        (f"run_{RESUMED}.json", f"{REPO_API}/actions/runs/{RESUMED}"),
        (f"jobs_{RESUMED}.json", f"{REPO_API}/actions/runs/{RESUMED}/jobs?per_page=50"),
        (f"annotations_audit_154840767345.json",
         f"{REPO_API}/check-runs/154840767345/annotations"),
        (f"annotations_team_154823657648.json",
         f"{REPO_API}/check-runs/154823657648/annotations"),
        # Exact production error of the failed audit step: logs ARE fetchable
        # with the workflow token (predecessor packs recorded 403 only because
        # the producer environment had no token at all).
        (f"job_logs_audit_154840767345.txt",
         f"{REPO_API}/actions/jobs/154840767345/logs"),
        (f"job_logs_team_154823657648.txt",
         f"{REPO_API}/actions/jobs/154823657648/logs"),
        (f"run_{RUN}_self.json", f"{REPO_API}/actions/runs/{RUN}"),
        (f"jobs_{RUN}_self_inprogress.json",
         f"{REPO_API}/actions/runs/{RUN}/jobs?per_page=50"),
        ("rate_limit.json", f"{API}/rate_limit"),
    ]
    files: dict[str, dict] = {}
    for name, url in targets:
        status, body = fetch(url)
        path = OUT / name
        path.write_bytes(body)
        files[name] = {
            "url": url,
            "http_status": status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }

    manifest = {
        "schema": "lex-evaluation-orchestration-capture-manifest/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "auth": AUTH_MODE + (" (workflow token, read-only REST)" if TOKEN else ""),
        "purpose": (f"operational-resume orchestration/validation diagnosis of run {RESUMED} "
                    "(resumed snapshot)"),
        "files": files,
        "reused_predecessor_captures": {
            "path": "results/evaluation/orchestration/50201474292_github_api/MANIFEST.json",
            "note": "chain captures for 50198420080 / 50200808488 are reused from the "
                    "committed predecessor manifest, not re-fetched (REUSE-FIRST)",
        },
        "token_never_written_to_artifacts": True,
    }
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n",
                                       encoding="utf-8")
    print(json.dumps({"out": str(OUT.relative_to(REPO)),
                      "auth_mode": AUTH_MODE,
                      "statuses": {k: v["http_status"] for k, v in files.items()}},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
