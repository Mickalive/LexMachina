#!/usr/bin/env python3
"""Freeze-first capture for evaluation run 50385748159 (OPERATIONAL_RESUME).

Runs BEFORE any claim-bearing artifact: captures the public GitHub REST records
for the resumed run 50385483853 (whose persisted producer snapshot this run
resumes) and the immediate chain predecessor 50383815863 (whose complete pack
the zero-delta snapshot carries), pins every claim-bearing input, and writes
the hypothesis + freeze pair + snapshot manifest.

No measurement, no verdict and no state update is produced here.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50385748159"
RESUMED = "50385483853"
RESUMED_TEAM_JOB = 155449376256
RESUMED_AUDIT_JOB = 155450129054
RESUMED_RESILIENCE_JOB = 155450127074
CHAIN_PRED = "50383815863"           # audit failed -> resilience dispatched RESUMED
CHAIN_PRED_TEAM_JOB = 155443470887
CHAIN_PRED_AUDIT_JOB = 155448501400
SNAP_HEAD = "1a7723b3478db52729755f5c32abd6abdfdac42c"
SNAP_PARENT = "2aa635fa23fd30475372cb7e9efd1f26d385272f"
SNAP_BASE = "850def76785ead9f3f63cf21813191fc8932ed25"  # snapshot resumed by CHAIN_PRED
PACK_AUTHOR_RUN = CHAIN_PRED
DISPATCH_SHAS = {
    "50363815977": "0e48649b4cd07b413bc50be71b5392e274ad938a",
    "50370502886": "e9d1b08ebb5997409dac52680eca457d2c776243",
    "50370858964": "512564e8c233f27cb4f9892b42155e4a8eda1727",
    "50383815863": "b316dfbbe3810f6d2efe86c9783bc2e74582e920",
    "50385483853": "b316dfbbe3810f6d2efe86c9783bc2e74582e920",
    "50385748159": "2233af46515ed961b65323692dd97ec53dd5882d",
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
    # ---- public REST evidence (unauthenticated; token-shaped matches counted) ---- #
    fetch(f"run_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}")
    fetch(f"jobs_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}/jobs?per_page=50")
    fetch(f"annotations_{RESUMED_TEAM_JOB}.json",
          f"{API}/check-runs/{RESUMED_TEAM_JOB}/annotations")
    fetch(f"annotations_{RESUMED_AUDIT_JOB}.json",
          f"{API}/check-runs/{RESUMED_AUDIT_JOB}/annotations")
    fetch(f"joblog_{RESUMED_TEAM_JOB}_403.json",
          f"{API}/actions/jobs/{RESUMED_TEAM_JOB}/logs")
    fetch(f"joblog_{RESUMED_AUDIT_JOB}_403.json",
          f"{API}/actions/jobs/{RESUMED_AUDIT_JOB}/logs")
    fetch(f"run_{CHAIN_PRED}.json", f"{API}/actions/runs/{CHAIN_PRED}")
    fetch(f"jobs_{CHAIN_PRED}.json", f"{API}/actions/runs/{CHAIN_PRED}/jobs?per_page=50")
    fetch(f"annotations_{CHAIN_PRED_AUDIT_JOB}.json",
          f"{API}/check-runs/{CHAIN_PRED_AUDIT_JOB}/annotations")
    fetch(f"annotations_{CHAIN_PRED_TEAM_JOB}.json",
          f"{API}/check-runs/{CHAIN_PRED_TEAM_JOB}/annotations")
    fetch(f"joblog_{CHAIN_PRED_AUDIT_JOB}_403.json",
          f"{API}/actions/jobs/{CHAIN_PRED_AUDIT_JOB}/logs")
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
    # zero-delta resumed run: its own base is the snapshot it resumed (CHAIN_PRED head)
    own_diff = subprocess.run(
        ["git", "diff", "--name-only", SNAP_HEAD, f"origin/cycle/core/evaluation/{RESUMED}/team"],
        cwd=REPO, capture_output=True, text=True).stdout
    own_paths = sorted(ln.strip() for ln in own_diff.splitlines() if ln.strip())
    manifest = {"schema": "lex-evaluation-snapshot-manifest/1", "run_id": RUN,
                "resumed_run_id": RESUMED, "snapshot_head": SNAP_HEAD,
                "snapshot_parent": SNAP_PARENT, "snapshot_base_of_resumed_run": SNAP_BASE,
                "pack_author_run_id": PACK_AUTHOR_RUN,
                "resumed_run_own_pack_files": len(own_paths),
                "resumed_run_own_pack_paths": own_paths,
                "pack_of_record": (
                    f"complete pack of run {PACK_AUTHOR_RUN} carried by snapshot {SNAP_HEAD}: "
                    f"git diff --name-only {SNAP_BASE} {SNAP_HEAD} = {len(files)} paths "
                    "(3 commits: freeze-first, deliverable, report finalization)"),
                "pack_note": (
                    f"run {RESUMED} itself produced ZERO paths: its team job "
                    f"{RESUMED_TEAM_JOB} failed at step 6 'Run lane cycle' (rc=1, 16 s) "
                    "before any commit and step 10 persisted the unchanged tree; the "
                    f"snapshot therefore carries the complete pack of predecessor run "
                    f"{PACK_AUTHOR_RUN} unchanged"),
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
        "tests/evaluation/test_operational_resume_50383815863.py":
            pin("tests/evaluation/test_operational_resume_50383815863.py"),
        "reports/evaluation/OPERATIONAL_RESUME_50383815863_AUDIT_READY.md":
            pin("reports/evaluation/OPERATIONAL_RESUME_50383815863_AUDIT_READY.md"),
        "results/evaluation/operational_resume_50383815863/diagnosis_50383815863.json":
            pin("results/evaluation/operational_resume_50383815863/diagnosis_50383815863.json"),
        "results/evaluation/operational_resume_50383815863/snapshot_verification_50383815863.json":
            pin("results/evaluation/operational_resume_50383815863/"
                "snapshot_verification_50383815863.json"),
        "results/evaluation/operational_resume_50383815863/state_update_50383815863.json":
            pin("results/evaluation/operational_resume_50383815863/state_update_50383815863.json"),
        "results/evaluation/v68_item2_precondition_gate/50383815863_recheck.json":
            pin("results/evaluation/v68_item2_precondition_gate/50383815863_recheck.json"),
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
        "H1_resumed_run_failure_class": (
            f"Run {RESUMED}'s PRODUCER leg FAILED at team job {RESUMED_TEAM_JOB} step 6 "
            "'Run lane cycle' with exit code 1 after 16 s (2026-12-18T20:50:13Z -> "
            "2026-12-18T20:50:29Z); steps 7 'Validate active MVP producer state' and 9 "
            "'Enforce lane write scope' were SKIPPED, step 8 'Clean generated junk' "
            "succeeded, step 10 'Persist team snapshot' succeeded by pushing the "
            "UNCHANGED tree (zero-delta snapshot); audit job "
            f"{RESUMED_AUDIT_JOB} and integrate job 155450130030 were SKIPPED; resilience "
            f"job {RESUMED_RESILIENCE_JOB} succeeded and dispatched THIS run with "
            f"resume_from_run_id={RESUMED}; no verdict, no gate, no promotion."),
        "H2_snapshot_carries_complete_predecessor_pack": (
            f"Run {RESUMED} itself produced ZERO paths (step 6 failed before any commit); "
            f"the persisted snapshot head {SNAP_HEAD} carries the complete in-lane pack of "
            f"its predecessor run {PACK_AUTHOR_RUN}: git diff --name-only {SNAP_BASE} "
            f"{SNAP_HEAD} = 55 paths across 3 commits (1ec2b655 freeze-first, 2aa635fa "
            "deliverable, 1a7723b3 report finalization), all in the lane namespace and 0 "
            "in the auditor namespace; snapshot parent is 2aa635fa."),
        "H3_lane_deliverable_state": (
            "The v68 ordered work items (1)-(5) are present and verifiable in the snapshot "
            "and need verification only: item (1) note + companion byte-exact, item (2) "
            "precondition gate NOT_YET_DISCRIMINATING (product rejection/incumbent leg "
            "landed; frozen 15-member family still short; no re-measure), item (3) standing "
            "falsification record untouched, item (4) report-only, item (5) no re-derivation "
            "of closed work."),
        "H4_chain_loop_mechanism": (
            "The same fast non-transient generic agent rc=1 (~16 s, one generic "
            "step-failure annotation, job logs HTTP 403) recurs on BOTH agent legs across "
            "the chain: 50363815977 audit step 5 (16 s) -> 50370502886 producer step 6 "
            "(16 s) -> 50370858964 audit step 5 (16 s) -> 50383815863 team SUCCESS then "
            "audit step 5 (16 s) -> 50385483853 producer step 6 (16 s, zero-delta) -> "
            "50385748159 (this run). Because the resilience job at workflow line 375 "
            "treats AUDIT_RESULT == failure as a recovery trigger and lines 382-385 "
            "dispatch resume_from_run_id=$GITHUB_RUN_ID whenever the producer snapshot "
            "exists, consecutive audit/producer agent failures loop producer resumes "
            "instead of re-auditing. This is control-plane scope (.github/**), recorded, "
            "never edited by this lane."),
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
            "H1": f"a success conclusion on team job {RESUMED_TEAM_JOB} step 6 or step 7/9, "
                  "a non-skipped audit job, or any wrapper ::error::/::warning:: annotation",
            "H2": "a resumed-run own delta of nonzero paths, a carried pack of not 55 paths "
                  "or any carried path outside the lane namespace",
            "H3": "a missing item-(1) note/companion, a moved item-(3) record, or an "
                  "executed conditional re-measure",
            "H4": "a different failure step/class in the chain, or an audit-caused dispatch "
                  "that re-runs the audit instead of resuming the producer",
        },
        "explicitly_not_executed": [
            "falsifier re-run", "D2 path-scope probe", "universal-174k benchmark",
            "conditional item-(2) re-measure", "any frozen-bar or rubric edit",
            "any write under reports/audit/** or results/audit/**"],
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
            f"({len(files)} paths over {SNAP_BASE}..{SNAP_HEAD})"),
        "resumed_run_own_pack_files": len(own_paths),
        "pack_carried_by_snapshot_files": len(files),
        "pack_author_run_id": PACK_AUTHOR_RUN,
        "no_claiming_execution_yet": True,
        "controls": {
            "workflow_wrapper_byte_identical_across_dispatch_shas":
                wf_doc["byte_identical_across_dispatch_shas"],
            "job_log_endpoint_http_403":
                any(c["file"].endswith("_403.json") and c["http_status"] == 403
                    for c in captures),
        },
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").write_text(
        json.dumps(freeze, indent=2, sort_keys=True) + "\n")

    print(json.dumps({"phase": "freeze", "captures": len(captures),
                      "manifest_files": len(files), "own_pack_files": len(own_paths),
                      "pins": len(pins),
                      "http": freeze["rest_capture_statuses"],
                      "token_hits": token_hits,
                      "wf_identical": freeze["controls"][
                          "workflow_wrapper_byte_identical_across_dispatch_shas"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
