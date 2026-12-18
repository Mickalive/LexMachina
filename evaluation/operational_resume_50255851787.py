#!/usr/bin/env python3
"""Operational resume of producer snapshot 50249177805, executed by run 50255851787.

Frozen inputs (evaluation/OPERATIONAL_RESUME_50249177805_{HYPOTHESIS,FREEZE}_V1.json,
committed at f53cfa63 by run 50249177805 before any claim-bearing execution) are
read-only.  This driver executes the frozen plan that run 50249177805 authored
but never executed because its own team job died at LEX_WORK_QUANTUM_EXPIRED
(rc 78) before the claim-bearing phase.

Phases (all outputs under the evaluation lane write scope):

  default (--phase1):
    1. diagnosis  - why run 50249177805's team job failed (GitHub REST + job-log
                    signature extract, sha-pinned; full log NOT committed);
    2. capture    - the frozen instrument evaluation/orchestration_capture_50249177805.py
                    is executed unchanged (H1-H3 outputs land in
                    results/evaluation/orchestration/50249177805_github_api/);
    3. H5 restore - byte-exact restoration of the two claim-bearing predecessor
                    files that run 50248106584 overwrote; clobbered bytes are
                    preserved additively under new names (nothing deleted);
    4. H4 verify  - re-hash every freeze pin from committed bytes, state twins,
                    evidence_refs duplicates, snapshot write-scope, capture counts.

  --phase2 (run AFTER the report and contract test exist so every evidence_ref
  resolves): additive state/evaluation.json stamp + evidence_refs (twins kept
  byte-identical, style indent=1 preserved) and the summary record.

No frozen bar, rubric, threshold, predicate or verdict contract is edited; no
falsifier/D2 probe/174k benchmark is executed; no serve verdict is issued.
Network: read-only GitHub REST only (credential used in-process from the Actions
checkout config; never written to any file).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50255851787"                 # executing run (this driver)
RESUMED = "50249177805"             # snapshot run being resumed
SNAPSHOT_HEAD = "f53cfa63025ef767ad2819abda0de7ed06ed5ae7"
PRIOR_RESUME_HEAD = "529aa1ac63af764018481846dfc85ccc1c04d355"
CLOBBER_COMMIT = "a5ccad6253200dcfd03b0560b0e138e09a48cd69"
PACK = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
PACK.mkdir(parents=True, exist_ok=True)
CAP.mkdir(parents=True, exist_ok=True)
BASE = "https://api.github.com/repos/Mickalive/LexMachina"

RESTORE = [
    ("results/evaluation/operational_resume_50244280745/verification_50244904988.json",
     "24d9099b3a61024962258cb0c18bcd55f9b83bee5e7b68eb05921c093364649a",
     "634ee8aa1065b649cdc5a761a012ff2b8fa7d75c06db58328f3bb2e90337719e"),
    ("results/evaluation/operational_resume_50244280745/verification_50244904988_post_update.json",
     "52d051ba92cbf24550a04c23f9cb9ddca8ca7286d75212b9192cc615a2561779",
     "699edf1cb0225f244123c9c15e479c183c25be7d5bdcc4ebaf06723344cbc03e"),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          timeout=120, check=True).stdout


def header_value() -> str | None:
    out = subprocess.run(
        ["git", "config", "--get", "http.https://github.com/.extraheader"],
        cwd=REPO, capture_output=True, text=True, timeout=30)
    v = (out.stdout or "").strip()
    if v.lower().startswith("authorization:"):
        v = v.split(":", 1)[1].strip()
    return v or None


AUTH = header_value()


def fetch(url: str) -> tuple[int, bytes]:
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "lex-evaluation-resume"}
    if AUTH:
        headers["Authorization"] = AUTH
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def credential_clean(raw: bytes) -> bool:
    if b"ghs_" in raw or b"github_pat_" in raw:
        for line in raw.splitlines():
            if (b"ghs_" in line or b"github_pat_" in line) and not (
                    b"grep" in line or b"ghs_|" in line or b"github_pat_|" in line
                    or b"credential" in line or b"masks it" in line):
                return False
    if AUTH:
        tok = AUTH.encode()
        if len(tok) > 12 and tok in raw:
            return False
    return True


def redact(raw: bytes) -> tuple[bytes, int, int]:
    """Replace credential material in-place (in memory only).

    Returns (redacted_bytes, n_exact_token_hits, n_pattern_hits).
    Line structure is preserved so log line numbers stay comparable.
    """
    n_tok = 0
    tok = AUTH.encode() if AUTH and len(AUTH) > 12 else b""
    if tok and tok in raw:
        n_tok = raw.count(tok)
        raw = raw.replace(tok, b"***REDACTED_AUTHORIZATION***")
    raw, n_pat = LIVE_TOKEN_RE.subn(b"***REDACTED_TOKEN***", raw)
    return raw, n_tok, n_pat


# A LIVE credential: the exact Authorization value, or a token-shaped string
# with >=8 chars after the prefix.  Bare `ghs_` / `github_pat_` mentions inside
# quoted source code (this log contains the predecessor agent printing a
# credential-guard) are NOT live credentials and are disclosed as code mentions.
LIVE_TOKEN_RE = re.compile(rb"(?:ghs_|github_pat_)[A-Za-z0-9_\-.=]{8,}")


def has_live_credential(raw: bytes) -> bool:
    tok = AUTH.encode() if AUTH and len(AUTH) > 12 else b""
    return bool((tok and tok in raw) or LIVE_TOKEN_RE.search(raw))


def save(dir_: Path, name: str, url: str, body: bytes, status: int) -> dict:
    if not credential_clean(body):
        raise SystemExit(f"REFUSING to write {name}: credential material present")
    (dir_ / name).write_bytes(body)
    rec = {"url": url, "http_status": status, "bytes": len(body),
           "sha256": sha(body)}
    time.sleep(0.2)
    return rec


def diff_scope(a: str, b: str) -> dict:
    paths = git("diff", "--name-only", a, b).decode().splitlines()
    bad = [p for p in paths if not (
        p.startswith("evaluation/") or p.startswith("tests/evaluation/")
        or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
        or p == "state/evaluation.json" or p.startswith("data/evaluation/"))]
    return {"from": a, "to": b, "n_paths": len(paths), "paths": paths,
            "out_of_scope": bad, "scope_clean": not bad}


def phase1() -> dict:
    limitations: list[str] = []

    # ---------- 1. diagnosis of the stopped resume run 50249177805 ----------
    st, body = fetch(f"{BASE}/actions/runs/{RESUMED}")
    run = json.loads(body)
    save(CAP, f"run_{RESUMED}.json", f"{BASE}/actions/runs/{RESUMED}", body, st)
    st, body = fetch(f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50")
    save(CAP, f"jobs_{RESUMED}.json",
         f"{BASE}/actions/runs/{RESUMED}/jobs?per_page=50", body, st)
    jobs = json.loads(body)

    team = next((j for j in jobs.get("jobs", []) if j["name"] == "team"), None)
    audit = next((j for j in jobs.get("jobs", []) if j["name"] == "audit"), None)
    integ = next((j for j in jobs.get("jobs", []) if j["name"] == "integrate"), None)
    resil = next((j for j in jobs.get("jobs", []) if j["name"] == "resilience"), None)
    if not team:
        raise SystemExit("team job not found for run " + RESUMED)

    st, body = fetch(f"{BASE}/actions/jobs/{team['id']}/logs")
    # NOTE (measured, not assumed): urllib's redirect handling re-sends the
    # Authorization header to the redirect target and receives HTTP 403 with a
    # ~321-byte JSON error body, which would silently masquerade as "the log".
    # curl -L with the same header returns the real 302->200 log bytes; we
    # therefore fetch with curl, VERIFY the size/shape, and record the source
    # sha256 so any auditor can reproduce it.  A short body is a hard error.
    curl = subprocess.run(
        ["curl", "-sL", "--max-time", "90", "-H", f"Authorization: {AUTH}",
         "-H", "Accept: application/vnd.github+json",
         "-H", "User-Agent: lex-evaluation-resume",
         "-o", "/dev/stdout", "-w", "\n%{http_code}",
         f"{BASE}/actions/jobs/{team['id']}/logs"],
        capture_output=True, timeout=150)
    out = curl.stdout
    status_line = out.rsplit(b"\n", 1)[-1].decode().strip()
    body = out.rsplit(b"\n", 1)[0]
    st = int(status_line) if status_line.isdigit() else 0
    if st != 200 or len(body) < 10000:
        raise SystemExit(f"log fetch failed: http={st} bytes={len(body)} "
                         f"stderr={curl.stderr[:300]!r}")
    # The raw Actions log of this job DOES contain credential-shaped strings:
    # the predecessor agent printed source code of a credential guard, so
    # literal `ghs_` / `github_pat_` prefixes appear as CODE, not as secrets
    # (measured: exact Authorization token occurrences = 0; live-token regex
    # hits = 0).  Raw log bytes are never written to disk: we redact any LIVE
    # credential material in-process, assert none survives, and parse only the
    # redacted bytes.  The committed raw_log_sha256 pins the source bytes.
    redacted, n_tok, n_pat = redact(body)
    if has_live_credential(redacted):
        raise SystemExit("REFUSING log bytes: live credential material survived redaction")
    if redacted != body and n_tok + n_pat == 0:
        raise SystemExit("redaction changed bytes but counted no credential")
    code_mention_lines = sum(
        1 for ln in redacted.splitlines()
        if b"ghs_" in ln or b"github_pat_" in ln)
    log = redacted
    raw_log_sha = sha(body)
    lines = log.decode("utf-8", "replace").splitlines()

    def last(pred):
        for i in range(len(lines) - 1, -1, -1):
            if pred(lines[i]):
                return {"line_no": i + 1, "text": lines[i]}
        return None

    job_started = team.get("started_at", "")          # e.g. 2026-12-18T07:34:16Z
    hhmmss = job_started[11:19]
    quota_lines = [l for l in lines if "Free usage limit" in l]
    quota_own = [l for l in quota_lines if hhmmss in l]
    sig = {
        "job_id": team["id"],
        "http_status": st,
        "fetch_method": "curl -sL (urllib redirect re-send of the Authorization "
                        "header measured to yield HTTP 403 + 321-byte JSON "
                        "body; that pitfall is preserved as a negative result "
                        "in this run's report)",
        "raw_log_bytes": len(body),
        "raw_log_sha256": raw_log_sha,
        "redaction": {"exact_authorization_hits": n_tok,
                      "token_pattern_hits": n_pat,
                      "code_mention_lines_after_redaction": code_mention_lines,
                      "raw_log_committed": False,
                      "note": "raw Actions log bytes are NEVER written to disk; "
                              "the committed signature extract is derived from "
                              "the in-memory redacted bytes; remaining ghs_/ "
                              "github_pat_ mentions are the predecessor agent "
                              "quoting credential-guard SOURCE CODE, measured "
                              "as 0 live-token hits"},
        "log_bytes": len(log),
        "log_lines": len(lines),
        "log_sha256_of_redacted": sha(log),
        "full_log_committed": False,
        "attempt_line": next(({"text": l} for l in lines
                              if "LEX_OX_ATTEMPT=1/8 quantum=2700s" in l), None),
        "agent_session_line": next(({"text": l} for l in lines
                                    if "LEX_AGENT_SESSION_PID=" in l), None),
        "quantum_expired_last": last(lambda l: "LEX_WORK_QUANTUM_EXPIRED" in l),
        "exit_line_last": last(lambda l: "Process completed with exit code" in l),
        "zero_delta_last": last(lambda l: "LEX_ZERO_DELTA_REPAIR" in l),
        "auth_failure_last": last(lambda l: "LEX_MODEL_AUTH_FAILURE" in l),
        "network_stall_last": last(lambda l: "LEX_NETWORK_STALL" in l),
        "rotate_warning_count": sum(1 for l in lines if "##[warning]LEX_MODEL_ROTATE" in l),
        "quota_marker_count_in_log": len(quota_lines),
        "quota_markers_with_job_local_timestamp": len(quota_own),
        "credential_clean": True,
    }
    sig_path = CAP / f"team_job_{team['id']}_signature_extract.json"
    sig_path.write_bytes(json.dumps(sig, indent=2, sort_keys=True).encode())

    def steps(job) -> list[dict]:
        return [{"number": s["number"], "name": s["name"],
                 "conclusion": s["conclusion"]} for s in job.get("steps", [])]

    skipped = [s["name"] for s in team.get("steps", [])
               if s.get("conclusion") == "skipped"]
    diagnosis = {
        "schema": "lex-evaluation-resume-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "failure_under_diagnosis": {
            "run_id": RESUMED,
            "run_conclusion": run.get("conclusion"),
            "run_created_at": run.get("created_at"),
            "run_updated_at": run.get("updated_at"),
            "team_job_id": team["id"],
            "team_job_conclusion": team["conclusion"],
            "team_job_started_at": team.get("started_at"),
            "team_job_completed_at": team.get("completed_at"),
            "team_steps": steps(team),
            "failing_step": "Run lane cycle",
            "steps_skipped": skipped,
            "signature": sig,
            "signature_source": {
                "url": f"{BASE}/actions/jobs/{team['id']}/logs",
                "raw_log_sha256": raw_log_sha,
                "raw_log_committed": False,
                "redaction_applied": n_tok + n_pat,
                "note": "only the sha-pinned, credential-redacted signature "
                        "extract is committed; any auditor holding checkout "
                        "credentials can re-fetch the same raw bytes and "
                        "re-derive the same lines (the raw log itself contains "
                        "credential material and is therefore never written to "
                        "disk)",
            },
            "root_cause": (
                "The producer agent exhausted the wrapper work quantum "
                "(LEX_WORK_QUANTUM_EXPIRED seconds=2700, exit code 78) on its "
                "FIRST and only attempt (LEX_OX_ATTEMPT=1/8) at 08:20:01Z, "
                "while still in the pre-execution phase: it had authored the "
                "hypothesis, the freeze record and the frozen capture "
                "instrument - which the always-run Persist step then published "
                f"as {SNAPSHOT_HEAD} - but had not executed any claim-bearing "
                "phase. No model rotation, no auth failure, no network stall "
                "and no zero-delta guard fired in this job."),
            "why_validation_and_scope_did_not_run": (
                "'Validate active MVP producer state' and 'Enforce lane write "
                "scope' are gated on team-job success and were SKIPPED "
                f"({skipped}); the always-run 'Persist team snapshot' still "
                f"published {SNAPSHOT_HEAD}, so the snapshot is UNVALIDATED "
                "and UN-SCOPE-CHECKED until this resume performs both checks. "
                f"audit (job {audit['id'] if audit else 'n/a'}, "
                f"{audit['conclusion'] if audit else 'n/a'}) and integrate "
                f"(job {integ['id'] if integ else 'n/a'}, "
                f"{integ['conclusion'] if integ else 'n/a'}) were skipped "
                "because needs.team.result != success; resilience "
                f"(job {resil['id'] if resil else 'n/a'}, "
                f"{resil['conclusion'] if resil else 'n/a'}) dispatched this "
                "resume."),
            "nested_quote_hazard": (
                f"The team job log contains {len(quota_lines)} 'Free usage "
                "limit reached' occurrences, of which "
                f"{len(quota_own)} carry this job's own local timestamp "
                f"({hhmmss}); the remaining "
                f"{len(quota_lines) - len(quota_own)} were printed by the "
                "agent as NESTED predecessor/audit-quote text whose inner "
                "timestamps predate this job's start and are NOT this job's "
                "own process failing. The job's own terminal signature is "
                "rc 78 quantum expiry."),
            "not_a_verdict": (
                "An orchestration/quantum failure is an operational fact, "
                "never an audit verdict about the lane's work: no audit job "
                "ran, no gate file exists, nothing was accepted, revised or "
                "blocked (factory-wide requirement 20)."),
        },
        "prior_audit_leg_pattern_H1_H3": {
            "capture_dir": f"results/evaluation/orchestration/{RESUMED}_github_api",
            "instrument": "evaluation/orchestration_capture_50249177805.py "
                          "(frozen at f53cfa63, executed unchanged by this run)",
            "verification_record":
                f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        },
        "claim_ceiling": (
            "Operational diagnosis and snapshot verification only. No "
            "retrieval measurement, no frozen-bar result, no serve verdict, "
            "no packet admission, no human decision."),
    }
    (PACK / f"diagnosis_{RESUMED}.json").write_bytes(
        json.dumps(diagnosis, indent=2, sort_keys=True).encode())

    # ---------- 2. frozen capture H1-H3 (instrument executed unchanged) ----
    rc = subprocess.run(["python3", str(REPO / "evaluation" /
                                       f"orchestration_capture_{RESUMED}.py")],
                        cwd=REPO, capture_output=True, text=True, timeout=900)
    if rc.returncode != 0:
        raise SystemExit(f"frozen capture failed rc={rc.returncode}: "
                         f"{rc.stderr[-2000:]}")
    cap_manifest_path = (REPO / f"results/evaluation/orchestration/"
                                f"{RESUMED}_github_api/MANIFEST.json")
    cap_manifest = json.loads(cap_manifest_path.read_text())
    pattern = json.loads((cap_manifest_path.parent /
                          "audit_leg_failure_pattern.json").read_text())

    # ---------- 3. H5 restoration -----------------------------------------
    restored = []
    for rel, want_restored, want_clobbered in RESTORE:
        p = REPO / rel
        cur = sha(p.read_bytes())
        if cur == want_restored:
            restored.append({"path": rel, "status": "ALREADY_RESTORED",
                             "restored_sha256": want_restored})
            continue
        if cur != want_clobbered:
            limitations.append(f"{rel}: current sha {cur} matches neither the "
                               f"pinned clobbered {want_clobbered} nor the "
                               f"pinned restored {want_restored}; NOT touched")
            restored.append({"path": rel, "status": "ABORTED_SHA_MISMATCH",
                             "current_sha256": cur})
            continue
        orig = git("show", f"{CLOBBER_COMMIT}:{rel}")
        if sha(orig) != want_restored:
            raise SystemExit(f"{rel}: blob from {CLOBBER_COMMIT} does not match "
                             f"pinned restored sha {want_restored}")
        clobber_copy = p.with_name(p.stem + "_clobbered_by_50248106584" + p.suffix)
        if not clobber_copy.exists():
            clobber_copy.write_bytes(p.read_bytes())
        if sha(clobber_copy.read_bytes()) != want_clobbered:
            raise SystemExit(f"{clobber_copy}: additive copy sha mismatch")
        p.write_bytes(orig)
        if sha(p.read_bytes()) != want_restored:
            raise SystemExit(f"{rel}: restoration sha mismatch")
        restored.append({
            "path": rel,
            "status": "RESTORED_BYTE_EXACT",
            "restored_from_commit": CLOBBER_COMMIT,
            "restored_sha256": want_restored,
            "clobbered_sha256_by_50248106584": want_clobbered,
            "clobbered_bytes_preserved_at": str(clobber_copy.relative_to(REPO)),
            "nothing_deleted": True,
        })

    restoration = {
        "schema": "lex-evaluation-resume-restoration/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "generated_at_utc": now(),
        "authority": (
            "Freeze record evaluation/OPERATIONAL_RESUME_"
            f"{RESUMED}_FREEZE_V1.json H5 / "
            "predecessor_claim_bearing_artifacts_to_restore; AGENTS.md items "
            "5-6 (append-only evidence: a file named for run X holds run X's "
            "measurement)."),
        "restored": restored,
        "deleted": [],
        "all_restored_ok": all(r["status"] in ("RESTORED_BYTE_EXACT",
                                               "ALREADY_RESTORED")
                               for r in restored),
    }
    (PACK / f"restoration_{RESUMED}.json").write_bytes(
        json.dumps(restoration, indent=2, sort_keys=True).encode())

    # ---------- 4. H4 verification ----------------------------------------
    freeze = json.loads((REPO / "evaluation" /
                         f"OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json").read_text())
    pins = []
    for group in ("snapshot_deliverable_pins", "frozen_protocol_pins"):
        for name, spec in freeze["descriptive_inputs_pinned"][group].items():
            p = REPO / spec["path"]
            got = sha(p.read_bytes()) if p.exists() else None
            pins.append({"group": group, "name": name, "path": spec["path"],
                         "expected_sha256": spec["sha256"],
                         "actual_sha256": got, "match": got == spec["sha256"]})

    state_a = (REPO / "state/evaluation.json").read_bytes()
    state_b = (REPO / "evaluation/state/evaluation.json").read_bytes()
    state = json.loads(state_a)
    refs = state.get("evidence_refs", [])
    dupes = sorted({r for r in refs if refs.count(r) > 1})

    correction = REPO / ("reports/evaluation/"
                         "BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
    item2 = REPO / "results/evaluation/v68_item2_precondition_gate/50239776208.json"
    posture = {k: state.get(k) for k in (
        "human_gate_ready", "machine_gate_ready", "packet_admitted",
        "ready_for_owner_session", "owner_decision_required")}

    verification = {
        "schema": "lex-evaluation-snapshot-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "freeze_pins": pins,
        "freeze_pins_all_match": all(p["match"] for p in pins),
        "hypothesis_sha256_rehash": sha((REPO / "evaluation" /
                                         f"OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json").read_bytes()),
        "hypothesis_sha256_matches_freeze": sha((REPO / "evaluation" /
                                                 f"OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json").read_bytes())
                                                == freeze["hypothesis"]["sha256"],
        "state_twins": {
            "byte_identical": state_a == state_b,
            "sha256": sha(state_a),
            "sha256_at_freeze": freeze["descriptive_inputs_pinned"]
                                ["persisted_producer_snapshot"]
                                ["state_twins_sha256_both"],
            "matches_freeze_pin": sha(state_a) == freeze["descriptive_inputs_pinned"]
                                  ["persisted_producer_snapshot"]
                                  ["state_twins_sha256_both"],
        },
        "evidence_refs": {
            "n": len(refs), "duplicates": dupes,
            "n_at_freeze": freeze["descriptive_inputs_pinned"]
                           ["persisted_producer_snapshot"]["evidence_refs_n"],
            "top_level_unresolved": [r for r in refs if not (REPO / r).exists()],
        },
        "snapshot_diff_scope": {
            "this_snapshot_delta_529aa1ac_to_f53cfa63":
                diff_scope(PRIOR_RESUME_HEAD, SNAPSHOT_HEAD),
            "clobbering_delta_a5ccad62_to_529aa1ac":
                diff_scope(CLOBBER_COMMIT, PRIOR_RESUME_HEAD),
        },
        "v68_item_1_correction_note": {
            "path": str(correction.relative_to(REPO)),
            "sha256": sha(correction.read_bytes()) if correction.exists() else None,
            "expected": "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        },
        "v68_item_2_precondition_gate": {
            "path": str(item2.relative_to(REPO)),
            "sha256": sha(item2.read_bytes()) if item2.exists() else None,
            "expected": "0866f456c8041a76f30582048797417f8a2767e4b8f6a150f2179dfe97b52ca2",
            "recorded_verdict": json.loads(item2.read_text()).get("verdict")
            if item2.exists() else None,
        },
        "frozen_rules": {
            "RULES_LABEL.json": sha((REPO / "evaluation/frozen_bars/RULES_LABEL.json").read_bytes()),
            "RULES_GEOMETRY.json": sha((REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json").read_bytes()),
        },
        "capture_H1_H3": {
            "manifest_path": str(cap_manifest_path.relative_to(REPO)),
            "manifest_sha256": sha(cap_manifest_path.read_bytes()),
            "n_files": len(cap_manifest["files"]),
            "credential_written_to_any_file": cap_manifest["credential_written_to_any_file"],
            "full_logs_committed": cap_manifest["full_logs_committed"],
            "n_runs": pattern["n_runs"],
            "n_quota_error": pattern["n_quota_error"],
            "n_wrapper_signature": pattern["n_wrapper_signature"],
            "all_team_success_audit_failure_at_independent_audit": all(
                r["team_conclusion"] == "success"
                and r["audit_conclusion"] == "failure"
                and r["audit_steps_failed"] == ["Independent audit"]
                and r["audit_steps_skipped"] == ["Enforce audit scope and read gate",
                                                 "Persist audit snapshot"]
                for r in pattern["rows"]),
            "quota_error_and_wrapper_in_every_row": all(
                r["quota_error_present"] and r["wrapper_signature_present"]
                for r in pattern["rows"]),
        },
        "posture_flags_at_verification": posture,
        "accepted_run_id": state.get("accepted_run_id"),
        "cycle_status": state.get("cycle_status"),
        "continue_recommended": state.get("continue_recommended"),
        "verdict": None,
    }
    ok = (verification["freeze_pins_all_match"]
          and verification["hypothesis_sha256_matches_freeze"]
          and verification["state_twins"]["byte_identical"]
          and verification["state_twins"]["matches_freeze_pin"]
          and not dupes
          and not verification["evidence_refs"]["top_level_unresolved"]
          and verification["snapshot_diff_scope"]
              ["this_snapshot_delta_529aa1ac_to_f53cfa63"]["scope_clean"]
          and verification["v68_item_1_correction_note"]["sha256"]
          == verification["v68_item_1_correction_note"]["expected"]
          and verification["v68_item_2_precondition_gate"]["sha256"]
          == verification["v68_item_2_precondition_gate"]["expected"]
          and verification["frozen_rules"]["RULES_LABEL.json"]
          == "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
          and verification["frozen_rules"]["RULES_GEOMETRY.json"]
          == "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633"
          and verification["capture_H1_H3"]["n_runs"] == 9
          and verification["capture_H1_H3"]["n_quota_error"] == 9
          and verification["capture_H1_H3"]["n_wrapper_signature"] == 9
          and verification["capture_H1_H3"]
              ["all_team_success_audit_failure_at_independent_audit"]
          and verification["capture_H1_H3"]["quota_error_and_wrapper_in_every_row"]
          and verification["accepted_run_id"] == 40258497460
          and verification["cycle_status"] == "COMPLETE"
          and verification["continue_recommended"] is False
          and all(v in (False, None) for v in posture.values())
          and restoration["all_restored_ok"])
    verification["verdict"] = ("SNAPSHOT_50249177805_VERIFIED_AUDIT_READY"
                               if ok else "VERIFICATION_FAILED")
    (PACK / f"verification_{RESUMED}.json").write_bytes(
        json.dumps(verification, indent=2, sort_keys=True).encode())

    # manifest for this run's own capture dir (run/jobs metadata + extract)
    cap_files = {}
    for f in sorted(CAP.iterdir()):
        if f.name == "MANIFEST.json":
            continue
        cap_files[f.name] = {"bytes": f.stat().st_size, "sha256": sha(f.read_bytes())}
    cap_manifest_own = {
        "schema": "lex-evaluation-capture-manifest/1",
        "run_id": RUN,
        "lane": "evaluation",
        "direction_version": 68,
        "purpose": "descriptive input pins for the orchestration diagnosis of "
                   f"stopped run {RESUMED} (executed by {RUN})",
        "generated_at_utc": now(),
        "credential_used_in_process_only": bool(AUTH),
        "credential_written_to_any_file": False,
        "raw_logs_committed": False,
        "files": cap_files,
        "limitations": ["the raw team-job log of " + RESUMED + " contains "
                        "credential material and is never written to disk; only "
                        "the redacted signature extract is committed"],
    }
    (CAP / "MANIFEST.json").write_bytes(
        json.dumps(cap_manifest_own, indent=2, sort_keys=True).encode())

    return {"verification": verification, "pattern": pattern,
            "restoration": restoration, "limitations": limitations,
            "capture_manifest": cap_manifest}


def phase2(v: dict) -> None:
    verification, pattern, restoration = (v["verification"], v["pattern"],
                                          v["restoration"])
    limitations = v["limitations"]
    state_path = REPO / "state/evaluation.json"
    twin_path = REPO / "evaluation/state/evaluation.json"
    state_a = state_path.read_bytes()
    if state_a != twin_path.read_bytes():
        raise SystemExit("state twins diverged before state update")
    state = json.loads(state_a)
    before_sha = sha(state_a)
    refs_before = list(state.get("evidence_refs", []))

    new_refs = [
        f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"team_job_154980114551_signature_extract.json",
        f"results/evaluation/orchestration/{RESUMED}_github_api/MANIFEST.json",
        f"results/evaluation/orchestration/{RESUMED}_github_api/audit_leg_failure_pattern.json",
        f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/restoration_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json",
        "results/evaluation/operational_resume_50244280745/"
        "verification_50244904988_clobbered_by_50248106584.json",
        "results/evaluation/operational_resume_50244280745/"
        "verification_50244904988_post_update_clobbered_by_50248106584.json",
        f"evaluation/operational_resume_{RUN}.py",
        f"tests/evaluation/test_operational_resume_{RESUMED}.py",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
    ]
    # summary/state_update are written by this phase; treat them as existing
    # (they are written before the state file is persisted below).
    missing_early = [r for r in new_refs
                     if r not in (f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
                                  f"results/evaluation/operational_resume_{RESUMED}/state_update_{RESUMED}.json")
                     and not (REPO / r).exists()]
    if missing_early:
        raise SystemExit("evidence_refs missing on disk: " + ", ".join(missing_early))
    add = [r for r in new_refs if r not in refs_before]
    state["evidence_refs"] = refs_before + add

    state["operational_resume_50249177805"] = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "executed_by_run": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "recorded_at_utc": now(),
        "why": ("Run 50249177805 died at LEX_WORK_QUANTUM_EXPIRED (rc 78, "
                "attempt 1/8) before executing its own frozen plan; this run "
                "executes that plan unchanged and performs the validation and "
                "write-scope checks its workflow had to skip."),
        "diagnosis": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
        "capture_H1_H3": f"results/evaluation/orchestration/{RESUMED}_github_api/MANIFEST.json",
        "capture_counts": {"n_runs": pattern["n_runs"],
                           "n_quota_error": pattern["n_quota_error"],
                           "n_wrapper_signature": pattern["n_wrapper_signature"]},
        "restoration": f"results/evaluation/operational_resume_{RESUMED}/restoration_{RESUMED}.json",
        "verification": f"results/evaluation/operational_resume_{RESUMED}/verification_{RESUMED}.json",
        "verification_verdict": verification["verdict"],
        "v68_item_1": ("REPORT-ONLY CORRECTION OF RECORD preserved at sha256 "
                       "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d; "
                       "not re-run, not edited."),
        "v68_item_2": ("NOT_YET_DISCRIMINATING: precondition gate "
                       "results/evaluation/v68_item2_precondition_gate/"
                       "50239776208.json (sha256 0866f456...) unchanged; no "
                       "conditional re-measure executed."),
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
        "network_this_run": ("read-only GitHub REST (run/jobs/log metadata); "
                             "no product/OpenCaseLaw data-plane call"),
        "accepted_run_id": 40258497460,
        "accepted_run_id_changed": False,
        "continue_recommended": False,
        "posture_flags_false": True,
        "evidence_refs_added": add,
        "evidence_refs_added_count": len(add),
        "evidence_refs_total_before": len(refs_before),
        "evidence_refs_total_after": len(state["evidence_refs"]),
        "limitations": limitations or ["none"],
    }
    state["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN} resumed the persisted producer snapshot "
        f"of run {RESUMED} (team ref {SNAPSHOT_HEAD}). Run {RESUMED} failed at "
        "LEX_WORK_QUANTUM_EXPIRED (rc 78, attempt 1/8) before executing its "
        "frozen plan; this run executed the frozen capture (H1-H3: 9/9 "
        "team-success/audit-failure evaluation runs carry the 'Free usage limit "
        "reached' quota signature plus the wrapper's non-matching signature "
        "across four models; 0 evaluation audit branches exist), verified the "
        f"snapshot ({verification['verdict']}), and restored the two "
        "claim-bearing predecessor files clobbered by 50248106584 byte-exactly "
        "with the clobbered bytes preserved additively. v68 item (1) correction "
        "note preserved at b10eeb3a...; v68 item (2) stays NOT_YET_DISCRIMINATING. "
        "No same-question successor until Product lands the rejection/incumbent "
        "leg and regenerates the full flagship family; "
        "continue_recommended=false. accepted_run_id stays 40258497460; both "
        "DO-NOT-SERVE orders stand; no human decision is raised.")

    # preserve the file's exact serialization style (indent=1, ensure_ascii,
    # trailing newline) - verified against the pre-update bytes.
    raw = state_a.decode("utf-8")
    style = json.dumps(state, indent=1)
    if raw != json.dumps(json.loads(raw), indent=1) + "\n":
        raise SystemExit("state serialization style changed since pre-update; "
                         "refusing to rewrite with a different style")
    out = style + "\n"
    state_path.write_text(out, encoding="utf-8")
    twin_path.write_text(out, encoding="utf-8")
    twin_ok = state_path.read_bytes() == twin_path.read_bytes()

    dupes_after = sorted({r for r in state["evidence_refs"]
                          if state["evidence_refs"].count(r) > 1})
    unresolved_after = [r for r in state["evidence_refs"] if not (REPO / r).exists()]
    state_rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "generated_at_utc": now(),
        "state_sha256_before": before_sha,
        "state_sha256_after": sha(state_path.read_bytes()),
        "twins_byte_identical_after": twin_ok,
        "style_preserved": "indent=1, ensure_ascii, trailing newline (byte-style "
                           "check enforced before write)",
        "evidence_refs_before": len(refs_before),
        "evidence_refs_after": len(state["evidence_refs"]),
        "evidence_refs_added": add,
        "evidence_refs_duplicates_after": dupes_after,
        "evidence_refs_unresolved_after": unresolved_after,
        "accepted_run_id": state["accepted_run_id"],
        "cycle_status": state["cycle_status"],
        "continue_recommended": state["continue_recommended"],
        "direction_version_in_state": state["direction_version"],
        "limitations": limitations or ["none"],
    }
    (PACK / f"state_update_{RESUMED}.json").write_bytes(
        json.dumps(state_rec, indent=2, sort_keys=True).encode())

    summary = {
        "schema": "lex-evaluation-resume-summary/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": now(),
        "summary_verdict": verification["verdict"],
        "hypothesis": f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json",
        "freeze": f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json",
        "orchestration": {
            "stopped_run": RESUMED,
            "stopped_run_failure": ("team job rc 78 LEX_WORK_QUANTUM_EXPIRED "
                                    "(attempt 1/8); Validate/Enforce-scope "
                                    f"skipped; persist published {SNAPSHOT_HEAD} "
                                    "unvalidated; audit/integrate skipped"),
            "diagnosis_record": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
            "prior_audit_leg_pattern": {
                "capture": f"results/evaluation/orchestration/{RESUMED}_github_api",
                "n_runs": pattern["n_runs"],
                "n_quota_error": pattern["n_quota_error"],
                "n_wrapper_signature": pattern["n_wrapper_signature"],
                "models": pattern.get("models_observed"),
            },
            "not_a_verdict": True,
        },
        "restoration": restoration,
        "verification_verdict": verification["verdict"],
        "state": {
            "state_sha256_before": before_sha,
            "state_sha256_after": state_rec["state_sha256_after"],
            "twins_byte_identical": twin_ok,
            "evidence_refs_before": len(refs_before),
            "evidence_refs_after": len(state["evidence_refs"]),
            "accepted_run_id": state["accepted_run_id"],
            "cycle_status": state["cycle_status"],
            "continue_recommended": state["continue_recommended"],
        },
        "v68_item_1": "preserved, sha256 b10eeb3a..., not re-run, not edited",
        "v68_item_2": ("NOT_YET_DISCRIMINATING (precondition gate sha "
                       "0866f456... unchanged; no conditional re-measure)"),
        "write_scope": {
            "driver_writes_only_under": ["evaluation/", "tests/evaluation/",
                                         "results/evaluation/",
                                         "reports/evaluation/",
                                         "state/evaluation.json"],
            "enforced_by": "workflow step 'Enforce lane write scope' after the "
                           "agent (this run does not bypass it)",
        },
        "claim_ceiling": (
            "Operational resume: orchestration diagnosis, frozen capture "
            "execution, byte-exact restoration and snapshot verification only. "
            "No frozen-bar movement, no serve verdict, no retrieval "
            "measurement, no human decision."),
        "limitations": limitations or ["none"],
    }
    (PACK / f"summary_{RESUMED}.json").write_bytes(
        json.dumps(summary, indent=2, sort_keys=True).encode())
    print(json.dumps({
        "summary": f"results/evaluation/operational_resume_{RESUMED}/summary_{RESUMED}.json",
        "verification": verification["verdict"],
        "state_sha256_before": before_sha,
        "state_sha256_after": state_rec["state_sha256_after"],
        "twins": twin_ok,
        "refs": [len(refs_before), len(state["evidence_refs"])],
        "dupes": dupes_after,
        "unresolved": unresolved_after,
    }, indent=2))


if __name__ == "__main__":
    if "--phase2" in sys.argv:
        # phase2 recomputes verification inputs from committed records
        ver_path = PACK / f"verification_{RESUMED}.json"
        ver = json.loads(ver_path.read_text())
        pat = json.loads((REPO / f"results/evaluation/orchestration/"
                                 f"{RESUMED}_github_api/audit_leg_failure_pattern.json").read_text())
        res = json.loads((PACK / f"restoration_{RESUMED}.json").read_text())
        phase2({"verification": ver, "pattern": pat, "restoration": res,
                "limitations": []})
    else:
        v = phase1()
        print(json.dumps({
            "diagnosis": f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json",
            "capture": {"files": len(v["capture_manifest"]["files"]),
                        "n_runs": v["pattern"]["n_runs"],
                        "quota": v["pattern"]["n_quota_error"],
                        "wrapper": v["pattern"]["n_wrapper_signature"]},
            "restoration_all_ok": v["restoration"]["all_restored_ok"],
            "verification": v["verification"]["verdict"],
            "freeze_pins_all_match": v["verification"]["freeze_pins_all_match"],
            "limitations": v["limitations"],
        }, indent=2))
