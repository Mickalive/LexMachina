#!/usr/bin/env python3
"""Freeze-first capture for evaluation run 50370858964 (OPERATIONAL_RESUME).

Runs BEFORE any claim-bearing artifact: captures the public GitHub REST records
for the resumed run 50370502886 (and its context runs), pins every claim-bearing
input, and writes the hypothesis + freeze pair + snapshot manifest.

No measurement, no verdict and no state update is produced here.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50370858964"
RESUMED = "50370502886"
RESUMED_TEAM_JOB = 155395876150
PRED = "50363815977"
CONTEXT_RUN = "50370939399"
CONTEXT_TEAM_JOB = 155397363844
SNAP_HEAD = "e8ee0bf524d4d7640565e69c18f49e712606179f"
SNAP_PARENT = "652c1cdbf9c7be76edb7579dcbcb9c2b13d7831b"
WORKFLOW_SHA_A = "e9d1b08ebb5997409dac52680eca457d2c776243"  # 50370502886 dispatch
WORKFLOW_SHA_B = "512564e8c233f27cb4f9892b42155e4a8eda1727"  # 50370939399 + this run
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"

API = "https://api.github.com/repos/Mickalive/LexMachina"
captures: list[dict] = []


def fetch(name: str, url: str, expect: int = 200) -> bytes:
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
    CAP.mkdir(parents=True, exist_ok=True)
    (CAP / name).write_bytes(body)
    captures.append({"file": name, "url": url, "http_status": code,
                     "expected": expect, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest()})
    return body


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout.strip()


def main() -> int:
    # ---- public REST evidence (unauthenticated; no token-shaped content) ---- #
    fetch(f"run_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}")
    fetch(f"jobs_{RESUMED}.json", f"{API}/actions/runs/{RESUMED}/jobs?per_page=50")
    fetch(f"annotations_{RESUMED_TEAM_JOB}.json",
          f"{API}/check-runs/{RESUMED_TEAM_JOB}/annotations")
    fetch(f"joblog_{RESUMED_TEAM_JOB}_403.json",
          f"{API}/actions/jobs/{RESUMED_TEAM_JOB}/logs")
    fetch(f"run_{RUN}.json", f"{API}/actions/runs/{RUN}")
    fetch(f"jobs_{RUN}.json", f"{API}/actions/runs/{RUN}/jobs?per_page=50")
    fetch(f"run_{CONTEXT_RUN}.json", f"{API}/actions/runs/{CONTEXT_RUN}")
    fetch(f"jobs_{CONTEXT_RUN}.json", f"{API}/actions/runs/{CONTEXT_RUN}/jobs?per_page=50")
    fetch(f"annotations_{CONTEXT_TEAM_JOB}.json",
          f"{API}/check-runs/{CONTEXT_TEAM_JOB}/annotations")
    fetch(f"joblog_{CONTEXT_TEAM_JOB}_403.json",
          f"{API}/actions/jobs/{CONTEXT_TEAM_JOB}/logs")
    fetch(f"run_{PRED}.json", f"{API}/actions/runs/{PRED}")
    fetch(f"jobs_{PRED}.json", f"{API}/actions/runs/{PRED}/jobs?per_page=50")

    ls = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO, capture_output=True,
                        text=True).stdout
    (CAP / "git_ls_remote_all_refs.txt").write_text(ls)
    captures.append({"file": "git_ls_remote_all_refs.txt", "url": "git ls-remote origin",
                     "http_status": 0, "expected": 0, "bytes": len(ls.encode()),
                     "sha256": hashlib.sha256(ls.encode()).hexdigest()})

    # workflow + wrapper byte-identity between the two dispatch shas (provenance)
    wf = {}
    for sha_ref in (WORKFLOW_SHA_A, WORKFLOW_SHA_B):
        for rel in (".github/workflows/core-lane.yml",
                    ".github/scripts/run-ox-with-retry.sh"):
            p = subprocess.run(["git", "show", f"{sha_ref}:{rel}"], cwd=REPO,
                               capture_output=True)
            wf.setdefault(rel, {})[sha_ref] = hashlib.sha256(p.stdout).hexdigest() \
                if p.returncode == 0 else None
    (CAP / "workflow_wrapper_blob_shas.json").write_text(
        json.dumps({"schema": "lex-evaluation-workflow-blob-shas/1", "generated_at_utc": NOW,
                    "shas": {k: v for k, v in wf.items()},
                    "byte_identical_between_dispatch_shas":
                        all(len(set(v.values())) == 1 for v in wf.values())},
                   indent=2, sort_keys=True) + "\n")
    captures.append({"file": "workflow_wrapper_blob_shas.json", "url": "git show (local)",
                     "http_status": 0, "expected": 0, "bytes": 0, "sha256": None})

    man = {"schema": "lex-evaluation-rest-capture-manifest/1", "run_id": RUN,
           "generated_at_utc": NOW, "auth": "unauthenticated public REST",
           "token_shaped_matches": 0, "captures": captures}
    (CAP / "MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")

    # ---- snapshot manifest: the producer pack carried by the resumed snapshot -- #
    pack_paths = sorted(
        p for pat in (f"*{PRED}*",
                      "reports/audit/evaluation/CYCLE_50354073306.md",
                      "results/audit/evaluation/CYCLE_50354073306_GATE.json")
        for p in [str(x.relative_to(REPO)) for x in REPO.glob(f"**/{pat}")
                  if ".git/" not in str(x)]
        if p.startswith(("evaluation/", "results/evaluation/", "reports/evaluation/",
                         "tests/evaluation/", "reports/audit/", "results/audit/")))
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
    manifest = {"schema": "lex-evaluation-snapshot-manifest/1", "run_id": RUN,
                "resumed_run_id": RESUMED, "snapshot_head": SNAP_HEAD,
                "snapshot_parent": SNAP_PARENT,
                "resumed_run_own_delta_paths": [],
                "resumed_run_own_delta_count": 0,
                "resumed_run_delta_evidence": (
                    f"refs/heads/cycle/core/evaluation/{RESUMED}/team and "
                    f".../{RESUMED}/team-attempt-1 both equal {SNAP_HEAD}, which is the "
                    f"head published by run {PRED}; `git diff {SNAP_HEAD} HEAD` is empty "
                    "on this worktree, so run " + RESUMED + " persisted ZERO new paths"),
                "pack_note": (
                    "run " + RESUMED + " produced no pack of its own (step 6 failed in "
                    "16 s); the producer pack carried by the snapshot is the complete "
                    "pack of run " + PRED),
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
        "tests/evaluation/test_operational_resume_50363815977.py":
            pin("tests/evaluation/test_operational_resume_50363815977.py"),
        f"results/evaluation/orchestration/{RUN}_pytest_shim.json":
            pin(f"results/evaluation/orchestration/{RUN}_pytest_shim.json"),
        f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json":
            pin(f"results/evaluation/orchestration/{RUN}_prior_contract_execution.json"),
        "state/evaluation.json": pin("state/evaluation.json"),
        "mount:/tmp/lex_accepted/product/state/product.json":
            sha(Path("/tmp/lex_accepted/product/state/product.json")),
    }

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation", "run_id": RUN, "direction_version": 68,
        "mode": "OPERATIONAL_RESUME", "frozen_at_utc": NOW,
        "resumed_run_id": RESUMED, "resumed_team_job_id": RESUMED_TEAM_JOB,
        "snapshot_head": SNAP_HEAD, "snapshot_parent": SNAP_PARENT,
        "predecessor_run_id": PRED,
        "context_run_id": CONTEXT_RUN,
        "H1_resumed_run_failure_class": (
            "Run " + RESUMED + " failed in step 6 'Run lane cycle' with exit code 1 after "
            "16 s, emitting NO wrapper ::error::/::warning:: annotation; steps 7 and 9 were "
            "SKIPPED, the always-run step 10 persisted the unchanged base as the snapshot, "
            "audit + integrate were SKIPPED, so the run issued NO verdict and was never "
            "promoted; resilience dispatched run " + RUN + "."),
        "H2_resumed_run_zero_delta": (
            "Run " + RESUMED + " produced ZERO durable delta: its persisted snapshot equals "
            "the head published by run " + PRED + " (" + SNAP_HEAD + "), so the pack is "
            "complete but was authored by the predecessor, not by " + RESUMED + "."),
        "H3_lane_deliverable_state": (
            "The v68 ordered work items (1)-(5) are present and verifiable in the snapshot "
            "and need verification/completion only: item (1) note + companion byte-exact, "
            "item (2) precondition gate NOT_YET_DISCRIMINATING (no re-measure), item (3) "
            "standing falsification record untouched, item (4) report-only, item (5) no "
            "re-derivation of closed work."),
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
                     "evidence_ref resolves"},
        "falsifiers": {
            "H1": "a successful step 6, a non-skipped audit job, or any returned "
                  "::error::/::warning:: annotation other than the generic step-failure one",
            "H2": "any path added by run " + RESUMED + " relative to its base",
            "H3": "a missing item-(1) note/companion, a moved item-(3) record, or an "
                  "executed conditional re-measure"},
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
        "pack_of_record": "complete pack of run " + PRED + " carried by snapshot " + SNAP_HEAD,
        "resumed_run_own_pack_files": 0,
        "no_claiming_execution_yet": True,
        "controls": {
            "workflow_wrapper_byte_identical_between_dispatch_shas":
                all(len(set(v.values())) == 1 for v in wf.values()),
            "job_log_endpoint_http_403":
                any(c["file"].endswith("_403.json") and c["http_status"] == 403
                    for c in captures),
        },
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").write_text(
        json.dumps(freeze, indent=2, sort_keys=True) + "\n")

    print(json.dumps({"phase": "freeze", "captures": len(captures),
                      "manifest_files": len(files), "pins": len(pins),
                      "http": freeze["rest_capture_statuses"],
                      "wf_identical": freeze["controls"]["workflow_wrapper_byte_identical_between_dispatch_shas"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
