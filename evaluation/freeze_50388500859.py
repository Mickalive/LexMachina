#!/usr/bin/env python3
"""Freeze-first capture for evaluation run 50388500859 (OPERATIONAL_RESUME).

Runs BEFORE any claim-bearing artifact: captures the public GitHub REST records
for the resumed run 50385748159 (whose persisted producer snapshot this run
resumes), the two earlier chain links (50385483853 producer failure and
50383815863 audit failure, which establish the resilience dispatch branches),
pins every claim-bearing input, and writes the hypothesis + freeze pair +
snapshot manifest.

No measurement, no verdict and no state update is produced here.

REUSE-FIRST: adapted from evaluation/freeze_50385748159.py (same capture
schema, same manifest schema, same pin discipline).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50388500859"
RESUMED = "50385748159"                       # producer snapshot resumed by THIS run
RESUMED_TEAM_JOB = 155450281982               # failure at step 6, 902 s
RESUMED_AUDIT_JOB = 155459741712              # skipped
RESUMED_RESILIENCE_JOB = 155459740724         # success -> dispatched THIS run
CHAIN_PRED = "50385483853"                    # producer failure -> dispatched RESUMED
CHAIN_PRED_TEAM_JOB = 155449376256            # failure at step 6, 16 s
CHAIN_PRED_AUDIT_JOB = 155450129054           # skipped
AUDIT_BRANCH_RUN = "50383815863"              # team success, audit step 5 failure
AUDIT_BRANCH_TEAM_JOB = 155443470887
AUDIT_BRANCH_AUDIT_JOB = 155448501400          # failure at step 5, 58 s
# snapshot geometry: pack of record = complete pack of the RESUMED run itself
SNAP_HEAD = "65980df38da13c77f73fb4a5f36351f6172aa74c"
SNAP_PARENT = "2cb9dd1add578f633c419d2fa667a9ea421841ef"   # direct parent of head
SNAP_BASE = "1a7723b3478db52729755f5c32abd6abdfdac42c"      # pack base
PACK_AUTHOR_RUN = RESUMED
DISPATCH_SHAS = {
    "50363815977": "0e48649b4cd07b413bc50be71b5392e274ad938a",
    "50370502886": "e9d1b08ebb5997409dac52680eca457d2c776243",
    "50370858964": "512564e8c233f27cb4f9892b42155e4a8eda1727",
    "50383815863": "b316dfbbe3810f6d2efe86c9783bc2e74582e920",
    "50385483853": "b316dfbbe3810f6d2efe86c9783bc2e74582e920",
    "50385748159": "2233af46515ed961b65323692dd97ec53dd5882d",
    RUN: "2233af46515ed961b65323692dd97ec53dd5882d",
}
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"

API = "https://api.github.com/repos/Mickalive/LexMachina"
TOKEN_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"Bearer\s+[A-Za-z0-9._~+/-]{12,}|Authorization\s*:)")
captures: list[dict] = []
token_hits = 0
RATE_LIMIT_RE = re.compile(r"API rate limit exceeded")
REST_NEEDED = 22          # unauthenticated core endpoints consumed by one pass
WAIT_BUDGET_S = 3300      # hard ceiling on waiting for the 60/h reset


def rate_limited(body: bytes) -> bool:
    return bool(RATE_LIMIT_RE.search(body.decode("utf-8", "replace")))


def wait_for_quota() -> dict:
    """Block until the unauthenticated core quota is available again.

    The reset timestamp is read from /rate_limit (that endpoint itself stays
    reachable when core is exhausted), so the wait is bounded and auditable
    instead of burning the whole capture pass on 403 bodies.
    """
    waited = 0
    rounds = 0
    while True:
        req = urllib.request.Request(
            f"{API}/rate_limit",
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "lex-evaluation-freeze"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                rl = json.loads(r.read().decode())
        except Exception:  # noqa: BLE001 - bounded retry, never silent
            rl = {}
        core = (rl.get("resources") or {}).get("core") or {}
        remaining = core.get("remaining")
        reset = core.get("reset")
        if remaining is not None and remaining >= REST_NEEDED:
            return {"waited_s": waited, "rounds": rounds,
                    "remaining_at_start": remaining, "reset": reset}
        if waited >= WAIT_BUDGET_S:
            return {"waited_s": waited, "rounds": rounds,
                    "remaining_at_start": remaining, "reset": reset,
                    "budget_exhausted": True}
        target = (reset or 0) + 5
        sleep_s = min(max(target - time.time(), 5), 60)
        time.sleep(sleep_s)
        waited += int(sleep_s)
        rounds += 1


def fetch(name: str, url: str, expect: int = 200) -> bytes:
    global token_hits
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "lex-evaluation-freeze"})
    code = None
    body = b""
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
            body = r.read()
    except urllib.error.HTTPError as e:
        code = e.code
        body = e.read()
    except Exception as e:  # noqa: BLE001 - recorded, never silently dropped
        code = -1
        body = str(e).encode()
    token_hits += len(TOKEN_RE.findall(body.decode("utf-8", "replace")))
    CAP.mkdir(parents=True, exist_ok=True)
    (CAP / name).write_bytes(body)
    captures.append({"file": name, "url": url, "http_status": code,
                     "expected": expect, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest()})
    return body


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def main() -> int:
    global token_hits
    # ---- bounded wait for unauthenticated core quota ----------------------- #
    quota = wait_for_quota()

    # ---- public HTML pages (no API quota; annotations + durations) -------- #
    html_pages = [
        ("html_job_{RESUMED}_{team}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{RESUMED}"
         f"/job/{RESUMED_TEAM_JOB}"),
        ("html_run_{RESUMED}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{RESUMED}"),
        ("html_job_{CHAIN_PRED}_{team}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{CHAIN_PRED}"
         f"/job/{CHAIN_PRED_TEAM_JOB}"),
        ("html_run_{CHAIN_PRED}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{CHAIN_PRED}"),
        ("html_run_{AUDIT}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{AUDIT}"),
        ("html_run_{RUN}.html",
         f"https://github.com/Mickalive/LexMachina/actions/runs/{RUN}"),
    ]
    for tmpl, url in html_pages:
        name = tmpl.format(RESUMED=RESUMED, team="team", RUN=RUN,
                           CHAIN_PRED=CHAIN_PRED, AUDIT=AUDIT_BRANCH_RUN)
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 lex-evaluation-freeze"})
        body = b""
        code = -1
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                code = r.status
                body = r.read()
        except urllib.error.HTTPError as e:
            code = e.code
            body = e.read()
        except Exception as e:  # noqa: BLE001 - recorded, never silently dropped
            body = str(e).encode()
        token_hits += len(TOKEN_RE.findall(body.decode("utf-8", "replace")))
        CAP.mkdir(parents=True, exist_ok=True)
        (CAP / name).write_bytes(body)
        captures.append({"file": name, "url": url, "http_status": code,
                         "expected": 200, "bytes": len(body),
                         "sha256": hashlib.sha256(body).hexdigest(),
                         "source": "public github.com html (no api quota)"})

    # ---- resumed run 50385748159 (the snapshot this run resumes) ---------- #
    fetch(f"run_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}")
    fetch(f"jobs_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}/jobs?per_page=50")
    fetch(f"annotations_{RESUMED_TEAM_JOB}.json",
          f"{API}/check-runs/{RESUMED_TEAM_JOB}/annotations")
    fetch(f"annotations_{RESUMED_AUDIT_JOB}.json",
          f"{API}/check-runs/{RESUMED_AUDIT_JOB}/annotations")
    fetch(f"annotations_{RESUMED_RESILIENCE_JOB}.json",
          f"{API}/check-runs/{RESUMED_RESILIENCE_JOB}/annotations")
    fetch(f"joblog_{RESUMED_TEAM_JOB}_403.json",
          f"{API}/actions/jobs/{RESUMED_TEAM_JOB}/logs")
    fetch(f"joblog_{RESUMED_AUDIT_JOB}_403.json",
          f"{API}/actions/jobs/{RESUMED_AUDIT_JOB}/logs")

    # ---- chain link 1: 50385483853 (producer failure -> dispatched RESUMED) #
    fetch(f"run_{CHAIN_PRED}.json", f"{API}/actions/runs/{CHAIN_PRED}")
    fetch(f"jobs_{CHAIN_PRED}.json", f"{API}/actions/runs/{CHAIN_PRED}/jobs?per_page=50")
    fetch(f"annotations_{CHAIN_PRED_TEAM_JOB}.json",
          f"{API}/check-runs/{CHAIN_PRED_TEAM_JOB}/annotations")
    fetch(f"annotations_{CHAIN_PRED_AUDIT_JOB}.json",
          f"{API}/check-runs/{CHAIN_PRED_AUDIT_JOB}/annotations")
    fetch(f"joblog_{CHAIN_PRED_TEAM_JOB}_403.json",
          f"{API}/actions/jobs/{CHAIN_PRED_TEAM_JOB}/logs")

    # ---- chain link 0: 50383815863 (audit failure -> dispatched CHAIN_PRED) #
    fetch(f"run_{AUDIT_BRANCH_RUN}.json", f"{API}/actions/runs/{AUDIT_BRANCH_RUN}")
    fetch(f"jobs_{AUDIT_BRANCH_RUN}.json",
          f"{API}/actions/runs/{AUDIT_BRANCH_RUN}/jobs?per_page=50")
    fetch(f"annotations_{AUDIT_BRANCH_AUDIT_JOB}.json",
          f"{API}/check-runs/{AUDIT_BRANCH_AUDIT_JOB}/annotations")
    fetch(f"annotations_{AUDIT_BRANCH_TEAM_JOB}.json",
          f"{API}/check-runs/{AUDIT_BRANCH_TEAM_JOB}/annotations")
    fetch(f"joblog_{AUDIT_BRANCH_AUDIT_JOB}_403.json",
          f"{API}/actions/jobs/{AUDIT_BRANCH_AUDIT_JOB}/logs")

    # ---- this run ---------------------------------------------------------- #
    fetch(f"run_{RUN}.json", f"{API}/actions/runs/{RUN}")
    fetch(f"jobs_{RUN}.json", f"{API}/actions/runs/{RUN}/jobs?per_page=50")

    ls = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO, capture_output=True,
                        text=True).stdout
    token_hits += len(TOKEN_RE.findall(ls))
    (CAP / "git_ls_remote_all_refs.txt").write_text(ls)
    captures.append({"file": "git_ls_remote_all_refs.txt", "url": "git ls-remote origin",
                     "http_status": 0, "expected": 0, "bytes": len(ls.encode()),
                     "sha256": hashlib.sha256(ls.encode()).hexdigest()})

    # workflow + wrapper byte-identity across the dispatch shas (provenance)
    wf = {}
    for run_id, sha_ref in DISPATCH_SHAS.items():
        for rel in (".github/workflows/core-lane.yml",
                    ".github/scripts/run-ox-with-retry.sh"):
            p = subprocess.run(["git", "show", f"{sha_ref}:{rel}"], cwd=REPO,
                               capture_output=True)
            wf.setdefault(rel, {})[f"{run_id}@{sha_ref[:8]}"] = (
                hashlib.sha256(p.stdout).hexdigest() if p.returncode == 0 else None)
    wf_doc = {
        "schema": "lex-evaluation-workflow-blob-shas/1",
        "generated_at_utc": NOW,
        "dispatch_shas": DISPATCH_SHAS,
        "shas": wf,
        "byte_identical_across_dispatch_shas":
            all(len(set(v.values())) == 1 and None not in v.values() for v in wf.values()),
    }
    (CAP / "workflow_wrapper_blob_shas.json").write_text(
        json.dumps(wf_doc, indent=2, sort_keys=True) + "\n")
    captures.append({"file": "workflow_wrapper_blob_shas.json", "url": "git show (local)",
                     "http_status": 0, "expected": 0,
                     "bytes": len(json.dumps(wf_doc)), "sha256": None})

    man = {"schema": "lex-evaluation-rest-capture-manifest/1", "run_id": RUN,
           "generated_at_utc": NOW, "auth": "unauthenticated public REST",
           "quota_wait": quota,
           "token_shaped_matches": token_hits, "captures": captures}
    (CAP / "MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")

    # ---- snapshot manifest: the complete pack carried by the snapshot -- #
    diff_out = subprocess.run(["git", "diff", "--name-only", SNAP_BASE, SNAP_HEAD],
                              cwd=REPO, capture_output=True, text=True).stdout
    pack_paths = sorted(ln.strip() for ln in diff_out.splitlines() if ln.strip())
    files = []
    for rel in pack_paths:
        blob = subprocess.run(["git", "show", f"{SNAP_HEAD}:{rel}"], cwd=REPO,
                              capture_output=True)
        if blob.returncode != 0:
            continue
        files.append({"path": rel,
                      "commit": subprocess.run(
                          ["git", "log", "-1", "--format=%H", SNAP_HEAD, "--", rel],
                          cwd=REPO, capture_output=True, text=True).stdout.strip(),
                      "sha256": hashlib.sha256(blob.stdout).hexdigest(),
                      "bytes": len(blob.stdout)})
    # local checkout vs the origin ref of the resumed run's team snapshot
    own_diff = subprocess.run(
        ["git", "diff", "--name-only", SNAP_HEAD,
         f"origin/cycle/core/evaluation/{RESUMED}/team"],
        cwd=REPO, capture_output=True, text=True).stdout
    own_paths = sorted(ln.strip() for ln in own_diff.splitlines() if ln.strip())
    parent_delta = subprocess.run(
        ["git", "diff", "--name-only", SNAP_PARENT, SNAP_HEAD],
        cwd=REPO, capture_output=True, text=True).stdout
    parent_paths = sorted(ln.strip() for ln in parent_delta.splitlines() if ln.strip())
    commits = subprocess.run(["git", "log", "--format=%H", f"{SNAP_BASE}..{SNAP_HEAD}"],
                             cwd=REPO, capture_output=True, text=True).stdout.split()
    manifest = {"schema": "lex-evaluation-snapshot-manifest/1", "run_id": RUN,
                "resumed_run_id": RESUMED, "snapshot_head": SNAP_HEAD,
                "snapshot_parent": SNAP_PARENT,
                "snapshot_base_of_resumed_run": SNAP_BASE,
                "pack_author_run_id": PACK_AUTHOR_RUN,
                "snapshot_local_vs_origin_team_ref_files": len(own_paths),
                "snapshot_local_vs_origin_team_ref_paths": own_paths,
                "resumed_run_own_pack_files": len(pack_paths),
                "resumed_run_own_pack_paths": pack_paths,
                "snapshot_parent_delta_files": len(parent_paths),
                "snapshot_parent_delta_paths": parent_paths,
                "pack_commits": commits,
                "pack_of_record": (
                    f"complete pack of run {PACK_AUTHOR_RUN} (the resumed run itself) "
                    f"carried by snapshot {SNAP_HEAD}: git diff --name-only {SNAP_BASE} "
                    f"{SNAP_HEAD} = {len(files)} paths across {len(commits)} commits "
                    "(freeze-first, deliverable, report finalization)"),
                "pack_note": (
                    f"run {RESUMED} DID produce a complete pack this time: its team job "
                    f"{RESUMED_TEAM_JOB} failed at step 6 'Run lane cycle' (rc=1, 902 s) "
                    "AFTER the agent had committed all three of its commits, so steps 7 "
                    "and 9 were skipped while step 10 persisted the completed tree; the "
                    f"snapshot therefore carries run {RESUMED}'s own {len(files)}-path "
                    "pack unchanged and equals the origin team ref"),
                "generated_at_utc": NOW, "files": files}
    (REPO / f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    # ---- pins frozen before any claim-bearing execution ---------------------- #
    def pin(rel: str) -> str | None:
        return sha(REPO / rel)

    pins = {
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
            pin("reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
        "results/evaluation/bypass_clause_correction/40113448025.json":
            pin("results/evaluation/bypass_clause_correction/40113448025.json"),
        "results/evaluation/counter_authority_falsify_v68/68.json":
            pin("results/evaluation/counter_authority_falsify_v68/68.json"),
        "evaluation/v68_item2_precondition_gate_v2.py":
            pin("evaluation/v68_item2_precondition_gate_v2.py"),
        "tests/evaluation/test_multilingual_counter_probe_validity.py":
            pin("tests/evaluation/test_multilingual_counter_probe_validity.py"),
        "tests/evaluation/test_mount_provenance_gate.py":
            pin("tests/evaluation/test_mount_provenance_gate.py"),
        "tests/evaluation/test_audit_correction_verification.py":
            pin("tests/evaluation/test_audit_correction_verification.py"),
        "tests/evaluation/test_operational_resume_50385748159.py":
            pin("tests/evaluation/test_operational_resume_50385748159.py"),
        "reports/evaluation/OPERATIONAL_RESUME_50385748159_AUDIT_READY.md":
            pin("reports/evaluation/OPERATIONAL_RESUME_50385748159_AUDIT_READY.md"),
        "results/evaluation/operational_resume_50385748159/diagnosis_50385748159.json":
            pin("results/evaluation/operational_resume_50385748159/"
                "diagnosis_50385748159.json"),
        "results/evaluation/operational_resume_50385748159/"
        "snapshot_verification_50385748159.json":
            pin("results/evaluation/operational_resume_50385748159/"
                "snapshot_verification_50385748159.json"),
        "results/evaluation/operational_resume_50385748159/state_update_50385748159.json":
            pin("results/evaluation/operational_resume_50385748159/"
                "state_update_50385748159.json"),
        "results/evaluation/v68_item2_precondition_gate/50385748159_recheck.json":
            pin("results/evaluation/v68_item2_precondition_gate/50385748159_recheck.json"),
        "state/evaluation.json": pin("state/evaluation.json"),
        "evaluation/state/evaluation.json": pin("evaluation/state/evaluation.json"),
        "mount:/tmp/lex_accepted/product/state/product.json":
            sha(Path("/tmp/lex_accepted/product/state/product.json")),
        "mount:/tmp/lex_accepted/product/product/query/counter_evidence_span.py":
            sha(Path("/tmp/lex_accepted/product/product/query/counter_evidence_span.py")),
    }

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "mode": "OPERATIONAL_RESUME", "frozen_at_utc": NOW,
        "resumed_run_id": RESUMED, "resumed_team_job_id": RESUMED_TEAM_JOB,
        "resumed_audit_job_id": RESUMED_AUDIT_JOB,
        "resumed_resilience_job_id": RESUMED_RESILIENCE_JOB,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "snapshot_base_of_resumed_run": SNAP_BASE,
        "pack_author_run_id": PACK_AUTHOR_RUN,
        "chain_predecessor_run_id": CHAIN_PRED,
        "chain_predecessor_team_job_id": CHAIN_PRED_TEAM_JOB,
        "chain_predecessor_audit_job_id": CHAIN_PRED_AUDIT_JOB,
        "audit_branch_run_id": AUDIT_BRANCH_RUN,
        "audit_branch_audit_job_id": AUDIT_BRANCH_AUDIT_JOB,
        "H1_resumed_run_failure_class": (
            f"Run {RESUMED}'s PRODUCER leg FAILED at team job {RESUMED_TEAM_JOB} step 6 "
            "'Run lane cycle' with exit code 1 after 902 s (2026-12-18T20:51:41Z -> "
            "2026-12-18T21:06:43Z); the deliverable WAS complete before the failure "
            "(freeze 17e9ff19 20:56:34Z, deliverable 2cb9dd1a 21:06:15Z, report "
            "finalization 65980df3 21:06:26Z); steps 7 'Validate active MVP producer "
            "state' and 9 'Enforce lane write scope' were SKIPPED, step 8 succeeded, "
            "step 10 'Persist team snapshot' succeeded by pushing the COMPLETED tree "
            f"{SNAP_HEAD[:8]}; audit job {RESUMED_AUDIT_JOB} and integrate job were "
            f"SKIPPED; resilience job {RESUMED_RESILIENCE_JOB} succeeded and dispatched "
            f"THIS run with resume_from_run_id={RESUMED}; no verdict, no gate, no "
            "promotion. The annotations API returns THREE annotations for this job, "
            "including two wrapper LEX_* annotations (LEX_MODEL_AUTH_FAILURE on "
            "opencode/deepseek-v4.1-flash-free, then LEX_MODEL_ROTATE to "
            "opencode/mimo-v2.6-flash-free pool_size=4), so the wrapper-level mechanism "
            "is PARTIALLY OBSERVED rather than wholly inferred."),
        "H2_snapshot_carries_complete_resumed_run_pack": (
            f"The persisted snapshot head {SNAP_HEAD} carries the complete in-lane pack "
            f"of the resumed run {PACK_AUTHOR_RUN} itself: git diff --name-only "
            f"{SNAP_BASE} {SNAP_HEAD} = {len(files)} paths across {len(commits)} commits "
            "(17e9ff19 freeze-first, 2cb9dd1a deliverable, 65980df3 report finalization), "
            "all in the lane namespace and 0 in the auditor namespace; the origin team "
            f"ref cycle/core/evaluation/{RESUMED}/team equals {SNAP_HEAD}; the local "
            "checkout differs from that ref by 0 paths. This run resumes and verifies "
            "that pack, never restarts from scratch."),
        "H3_lane_deliverable_state": (
            "The v68 ordered work items (1)-(5) are present and verifiable in the "
            "snapshot and need verification only: item (1) note + companion byte-exact, "
            "item (2) precondition gate NOT_YET_DISCRIMINATING (P1/P2/P3 recomputed "
            "against the current accepted product mount; no re-measure unless all three "
            "hold), item (3) standing falsification record untouched, item (4) "
            "report-only, item (5) no re-derivation of closed work."),
        "H4_chain_loop_mechanism": (
            "The producer-resume loop continues across BOTH resilience condition "
            "branches: audit failure of "
            f"{AUDIT_BRANCH_RUN} (step 5 'Independent audit', 16 s, job "
            f"{AUDIT_BRANCH_AUDIT_JOB}) -> producer resume {CHAIN_PRED} "
            f"(step 6, 16 s, job {CHAIN_PRED_TEAM_JOB}) -> producer resume {RESUMED} "
            f"(step 6, 902 s, work complete, job {RESUMED_TEAM_JOB}) -> producer "
            f"resume {RUN} (this run). Workflow "
            ".github/workflows/core-lane.yml at dispatch sha 2233af46 line 375 treats "
            "AUDIT_RESULT == failure OR TEAM_RESULT != success as recovery triggers and "
            "lines 382-385 dispatch resume_from_run_id=$GITHUB_RUN_ID whenever the "
            "producer snapshot exists, so a failed agent leg re-dispatches a PRODUCER "
            "resume instead of re-running only the audit. This is control-plane scope "
            "(.github/**), recorded, never edited by this lane."),
        "H5_wrapper_auth_rotation_and_unsigned_rc_path": (
            "The wrapper .github/scripts/run-ox-with-retry.sh at the same dispatch sha "
            "explains a LATE step-6 failure after completed work: AUTH_RE (line 33) is "
            "matched against the ENTIRE accumulated agent log, so any non-zero child "
            "exit whose log merely contains an auth-shaped string (e.g. 'HTTP 403', "
            "'unauthorized', 'forbidden' - text this lane's own committed reports and "
            "REST captures contain verbatim) triggers LEX_MODEL_AUTH_FAILURE + quarantine "
            "+ rotation (lines 228-230); a subsequent child exit that matches neither "
            "AUTH_RE nor NETWORK_RE is reported as 'failed without transient/auth "
            "signature' and exits with the raw rc immediately (lines 248-250) with no "
            "retry; and because workflow steps 7 (line 167) and 9 (line 198) are gated "
            "on the default success() condition while only steps 8 and 10 are "
            "if: always(), a late rc=1 skips the workflow's own state validation and "
            "write-scope enforcement and blocks the audit job (line 241). The exact "
            "opencode child reason stays INFERRED because job-log bodies are HTTP 403."),
        "pins_frozen_before_execution": pins,
        "success_rules": {
            "snapshot": "every pack file byte-exact vs its git blob and this manifest; "
                        "every pin matches; state twin byte-identical; origin team ref == "
                        "snapshot head",
            "diagnosis": "failure class must cite job-record step ids, timestamps and the "
                         "annotations actually returned by the REST API; any mechanism not "
                         "observable in public records is labelled INFERRED",
            "deliverable": "items (1)-(5) each carry a machine-readable verdict; no frozen "
                           "bar, rubric, threshold or verdict contract is touched",
            "state": "additive-only update: 0 existing keys modified, 0 removed, every new "
                     "evidence_ref resolves",
        },
        "falsifiers": {
            "H1": f"a success conclusion on team job {RESUMED_TEAM_JOB} step 6 or on step "
                  "7/9, a non-skipped audit job, or an annotation set that does not "
                  "contain the two wrapper LEX_* events",
            "H2": "a carried pack of not 48 paths, any carried path outside the lane "
                  "namespace, an origin team ref != snapshot head, or a nonzero local "
                  "delta against that ref",
            "H3": "a missing item-(1) note/companion, a moved item-(3) record, or an "
                  "executed conditional re-measure",
            "H4": "a different failure step/class in the chain, or a resilience dispatch "
                  "that re-runs the audit instead of resuming the producer",
            "H5": "a wrapper that retries an unsigned rc, a step-7/9 gate that runs after "
                  "a failed step 6, or an AUTH_RE that is scoped to the child's own "
                  "stderr rather than the whole log",
        },
        "explicitly_not_executed": [
            "falsifier re-run", "D2 path-scope probe", "universal-174k benchmark",
            "conditional item-(2) re-measure", "any frozen-bar or rubric edit",
            "any write under reports/audit/** or results/audit/**",
            "any edit under .github/**"],
        "claim_ceiling": "operational-resume verification, diagnosis and bookkeeping only",
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json").write_text(
        json.dumps(hyp, indent=2, sort_keys=True) + "\n")

    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "frozen_at_utc": NOW,
        "statement": "Committed BEFORE any claim-bearing execution for this run.",
        "hypothesis_file": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        "rest_captures": len(captures),
        "rest_capture_statuses": sorted({c["http_status"] for c in captures}),
        "rest_capture_manifest": f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        "snapshot_manifest": f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
        "snapshot_manifest_files": len(files),
        "pack_of_record": (
            f"complete pack of run {PACK_AUTHOR_RUN} carried by snapshot {SNAP_HEAD} "
            f"({len(files)} paths over {SNAP_BASE}..{SNAP_HEAD}, {len(commits)} commits)"),
        "resumed_run_own_pack_files": len(pack_paths),
        "snapshot_local_vs_origin_team_ref_files": len(own_paths),
        "pack_carried_by_snapshot_files": len(files),
        "pack_author_run_id": PACK_AUTHOR_RUN,
        "no_claiming_execution_yet": True,
        "quota_wait": quota,
        "controls": {
            "workflow_wrapper_byte_identical_across_dispatch_shas":
                wf_doc["byte_identical_across_dispatch_shas"],
            "job_log_endpoint_http_403":
                any(c["file"].endswith("_403.json") and c["http_status"] == 403
                    for c in captures),
            "rate_limited_rest_captures":
                sum(1 for c in captures
                    if c.get("source") is None and c["http_status"] == 403
                    and b"API rate limit exceeded" in (CAP / c["file"]).read_bytes()),
        },
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").write_text(
        json.dumps(freeze, indent=2, sort_keys=True) + "\n")

    print(json.dumps({"phase": "freeze", "captures": len(captures),
                      "manifest_files": len(files), "pack_commits": len(commits),
                      "local_vs_origin_delta": len(own_paths),
                      "pins": len(pins),
                      "http": freeze["rest_capture_statuses"],
                      "token_hits": token_hits,
                      "quota_wait": quota,
                      "rate_limited": freeze["controls"][
                          "rate_limited_rest_captures"],
                      "wf_identical": freeze["controls"][
                          "workflow_wrapper_byte_identical_across_dispatch_shas"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
