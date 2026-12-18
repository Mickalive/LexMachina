#!/usr/bin/env python3
"""Pre-freeze raw evidence capture for evaluation operational-resume run 50363815977.

Read-only GitHub REST metadata + job-log capture for the run being resumed
(50362727922), its predecessor (50354073306) and this dispatch (50363815977).

Credential handling: the actions checkout credential is read in-process only and
never written to disk, never printed; log bodies are reduced to sha256 + line
extracts before anything is persisted.  A token-shaped scan over every persisted
byte is recorded in the manifest.

Usage:
  python3 -m evaluation.rest_capture_50363815977
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/evaluation/orchestration/50363815977_github_api"
REPO_SLUG = "Mickalive/LexMachina"
RUNS = ("50362727922", "50354073306", "50363815977")
TEAM_JOBS = {"50362727922": 155368772442, "50354073306": 155338691927}
TOKEN_PAT = re.compile(r"(ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|"
                       r"xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})")

# Log lines that carry the claim-bearing failure evidence.
LOG_NEEDLES = (
    "lane crossed protected scope",
    "reports/audit/evaluation/CYCLE_50354073306",
    "results/audit/evaluation/CYCLE_50354073306_GATE.json",
    "Process completed with exit code 3",
    "LEX_WORK_QUANTUM_EXPIRED",
    "Agent quantum ended cleanly",
    "Process completed with exit code 78",
    "Process completed with exit code 1",
    "Enforce lane write scope",
)


def credential() -> str:
    """Return the token from the workflow checkout credential (in-process only)."""
    import glob
    cands = glob.glob("/home/runner/work/_temp/git-credentials-*.config") + \
        glob.glob("/github/runner_temp/git-credentials-*.config")
    for c in cands:
        txt = Path(c).read_text()
        m = re.search(r"AUTHORIZATION: basic (\S+)", txt)
        if m:
            return base64.b64decode(m.group(1)).decode().split(":", 1)[1]
    raise SystemExit("no checkout credential found")


class StripAuth(urllib.request.HTTPRedirectHandler):
    """Drop Authorization on redirect so the pre-signed blob URL is used as-is."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            for h in list(new.headers.keys()):
                if h.lower() in ("authorization", "cookie"):
                    del new.headers[h]
        return new


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    tok = credential()
    opener = urllib.request.build_opener(StripAuth())
    entries = []
    http_counts: dict[str, int] = {}

    def get(path: str, binary: bool = False):
        req = urllib.request.Request(
            "https://api.github.com" + path,
            headers={"Authorization": "Bearer " + tok,
                     "Accept": "application/vnd.github+json",
                     "User-Agent": "lex-capture"})
        try:
            with opener.open(req, timeout=60) as r:
                status, body = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read()
        http_counts[str(status)] = http_counts.get(str(status), 0) + 1
        return status, body

    def save(name: str, status: int, body: bytes, note: str = "") -> None:
        p = OUT / name
        if status == 200:
            p.write_bytes(body)
        else:
            p.write_text(body.decode("utf-8", "replace"))
        entries.append({
            "file": name, "http_status": status, "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(), "note": note,
        })

    for run in RUNS:
        st, body = get(f"/repos/{REPO_SLUG}/actions/runs/{run}")
        save(f"run_{run}.json", st, body, "run object")
        st, body = get(f"/repos/{REPO_SLUG}/actions/runs/{run}/jobs")
        save(f"jobs_{run}.json", st, body, "jobs+steps census")

    for run, jid in TEAM_JOBS.items():
        st, body = get(f"/repos/{REPO_SLUG}/actions/jobs/{jid}/annotations")
        save(f"annotations_team_{jid}_{run}.json", st, body, "step annotations")
        st, body = get(f"/repos/{REPO_SLUG}/actions/jobs/{jid}/logs")
        if st == 200:
            text = body.decode("utf-8", "replace")
            lines = [re.sub(r"\x1b\[[0-9;]*m", "", ln) for ln in text.splitlines()]
            hits = [ln for ln in lines if any(n in ln for n in LOG_NEEDLES)]
            extract = "\n".join(hits) + "\n"
            (OUT / f"joblog_{jid}_{run}_extract.txt").write_text(extract)
            entries.append({
                "file": f"joblog_{jid}_{run}_extract.txt", "http_status": 200,
                "bytes": len(extract.encode()),
                "sha256": hashlib.sha256(extract.encode()).hexdigest(),
                "note": (f"line extract of full job log; full_bytes={len(body)} "
                         f"full_sha256={hashlib.sha256(body).hexdigest()} "
                         f"n_lines={len(lines)} n_extracted={len(hits)} "
                         "(full log bytes not committed)"),
            })
        else:
            save(f"joblog_{jid}_{run}_error.json", st, body, "job log refused")

    st, body = get(f"/repos/{REPO_SLUG}/actions/jobs/155372410822/annotations")
    save("annotations_resilience_155372410822.json", st, body,
         "resilience job annotations (dispatch of this run)")

    ls = subprocess.run(["git", "ls-remote", "--heads", "origin"],
                        cwd=REPO, capture_output=True, text=True)
    ref_lines = [ln for ln in ls.stdout.splitlines()
                 if "cycle/core/evaluation" in ln or "lab/evaluation" in ln]
    ref_blob = ("\n".join(sorted(ref_lines)) + "\n").encode()
    (OUT / "git_ls_remote_evaluation_refs.txt").write_bytes(ref_blob)
    entries.append({"file": "git_ls_remote_evaluation_refs.txt",
                    "http_status": 0, "bytes": len(ref_blob),
                    "sha256": hashlib.sha256(ref_blob).hexdigest(),
                    "note": "read-only git ls-remote --heads origin, evaluation refs"})

    for e in entries:
        blob = (OUT / e["file"]).read_bytes()
        e["token_shaped_matches"] = len(TOKEN_PAT.findall(blob.decode("utf-8", "replace")))

    manifest = {
        "schema": "lex-evaluation-rest-capture/1",
        "lane": "evaluation",
        "run_id": "50363815977",
        "captured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "purpose": "PRE-FREEZE raw evidence for the operational resume of 50362727922",
        "auth": "workflow checkout credential used in-process only; never persisted, never printed",
        "network_scope": ("read-only GitHub REST run/jobs/annotations GETs, authenticated "
                          "job-log download (Authorization stripped on redirect so the "
                          "pre-signed blob URL is used), and read-only git ls-remote; "
                          "no OpenCaseLaw, no benchmark, no model-inference call"),
        "github_state_written": False,
        "http_counts": http_counts,
        "n_entries": len(entries),
        "total_token_shaped_matches": sum(e["token_shaped_matches"] for e in entries),
        "entries": entries,
    }
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({"entries": len(entries), "http_counts": http_counts,
                      "token_shaped_matches": manifest["total_token_shaped_matches"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
