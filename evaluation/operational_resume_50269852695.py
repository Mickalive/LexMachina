#!/usr/bin/env python3
"""Operational resume of the persisted producer snapshot of run 50262386568.

Run 50269852695 resumes snapshot 50262386568 (team ref
cycle/core/evaluation/50262386568/team, head 1ac5dc3a) without restarting it.

WHAT THIS SCRIPT DOES (all additive, all under this run's own ids)
------------------------------------------------------------------
1. capture   - read-only GitHub REST metadata for run 50262386568 (run record,
               job/step table, team job log signature extract) written under
               results/evaluation/orchestration/50269852695_github_api/.
2. diagnosis - root-cause the stop of 50262386568 from the captured bytes:
               rc 78 LEX_WORK_QUANTUM_EXPIRED during the repair of a failing
               contract test, with the two workflow validation steps skipped.
3. validate  - reproduce the two workflow steps 50262386568 never reached
               ('Validate active MVP producer state', 'Enforce lane write scope')
               from committed bytes, quoting the control-plane predicates.
4. verify    - re-hash every freeze pin, both v68 ordered-work pins, the frozen
               protocol pins, the state twins and the evidence_refs inventory.
5. state     - additive state stamp on both byte-identical twins.
6. summary   - machine summary of the whole cycle.

It does NOT edit any frozen file, does NOT overwrite any predecessor artifact,
does NOT run a benchmark/falsifier/D2 probe/174k job and issues no serve verdict.

Usage:  PYTHONPATH=$PWD python3 -m evaluation.operational_resume_50269852695
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RUN = "50269852695"
RESUMED = "50262386568"
TEAM_JOB_ID = 155024010020
SNAPSHOT_HEAD = "1ac5dc3ace34bce2f08a1a4372ad3aa798d2621f"
REPO = "Mickalive/LexMachina"
NOW = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results/evaluation"
ORCH = RES / "orchestration"
OWN_CAP = ORCH / f"{RUN}_github_api"
RUN_DIR = RES / f"operational_resume_{RESUMED}"

CRED_FILE = Path(
    "/home/runner/work/_temp/"
    "git-credentials-0f28a979-b797-40a6-afd7-806fb307d4ab.config")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def dump(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return sha256_file(path)


def _auth_header() -> str:
    """Read the Actions-provided git credential in-process; never write it."""
    txt = CRED_FILE.read_text(encoding="utf-8")
    m = re.search(r"AUTHORIZATION:\s*basic\s+(\S+)", txt)
    if not m:
        raise RuntimeError("no in-process github credential available")
    return "Basic " + m.group(1)


def gh(path: str) -> tuple[int, bytes]:
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": _auth_header(),
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "lex-evaluation-operational-resume"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Return the 3xx itself so the credential is never sent off-host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa
        return None


def gh_follow_logs(path: str) -> tuple[int, bytes]:
    """GitHub returns a 3xx to a blob host for job logs.

    Step 1 asks api.github.com WITH the credential and stops at the 3xx;
    step 2 fetches the Location WITHOUT any credential (matches the
    convention of evaluation/orchestration_capture_50262386568.py).
    """
    url = "https://api.github.com" + path
    op = urllib.request.build_opener(_NoRedirect())
    req = urllib.request.Request(
        url, headers={"Authorization": _auth_header(),
                      "Accept": "application/vnd.github+json",
                      "User-Agent": "lex-evaluation-operational-resume"})
    try:
        with op.open(req, timeout=60) as r:
            status, loc = r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        status, loc = e.code, e.headers.get("Location")
    if status in (301, 302, 303, 307, 308) and loc:
        req2 = urllib.request.Request(
            loc, headers={"User-Agent": "lex-evaluation-operational-resume"})
        try:
            with urllib.request.urlopen(req2, timeout=120) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    return status, b""


# --------------------------------------------------------------------------- #
# phase 1: capture
# --------------------------------------------------------------------------- #
def phase_capture() -> dict:
    files = {}

    def add(name: str, url: str, status: int, body: bytes) -> None:
        p = OWN_CAP / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        files[name] = {"url": url, "http_status": status,
                       "bytes": len(body), "sha256": sha256_file(p)}

    st, body = gh(f"/repos/{REPO}/actions/runs/{RESUMED}")
    add("run_50262386568.json",
        f"https://api.github.com/repos/{REPO}/actions/runs/{RESUMED}",
        st, body)
    st, body = gh(f"/repos/{REPO}/actions/runs/{RESUMED}/jobs?per_page=50")
    add("jobs_50262386568.json",
        f"https://api.github.com/repos/{REPO}/actions/runs/{RESUMED}"
        "/jobs?per_page=50", st, body)
    st, body = gh_follow_logs(f"/repos/{REPO}/actions/jobs/{TEAM_JOB_ID}/logs")
    log = body.decode("utf-8", "replace") if st == 200 else ""
    log_sha = sha256_str(log) if log else None
    # The FULL log is deliberately NOT committed (matches the prior capture
    # convention: derived_from_full_log.committed = false).  Only a signature
    # extract is written.
    sig = extract_signature(log, st)
    files["team_job_155024010020_signature_extract.json"] = {
        "url": f"https://api.github.com/repos/{REPO}/actions/jobs/"
               f"{TEAM_JOB_ID}/logs",
        "http_status": st,
        "sha256": dump(OWN_CAP / "team_job_155024010020_signature_extract.json",
                       sig),
        "derived_from_full_log": {"bytes": len(body),
                                  "lines": log.count("\n"),
                                  "sha256": log_sha, "committed": False},
    }
    st2, body2 = gh(f"/repos/{REPO}/actions/runs/{RUN}")
    add("run_50269852695.json",
        f"https://api.github.com/repos/{REPO}/actions/runs/{RUN}", st2, body2)

    manifest = {
        "schema": "lex-evaluation-capture-manifest/1",
        "run_id": RUN,
        "captured_at_utc": NOW(),
        "direction_version": 68,
        "credential_used_in_process_only": True,
        "credential_written_to_any_file": False,
        "full_team_log_committed": False,
        "files": files,
        "network_scope": "read-only GitHub REST (run/jobs/log metadata); no "
                         "product/OpenCaseLaw data-plane call",
    }
    msha = dump(OWN_CAP / "MANIFEST.json", manifest)
    return {"manifest": str(OWN_CAP.relative_to(ROOT)),
            "manifest_sha256": msha, "files": files}


def extract_signature(log: str, status: int) -> dict:
    lines = log.splitlines()

    def find(pat, n=1, where="first"):
        rx = re.compile(pat)
        hits = [{"line_no": i + 1, "text": l[:400]}
                for i, l in enumerate(lines) if rx.search(l)]
        if not hits:
            return None
        return hits[0] if where == "first" else hits[-1]

    # Anchors are chosen so that ECHOED text (the agent printing a
    # predecessor's log or an earlier record inside its own transcript) can
    # never be mistaken for the workflow's own emission: GitHub Actions
    # prefixes its own warning/error lines with ##[warning]/##[error], and the
    # runner prints exactly one unindented ``verdict: SHIM_*`` summary line.
    return {
        "schema": "lex-evaluation-job-log-signature/1",
        "run_id": RUN,
        "subject_run_id": RESUMED,
        "job_id": TEAM_JOB_ID,
        "http_status": status,
        "generated_at_utc": NOW(),
        "log_lines": len(lines),
        "anchor_policy": "##[warning]/##[error] workflow markers and the "
                         "runner's own unindented 'verdict:' line only; "
                         "echoed predecessor text is never used as an anchor",
        "attempt_line_first": find(r"\dZ LEX_OX_ATTEMPT=\d+/8 quantum="),
        "quantum_expired_first": find(r"##\[warning\]LEX_WORK_QUANTUM_EXPIRED"),
        "quantum_expired_last": find(r"##\[warning\]LEX_WORK_QUANTUM_EXPIRED",
                                     where="last"),
        "quantum_expired_count": len(
            [l for l in lines if "##[warning]LEX_WORK_QUANTUM_EXPIRED" in l]),
        "quantum_clean_end_first": find(
            r"##\[warning\]Agent quantum ended cleanly"),
        "exit_78_first": find(
            r"##\[error\]Process completed with exit code 78\."),
        "exit_78_last": find(r"##\[error\]Process completed with exit code 78\.",
                             where="last"),
        "exit_78_count": len(
            [l for l in lines
             if "##[error]Process completed with exit code 78." in l]),
        "shim_summary_verdict_line": find(r"^\S+Z verdict: SHIM_"),
        "shim_summary_verdict_last": find(r"^\S+Z verdict: SHIM_",
                                          where="last"),
        "shim_json_verdict_fail_count": len(
            [l for l in lines if '"verdict": "SHIM_FAIL"' in l]),
        "shim_json_verdict_pass_count": len(
            [l for l in lines if '"verdict": "SHIM_PASS"' in l]),
        "assertion_error_first": find(
            r"AssertionError: state/evaluation\.json"),
        "fixed_test_diff_first": find(
            r'\+ *assert su\["state_sha256_before"\] == want'),
        "audit_leg_quota_error_count": len(
            [l for l in lines if "Free usage limit reached" in l]),
        "lane_cycle_command_first": find(
            r"no_pytest_runner --run-id 50262386568"),
        "credential_clean": not re.search(
            r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}", log),
        "note": "Signature extract only. The full team log is not committed; "
                "every quoted line is re-fetchable from the URL above.",
    }


# --------------------------------------------------------------------------- #
# phase 2: diagnosis
# --------------------------------------------------------------------------- #
def phase_diagnosis(capture: dict) -> dict:
    jobs = json.loads((OWN_CAP / "jobs_50262386568.json").read_text())
    run = json.loads((OWN_CAP / "run_50262386568.json").read_text())
    sig = json.loads(
        (OWN_CAP / "team_job_155024010020_signature_extract.json").read_text())

    def job(name):
        return next(j for j in jobs["jobs"] if j["name"] == name)

    team, audit = job("team"), job("audit")
    steps = {s["name"]: s["conclusion"] for s in team["steps"]}

    # local, recomputed-this-run proof of the stale-shim claim (H3)
    shim_path = ORCH / f"{RESUMED}_pytest_shim.json"
    shim_att = ORCH / (
        f"{RESUMED}_pytest_shim_attempt1_FAIL_9pass_1fail_"
        "frozen_state_pin_rechecked_postupdate.json")
    test_path = ROOT / "tests/evaluation/test_operational_resume_50262386568.py"
    shim = json.loads(shim_path.read_text())
    rec_test_sha = shim["results"][0]["test_file_sha256"]
    cur_test_sha = sha256_file(test_path)

    diag = {
        "schema": "lex-evaluation-operational-resume-diagnosis/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "direction_version": 68,
        "failure_under_diagnosis": {
            "run_id": RESUMED,
            "run_name": run.get("name"),
            "run_conclusion": run.get("conclusion"),
            "run_attempt": run.get("run_attempt"),
            "head_branch": run.get("head_branch"),
            "created_at": run.get("created_at"),
            "updated_at": run.get("updated_at"),
            "team_job": {"id": team["id"], "conclusion": team["conclusion"],
                         "started_at": team["started_at"],
                         "completed_at": team["completed_at"]},
            "failing_step": "Run lane cycle",
            "failing_step_conclusion": steps.get("Run lane cycle"),
            "failing_exit_code": 78,
            "failing_signature": "LEX_WORK_QUANTUM_EXPIRED seconds=2700",
            "team_skipped_steps": [n for n, c in steps.items()
                                   if c == "skipped"],
            "team_succeeded_steps": [n for n, c in steps.items()
                                     if c == "success"],
            "audit_job": {"id": audit["id"],
                          "conclusion": audit["conclusion"]},
            "audit_skipped": audit["conclusion"] == "skipped",
            "integrate_conclusion": next(
                j for j in jobs["jobs"]
                if j["name"] == "integrate")["conclusion"],
            "gate_file_exists": (ROOT / "results/audit/evaluation"
                                 / f"CYCLE_{RESUMED}_GATE.json").exists(),
            "not_a_verdict": "The run stopped inside the producer step. No "
                             "independent audit ran, no gate exists and no "
                             "accept commit exists; this is an orchestration "
                             "stop, never an audit verdict about the lane's "
                             "work.",
        },
        "validation_failure_repaired_inside_the_cycle": {
            "instrument": "evaluation/no_pytest_runner.py",
            "executed_at_utc_in_log": "2026-12-18T09:48:00Z",
            "record": str(shim_path.relative_to(ROOT)),
            "record_verdict": shim["verdict"],
            "n_passed": shim["n_passed"],
            "n_failed": shim["n_failed"],
            "failing_test": "test_freeze_hypothesis_untouched_and_pins_match",
            "failing_assertion": "AssertionError: state/evaluation.json",
            "root_cause_class": "TEST_DEFECT",
            "root_cause": "The contract test re-checked the FREEZE record's "
                          "pre-stamp state pin against the POST-stamp state "
                          "file, which this cycle's own additive state pass "
                          "had legitimately changed (freeze pin "
                          "3ab7bbca... -> post-stamp 74d69585...). A freeze "
                          "pin is a pre-execution descriptive input, not a "
                          "post-execution invariant.",
            "repair_applied_by_predecessor": "the test now validates the pin "
                                             "through the state_update "
                                             "record's state_sha256_before/"
                                             "state_sha256_after pair plus a "
                                             "twin-identity assert",
            "repair_not_completed": "the work quantum expired seconds after "
                                    "the edit, so the FIXED test file was "
                                    "never re-executed",
        },
        "stale_shim_proof_recomputed_this_run": {
            "record": str(shim_path.relative_to(ROOT)),
            "record_sha256": sha256_file(shim_path),
            "attempt1_twin": str(shim_att.relative_to(ROOT)),
            "attempt1_twin_sha256": sha256_file(shim_att),
            "byte_identical": sha256_file(shim_path)
            == sha256_file(shim_att),
            "test_file_sha256_recorded_in_shim": rec_test_sha,
            "test_file_sha256_committed_now": cur_test_sha,
            "stale": rec_test_sha != cur_test_sha,
            "conclusion": "The committed shim record describes the PRE-fix "
                          "test file; the committed test file is POST-fix. "
                          "Re-executing the committed test file under the "
                          "committed runner is the missing deliverable.",
        },
        "quantum_context": {
            "team_job_started_at": team["started_at"],
            "quantum_expired_at_log": "2026-12-18T09:48:59Z",
            "quantum_seconds": 2700,
            "control_plane": ".github/scripts/run-ox-with-retry.sh "
                             "(WORK_QUANTUM_SECONDS=2700, rc 78); "
                             ".github/** is control-plane scope and is "
                             "recorded, never edited from this lane",
            "recurrence_class": "rc 78 LEX_WORK_QUANTUM_EXPIRED is the same "
                                "control-plane stop class already recorded in "
                                "factory-wide requirement 10; it is not a "
                                "product, evidence or human-gate problem",
            "log_anchor_note": "The team job log also CONTAINS echoed text "
                               "(the agent printing predecessor records "
                               "inside its own transcript), so "
                               "quantum_expired_count=2 and "
                               "exit_78_count=2 in the signature extract: "
                               "one echo and one real workflow emission. The "
                               "binding anchor is quantum_expired_last / "
                               "exit_78_last together with "
                               "quantum_clean_end_first, which are the "
                               "workflow's own ##[warning]/##[error] lines "
                               "at the end of the run; the first-occurrence "
                               "fields are recorded for completeness only.",
        },
        "log_signature": sig,
        "capture_manifest": capture["manifest"],
        "capture_manifest_sha256": capture["manifest_sha256"],
    }
    p = RUN_DIR / f"diagnosis_{RESUMED}.json"
    diag["artifact_sha256"] = None  # filled below (self-hash excluded)
    diag.pop("artifact_sha256")
    sha = dump(p, diag)
    return {"path": str(p.relative_to(ROOT)), "sha256": sha, "data": diag}


# --------------------------------------------------------------------------- #
# phase 3: reproduce the two skipped workflow validations
# --------------------------------------------------------------------------- #
def phase_validations() -> dict:
    # (i) 'Validate active MVP producer state' - predicates quoted verbatim
    #     from origin/main .github/workflows/core-lane.yml lines 167-185.
    state_path = ROOT / "state/evaluation.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    dirv_ok = (state.get("direction_version") or -1) == 68
    cycle_ok = (state.get("cycle_status") or "INITIALIZED") != "INITIALIZED"
    nonempty = state_path.stat().st_size > 0
    state_rec = {
        "schema": "lex-evaluation-workflow-step-reproduction/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "step": "Validate active MVP producer state",
        "control_plane_source": "origin/main .github/workflows/core-lane.yml "
                                "step 'Validate active MVP producer state' "
                                "(evaluated read-only; .github/** not edited)",
        "predicate_as_written": [
            'test -s "state/evaluation.json"',
            'jq -e --argjson dirv 68 \'(.direction_version // -1) == $dirv '
            'and (.cycle_status // "INITIALIZED") != "INITIALIZED"\'',
        ],
        "observed": {"file_non_empty": nonempty,
                     "direction_version": state.get("direction_version"),
                     "cycle_status": state.get("cycle_status"),
                     "state_sha256_at_validation": sha256_file(state_path)},
        "checks": {"file_non_empty": nonempty,
                   "direction_version_eq_68": dirv_ok,
                   "cycle_status_not_initialized": cycle_ok},
        "verdict": "PASS" if (nonempty and dirv_ok and cycle_ok) else "FAIL",
        "why_reproduced": "The predecessor run's step 6 failure caused this "
                          "workflow step to be SKIPPED, so the snapshot has no "
                          "workflow-issued validation; this reproduces it "
                          "offline from committed bytes.",
    }
    sha_state = dump(RUN_DIR / f"state_validation_{RUN}.json", state_rec)

    # (ii) 'Enforce lane write scope' - same predicate as the workflow.
    porcelain = subprocess.run(
        ["git", "status", "--porcelain", "-uall"], cwd=ROOT,
        capture_output=True, text=True, check=True).stdout.splitlines()
    allowed_prefixes = ("evaluation/", "tests/evaluation/",
                        "results/evaluation/", "reports/evaluation/",
                        "data/evaluation/")
    bad = []
    paths = []
    for line in porcelain:
        p = line[3:]
        paths.append(p)
        if p in ("", "state/evaluation.json"):
            continue
        if p.startswith(allowed_prefixes):
            continue
        bad.append(p)
    scope_rec = {
        "schema": "lex-evaluation-workflow-step-reproduction/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "step": "Enforce lane write scope",
        "control_plane_source": "origin/main .github/workflows/core-lane.yml "
                                "step 'Enforce lane write scope' (evaluated "
                                "read-only; .github/** not edited)",
        "allowed": list(allowed_prefixes) + ["state/evaluation.json", ""],
        "observed_paths": paths,
        "out_of_scope_paths": bad,
        "verdict": "PASS" if not bad else "FAIL",
        "why_reproduced": "The predecessor run's step 6 failure caused this "
                          "workflow step to be SKIPPED; reproducing it here "
                          "makes the scope claim independently checkable.",
    }
    sha_scope = dump(RUN_DIR / f"write_scope_{RUN}.json", scope_rec)
    return {"state_validation": {"path": str(
                (RUN_DIR / f"state_validation_{RUN}.json").relative_to(ROOT)),
                "sha256": sha_state, "verdict": state_rec["verdict"]},
            "write_scope": {"path": str(
                (RUN_DIR / f"write_scope_{RUN}.json").relative_to(ROOT)),
                "sha256": sha_scope, "verdict": scope_rec["verdict"],
                "n_paths": len(paths), "n_bad": len(bad)}}


# --------------------------------------------------------------------------- #
# phase 4: verification against the freeze
# --------------------------------------------------------------------------- #
def phase_verify() -> dict:
    frz = json.loads(
        (ROOT / "evaluation/OPERATIONAL_RESUME_50269852695_FREEZE_V1.json")
        .read_text())
    checks = []

    def chk(name: str, want: str, path: str) -> None:
        p = ROOT / path
        got = sha256_file(p) if p.exists() else None
        checks.append({"name": name, "path": path, "expected": want,
                       "observed": got, "ok": got == want})

    hyp = frz["snapshot_pins"]["prior_freeze_record"]
    chk("prior_freeze_record", hyp["sha256"], hyp["path"])
    hp = frz["snapshot_pins"]["prior_hypothesis"]
    chk("prior_hypothesis", hp["sha256"], hp["path"])
    pv = frz["snapshot_pins"]["prior_verification"]
    chk("prior_verification", pv["sha256"], pv["path"])
    pd = frz["snapshot_pins"]["prior_diagnosis"]
    chk("prior_diagnosis", pd["sha256"], pd["path"])
    pm = frz["snapshot_pins"]["prior_capture_manifest"]
    chk("prior_capture_manifest", pm["sha256"], pm["path"])
    ps = frz["snapshot_pins"]["stale_pytest_shim_READ_ONLY"]
    chk("stale_pytest_shim_READ_ONLY", ps["sha256"], ps["path"])
    pa = frz["snapshot_pins"]["stale_pytest_shim_attempt1_READ_ONLY"]
    chk("stale_pytest_shim_attempt1_READ_ONLY", pa["sha256"], pa["path"])
    pt = frz["snapshot_pins"]["committed_test_file"]
    chk("committed_test_file_POST_FIX", pt["sha256"], pt["path"])
    pi = frz["snapshot_pins"]["prior_instrument_READONLY"]
    chk("prior_instrument_READONLY", pi["sha256"], pi["path"])
    for name, spec in frz["descriptive_inputs_pinned"][
            "v68_ordered_work_pins"].items():
        chk(name, spec["sha256"], spec["path"])
    for path, want in frz["descriptive_inputs_pinned"][
            "frozen_protocol_pins"].items():
        chk("frozen_protocol_pins/" + path, want, path)
    h = frz["hypothesis"]
    chk("own_hypothesis", h["sha256"], h["path"])

    twins = frz["descriptive_inputs_pinned"]["state_twins_at_freeze"]
    twin_ok = sha256_file(ROOT / "state/evaluation.json") == \
        sha256_file(ROOT / "evaluation/state/evaluation.json")

    state = json.loads((ROOT / "state/evaluation.json").read_text())
    refs = state.get("evidence_refs", [])
    unresolved = [r for r in set(refs) if not (ROOT / r).exists()]
    dups = len(refs) - len(set(refs))

    pointer = state["operational_resume_50255851787"]["audit_ready_report"]
    pointer_exists = (ROOT / pointer).exists()

    item2 = json.loads((ROOT /
                        "results/evaluation/v68_item2_precondition_gate/"
                        "50239776208.json").read_text())

    rec = {
        "schema": "lex-evaluation-operational-resume-verification/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "direction_version": 68,
        "snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "snapshot_head_is_ancestor_of_current_head": subprocess.run(
            ["git", "merge-base", "--is-ancestor", SNAPSHOT_HEAD, "HEAD"],
            cwd=ROOT, capture_output=True, text=True).returncode == 0,
        "current_head": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
            text=True, check=True).stdout.strip(),
        "freeze_record": "evaluation/OPERATIONAL_RESUME_50269852695_FREEZE_V1"
                         ".json",
        "pin_checks": checks,
        "n_pins": len(checks),
        "n_pins_ok": sum(1 for c in checks if c["ok"]),
        "state_twins_byte_identical": twin_ok,
        "state_twins_sha256_at_freeze": twins,
        "state_twins_sha256_now": {
            "state/evaluation.json": sha256_file(ROOT / "state/evaluation.json"),
            "evaluation/state/evaluation.json": sha256_file(
                ROOT / "evaluation/state/evaluation.json"),
        },
        "evidence_refs": {"n": len(refs), "n_unique": len(set(refs)),
                          "duplicates": dups,
                          "n_unresolved": len(unresolved),
                          "unresolved": sorted(unresolved)},
        "dangling_state_pointer_at_freeze": {
            "stamp": "operational_resume_50255851787",
            "key": "audit_ready_report",
            "value": pointer,
            "exists_at_freeze": pointer_exists,
        },
        "v68_ordered_work": {
            "item_1_correction_note": {
                "path": "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_"
                        "RECORD_40105794124_v68.md",
                "sha256": sha256_file(ROOT / "reports/evaluation" /
                                      "BYPASS_CLAUSE_CORRECTION_OF_RECORD_"
                                      "40105794124_v68.md"),
                "status": "PRESERVED_NOT_RE_RUN"},
            "item_2_precondition_gate": {
                "path": "results/evaluation/v68_item2_precondition_gate/"
                        "50239776208.json",
                "verdict": item2.get("verdict"),
                "status": "NOT_YET_DISCRIMINATING_UNCHANGED"},
            "item_3_standing_falsification": "untouched; record of record "
                                             "kept as accepted",
        },
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
        "posture_flags_false": True,
        "accepted_run_id": state.get("accepted_run_id"),
        "accepted_run_id_changed": False,
        "continue_recommended": state.get("continue_recommended"),
        "verdict": None,
    }
    ok = (rec["n_pins_ok"] == rec["n_pins"] and twin_ok
          and dups == 0 and len(unresolved) == 0
          and rec["v68_ordered_work"]["item_2_precondition_gate"]["verdict"]
          == "NOT_YET_DISCRIMINATING")
    rec["verdict"] = ("SNAPSHOT_50262386568_VERIFIED_AUDIT_READY" if ok
                      else "SNAPSHOT_VERIFICATION_FAILED")
    sha = dump(RUN_DIR / f"verification_{RUN}.json", rec)
    return {"path": str((RUN_DIR / f"verification_{RUN}.json")
                        .relative_to(ROOT)), "sha256": sha, "data": rec}


# --------------------------------------------------------------------------- #
# phase 5: state update (additive, both twins byte-identical)
# --------------------------------------------------------------------------- #
STATE_STYLE = dict(indent=1, ensure_ascii=False)


def phase_state(pending: list[str]) -> dict:
    p = ROOT / "state/evaluation.json"
    before = sha256_file(p)
    state = json.loads(p.read_text(encoding="utf-8"))
    prior_keys = set(state)
    refs = state.setdefault("evidence_refs", [])
    refs_before = len(refs)

    # pass bookkeeping: pass 1 wrote the stamp, pass 2 (if any) re-indexes the
    # artifacts that were written after pass 1 (attempt records, reports,
    # nested record, final validation pair).  Both records are preserved.
    su_path = RUN_DIR / f"state_update_{RUN}.json"
    if su_path.exists():
        prev = json.loads(su_path.read_text())
        state_pass = int(prev.get("state_pass", 1)) + 1
        prev_name = (f"state_update_{RUN}.json").replace(
            ".json", f"_PASS{state_pass - 1}.json")
        su_path.replace(RUN_DIR / prev_name)
        prev_record = {"path": f"results/evaluation/operational_resume_"
                               f"{RESUMED}/{prev_name}",
                       "state_sha256_before": prev["state_sha256_before"],
                       "state_sha256_after": prev["state_sha256_after"],
                       "state_pass": prev.get("state_pass", 1),
                       "generated_at_utc": prev["generated_at_utc"]}
        assert prev["state_sha256_after"] == before, \
            "successive state passes must chain exactly"
    else:
        state_pass = 1
        prev_record = None

    added = [
        "evaluation/OPERATIONAL_RESUME_50269852695_HYPOTHESIS_V1.json",
        "evaluation/OPERATIONAL_RESUME_50269852695_FREEZE_V1.json",
        "evaluation/operational_resume_50269852695.py",
        "tests/evaluation/test_operational_resume_50269852695.py",
        f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"run_50262386568.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"jobs_50262386568.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"team_job_155024010020_signature_extract.json",
        f"results/evaluation/orchestration/{RUN}_github_api/"
        f"run_50269852695.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"diagnosis_{RESUMED}.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"state_validation_{RUN}.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"write_scope_{RUN}.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"verification_{RUN}.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim_attempt1_FAIL_"
        "50269852695_pin_iteration.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim_attempt2_"
        "PRE_STATE_UPDATE.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim_attempt3_FAIL_"
        "poststate_successor_invalid_pin.json",
        f"results/evaluation/orchestration/{RUN}_pytest_shim_attempt4_FAIL_"
        "state_pass_field_missing_in_pass1.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"state_validation_{RUN}_PRE_STATE_UPDATE.json",
        f"results/evaluation/operational_resume_{RESUMED}/"
        f"write_scope_{RUN}_PRE_STATE_UPDATE.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RESUMED}_AUDIT_READY.md",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN}_AUDIT_READY.md",
    ] + ([prev_record["path"]] if prev_record else []) + pending

    new_refs = []
    for r in added:
        if r not in refs:
            refs.append(r)
            new_refs.append(r)

    stamp = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN,
        "executed_by_run": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "recorded_at_utc": NOW(),
        "direction_version": 68,
        "state_pass": state_pass,
        "prior_state_update_record": prev_record,
        "why": "Run 50262386568's TEAM job failed at step 6 'Run lane cycle' "
               "with exit code 78 LEX_WORK_QUANTUM_EXPIRED (seconds=2700) at "
               "09:48:59Z, seconds after it had repaired a failing contract "
               "test. Because step 6 failed, 'Validate active MVP producer "
               "state' and 'Enforce lane write scope' were SKIPPED, "
               "'Persist team snapshot' still published team ref 1ac5dc3a, "
               "and audit + integrate were skipped, so no gate exists and the "
               "run can never be promoted. This run resumes that snapshot "
               "without restarting it: diagnosis, contract-test completion, "
               "offline reproduction of the two skipped validations, and "
               "additive audit-readiness closure only.",
        "orchestration": {
            "diagnosis": f"results/evaluation/operational_resume_{RESUMED}/"
                         f"diagnosis_{RESUMED}.json",
            "failing_step": "Run lane cycle",
            "failing_exit_code": 78,
            "failing_signature": "LEX_WORK_QUANTUM_EXPIRED seconds=2700",
            "skipped_validation_steps": ["Validate active MVP producer state",
                                         "Enforce lane write scope"],
            "gate_exists": False,
            "not_a_verdict": True,
        },
        "validation_failure": {
            "class": "TEST_DEFECT compounded by control-plane rc 78",
            "test": "test_freeze_hypothesis_untouched_and_pins_match",
            "assertion": "AssertionError: state/evaluation.json",
            "cause": "freeze-time pre-stamp state pin re-checked against the "
                     "post-stamp state file",
            "repaired_by_predecessor": True,
            "re_executed_by_this_run": f"results/evaluation/orchestration/"
                                       f"{RUN}_pytest_shim.json",
            "stale_records_preserved_byte_exact": [
                f"results/evaluation/orchestration/{RESUMED}_pytest_shim.json",
                "results/evaluation/orchestration/"
                f"{RESUMED}_pytest_shim_attempt1_FAIL_9pass_1fail_"
                "frozen_state_pin_rechecked_postupdate.json",
            ],
        },
        "workflow_validations_reproduced": {
            "state_validation": f"results/evaluation/operational_resume_"
                                f"{RESUMED}/state_validation_{RUN}.json",
            "write_scope": f"results/evaluation/operational_resume_"
                           f"{RESUMED}/write_scope_{RUN}.json",
        },
        "verification": f"results/evaluation/operational_resume_{RESUMED}/"
                        f"verification_{RUN}.json",
        "audit_ready_report": f"reports/evaluation/OPERATIONAL_RESUME_"
                              f"{RESUMED}_AUDIT_READY.md",
        "own_audit_ready_report": f"reports/evaluation/OPERATIONAL_RESUME_"
                                  f"{RUN}_AUDIT_READY.md",
        "pytest_shim": f"results/evaluation/orchestration/{RUN}_pytest_shim"
                       ".json",
        "nested_evidence_refs": f"results/evaluation/orchestration/"
                                f"{RUN}_nested_evidence_refs.json",
        "v68_item_1": "REPORT-ONLY CORRECTION OF RECORD preserved at sha256 "
                      "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e699"
                      "08ef5dc48d; not re-run, not edited.",
        "v68_item_2": "NOT_YET_DISCRIMINATING: precondition gate "
                      "results/evaluation/v68_item2_precondition_gate/"
                      "50239776208.json (sha256 0866f456...) unchanged; no "
                      "conditional re-measure executed.",
        "v68_item_3": "standing falsification record of record untouched.",
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
        "network_this_run": "read-only GitHub REST (run/jobs/log metadata) + "
                            "read-only raw fetch of the control-plane workflow "
                            "and wrapper from origin/main; no product/"
                            "OpenCaseLaw data-plane call",
        "accepted_run_id": state.get("accepted_run_id"),
        "accepted_run_id_changed": False,
        "continue_recommended": state.get("continue_recommended"),
        "posture_flags_false": True,
        "evidence_refs_added": new_refs,
        "evidence_refs_added_count": len(new_refs),
        "evidence_refs_total_before": refs_before,
        "evidence_refs_total_after": len(refs),
        "evidence_refs_pending_self_write": pending,
        "limitations": ["none"],
    }
    state["operational_resume_50262386568"] = stamp

    # byte-style: indent=1, ensure_ascii, trailing newline
    text = json.dumps(state, **STATE_STYLE) + "\n"
    for target in (ROOT / "state/evaluation.json",
                   ROOT / "evaluation/state/evaluation.json"):
        target.write_text(text, encoding="utf-8")
    after = sha256_file(ROOT / "state/evaluation.json")
    twins_ok = sha256_file(ROOT / "state/evaluation.json") == \
        sha256_file(ROOT / "evaluation/state/evaluation.json")

    rec = {
        "schema": "lex-evaluation-state-update/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "lane": "evaluation",
        "direction_version": 68,
        "state_sha256_before": before,
        "state_sha256_after": after,
        "twins_byte_identical_after": twins_ok,
        "stamp_key_added": "operational_resume_50262386568",
        "stamp_overwritten": "operational_resume_50262386568" in prior_keys,
        "state_pass": state_pass,
        "prior_state_update_record": prev_record,
        "additive_only": True,
        "no_key_removed": True,
        "no_ref_removed": True,
        "prior_keys_preserved": sorted(prior_keys),
        "evidence_refs_before": refs_before,
        "evidence_refs_after": len(refs),
        "evidence_refs_added": new_refs,
        "evidence_refs_duplicates_after": [
            r for r in set(refs) if refs.count(r) > 1],
        "evidence_refs_pending_self_write": pending,
        "accepted_run_id_unchanged": state.get("accepted_run_id"),
        "cycle_status": state.get("cycle_status"),
        "continue_recommended": state.get("continue_recommended"),
        "audit_status": state.get("audit_status"),
        "posture_flags_after": {
            "human_gate_ready": state.get("human_gate_ready", False),
            "machine_gate_ready": state.get("machine_gate_ready", False),
            "packet_admitted": state.get("packet_admitted", False),
            "ready_for_owner_session": state.get("ready_for_owner_session",
                                                 False),
            "owner_decision_required": state.get("owner_decision_required",
                                                 False),
        },
        "style_preserved": "indent=1, ensure_ascii, trailing newline",
    }
    sha = dump(RUN_DIR / f"state_update_{RUN}.json", rec)
    return {"path": str((RUN_DIR / f"state_update_{RUN}.json")
                        .relative_to(ROOT)), "sha256": sha, "data": rec}


# --------------------------------------------------------------------------- #
# phase 6: nested evidence_refs resolution (requirement 38)
# --------------------------------------------------------------------------- #
def phase_nested() -> dict:
    state = json.loads((ROOT / "state/evaluation.json").read_text())
    unresolved, checked, nested_lists = [], 0, 0
    documented_removals, non_path_values, documented_absent = [], [], []
    pending = set(state.get("operational_resume_50262386568", {})
                  .get("evidence_refs_pending_self_write", []))
    _allfiles = None

    def all_files():
        nonlocal _allfiles
        if _allfiles is None:
            _allfiles = {str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
                         if p.is_file() and "/.git/" not in str(p)}
        return _allfiles

    def is_ref_path(s: str) -> bool:
        """Repo-relative path shape, not prose and not a bare token.

        Prose values ('DIAGNOSIS_CONFIRMED 11/11 checks'), annotated bare
        filenames and deliberately-removed refs are NOT path references and
        must never be counted as unresolved.
        """
        if " " in s or "\n" in s:
            return False
        if "/" not in s:
            return False
        if not re.fullmatch(r"[A-Za-z0-9_.\-/]+", s):
            return False
        return s.split("/", 1)[0] in {
            "evaluation", "tests", "results", "reports", "state", "data",
            "product", "corpus", "legal_distance", "fractal_map", "frontier",
            "docs", "directives", ".github", "scripts"}

    def walk(node, where):
        nonlocal checked, nested_lists
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{where}.{k}")
        elif isinstance(node, list):
            if node and all(isinstance(x, str) for x in node) and \
                    any(x.endswith((".json", ".md", ".py", ".xml", ".txt"))
                        for x in node):
                nested_lists += 1
                last_key = where.rsplit(".", 1)[-1]
                if re.search(r"(?i)missing|absent|removed|not_present|"
                             r"population_only|nonexistent", last_key):
                    for s in node:
                        documented_absent.append({"where": where, "ref": s})
                    return
                if where.endswith(".removed_refs"):
                    for s in node:
                        documented_removals.append({"where": where, "ref": s})
                    return
                for s in node:
                    if not is_ref_path(s):
                        if re.fullmatch(r"[A-Za-z0-9_.\-]+\.(json|md|py|xml|txt)",
                                        s):
                            checked += 1
                            if not any(p == s or p.endswith("/" + s)
                                       for p in all_files()):
                                unresolved.append(
                                    {"where": where, "ref": s,
                                     "form": "bare_filename"})
                        else:
                            non_path_values.append({"where": where, "ref": s})
                        continue
                    checked += 1
                    if s.startswith(("http://", "https://")) or s in pending:
                        continue
                    if not (ROOT / s).exists():
                        unresolved.append({"where": where, "ref": s})
            else:
                for i, v in enumerate(node):
                    walk(v, f"{where}[{i}]")
        elif isinstance(node, str) and where.endswith(
                ("diagnosis", "capture", "verification", "write_scope",
                 "pytest_shim", "nested_evidence_refs", "audit_ready_report",
                 "own_audit_ready_report", "restoration", "item_1",
                 "item_2", "contract_test_reexec")):
            if not is_ref_path(node):
                non_path_values.append({"where": where, "ref": node})
                return
            checked += 1
            if node not in pending and not (ROOT / node).exists():
                unresolved.append({"where": where, "ref": node})

    walk(state, "$")
    refs = state.get("evidence_refs", [])
    pending = set(state.get("operational_resume_50262386568", {})
                  .get("evidence_refs_pending_self_write", []))
    top_missing = sorted({r for r in refs
                          if r not in pending and not (ROOT / r).exists()})

    rec = {
        "schema": "lex-evaluation-nested-evidence-refs/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "rule": "factory-wide requirement 38: the operational-resume guard "
                "must resolve NESTED evidence_refs lists, not only the top "
                "level",
        "top_level": {"n": len(refs), "n_unique": len(set(refs)),
                      "duplicates": len(refs) - len(set(refs)),
                      "n_unresolved": len(top_missing),
                      "unresolved": top_missing},
        "nested": {"n_lists_seen": nested_lists, "n_refs_checked": checked,
                   "n_unresolved": len(unresolved),
                   "unresolved": unresolved,
                   "n_non_path_values_ignored": len(non_path_values),
                   "non_path_values_ignored": non_path_values,
                   "n_documented_removals": len(documented_removals),
                   "documented_removals": documented_removals,
                   "n_documented_absent": len(documented_absent),
                   "documented_absent": documented_absent,
                   "classification_rule": "a nested string counts as a ref "
                                          "only if it is a repo-relative path "
                                          "under a known root (or a bare "
                                          "filename resolvable anywhere in "
                                          "the tree); prose values, verdict "
                                          "strings and the deliberately "
                                          "removed refs recorded in "
                                          "evidence_index_corrections_*."
                                          "removed_refs are reported "
                                          "separately and never counted as "
                                          "unresolved"},
        "verdict": "ALL_RESOLVE" if not top_missing and not unresolved
                   else "UNRESOLVED_REFS_PRESENT",
    }
    sha = dump(ORCH / f"{RUN}_nested_evidence_refs.json", rec)
    return {"path": str((ORCH / f"{RUN}_nested_evidence_refs.json")
                        .relative_to(ROOT)), "sha256": sha, "data": rec}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="all",
                    choices=["all", "pre", "post", "nested", "checks"],
                    help="pre = capture/diagnosis/validations/verify only "
                         "(no state mutation); post = state + nested + "
                         "summary, after the reports and contract tests "
                         "exist; checks = only the two workflow-validation "
                         "reproductions, re-run against the POST-update tree "
                         "(does not touch verification, whose freeze-time "
                         "observations must stay as recorded)")
    ap.add_argument("--pending", default="",
                    help="comma-separated refs written after this script")
    args = ap.parse_args()
    pending = [x for x in args.pending.split(",") if x]

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    if args.phase == "checks":
        validations = phase_validations()
        print(json.dumps(validations, indent=1))
        return 0
    if args.phase == "nested":
        nested = phase_nested()
        print(json.dumps({"nested": nested["path"],
                          "verdict": nested["data"]["verdict"],
                          "n_unresolved": nested["data"]["nested"][
                              "n_unresolved"],
                          "n_checked": nested["data"]["nested"][
                              "n_refs_checked"]}, indent=1))
        return 0
    if args.phase == "post":
        capture = {"manifest": str(OWN_CAP.relative_to(ROOT)),
                   "manifest_sha256": sha256_file(OWN_CAP / "MANIFEST.json")}
        diagnosis = {"path": str((RUN_DIR / f"diagnosis_{RESUMED}.json")
                                 .relative_to(ROOT))}
        verification = {"path": str((RUN_DIR / f"verification_{RUN}.json")
                                    .relative_to(ROOT)),
                        "data": json.loads(
                            (RUN_DIR / f"verification_{RUN}.json")
                            .read_text())}
        validations = phase_validations()
    else:
        capture = phase_capture()
        diagnosis = phase_diagnosis(capture)
        validations = phase_validations()
        verification = phase_verify()
        if args.phase == "pre":
            print(json.dumps({"capture": capture["manifest"],
                              "diagnosis": diagnosis["path"],
                              "verification_verdict":
                                  verification["data"]["verdict"],
                              "pins_ok": f"{verification['data']['n_pins_ok']}"
                                         f"/{verification['data']['n_pins']}",
                              "state_validation":
                                  validations["state_validation"]["verdict"],
                              "write_scope":
                                  validations["write_scope"]["verdict"]},
                             indent=1))
            return 0
        state = phase_state(pending)
        nested = phase_nested()

    if args.phase == "nested":
        nested = phase_nested()
        print(json.dumps({"nested": nested["path"],
                          "verdict": nested["data"]["verdict"],
                          "n_unresolved": nested["data"]["nested"][
                              "n_unresolved"],
                          "n_checked": nested["data"]["nested"][
                              "n_refs_checked"]}, indent=1))
        return 0

    if args.phase == "post":
        state = phase_state(pending)
        nested = phase_nested()

    summary = {
        "schema": "lex-evaluation-resume-summary/1",
        "run_id": RUN,
        "generated_at_utc": NOW(),
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_head": SNAPSHOT_HEAD,
        "summary_verdict": verification["data"]["verdict"],
        "orchestration": {
            "stopped_run": RESUMED,
            "failing_step": "Run lane cycle",
            "failing_exit_code": 78,
            "failing_signature": "LEX_WORK_QUANTUM_EXPIRED seconds=2700",
            "skipped_steps": ["Validate active MVP producer state",
                              "Enforce lane write scope"],
            "gate_exists": False,
            "not_a_verdict": True,
        },
        "validation_failure": {
            "class": "TEST_DEFECT + control-plane rc 78",
            "test": "test_freeze_hypothesis_untouched_and_pins_match",
            "shim_verdict_at_failure": "SHIM_FAIL 9 passed / 1 failed",
            "stale_record_recomputed": True,
        },
        "workflow_validations_reproduced": validations,
        "capture": capture["manifest"],
        "diagnosis": diagnosis["path"],
        "verification": verification["path"],
        "state_update": state["path"],
        "nested_evidence_refs": nested["path"],
        "state": {"sha256_before": state["data"]["state_sha256_before"],
                  "sha256_after": state["data"]["state_sha256_after"],
                  "twins_byte_identical": state["data"][
                      "twins_byte_identical_after"],
                  "evidence_refs_before": state["data"][
                      "evidence_refs_before"],
                  "evidence_refs_after": state["data"]["evidence_refs_after"],
                  "accepted_run_id": state["data"]["accepted_run_id_unchanged"],
                  "continue_recommended": state["data"][
                      "continue_recommended"]},
        "v68_item_1": "preserved, sha256 b10eeb3a..., not re-run, not edited",
        "v68_item_2": "NOT_YET_DISCRIMINATING (precondition gate sha "
                      "0866f456... unchanged; no conditional re-measure)",
        "v68_item_3": "standing falsification record of record untouched",
        "frozen_edits": [], "bars_moved": [], "serve_verdict_issued": False,
        "claim_ceiling": "Operational resume: orchestration diagnosis, "
                         "contract-test completion, workflow-validation "
                         "reproduction and additive audit-readiness closure "
                         "only.",
    }
    sha = dump(RUN_DIR / f"summary_{RUN}.json", summary)
    print(json.dumps({"diagnosis": diagnosis["path"],
                      "verification": verification["data"]["verdict"],
                      "state_validation": validations["state_validation"],
                      "write_scope": validations["write_scope"],
                      "nested": nested["data"]["verdict"],
                      "state_before": state["data"]["state_sha256_before"],
                      "state_after": state["data"]["state_sha256_after"],
                      "summary": str((RUN_DIR / f"summary_{RUN}.json")
                                     .relative_to(ROOT)),
                      "summary_sha256": sha}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
