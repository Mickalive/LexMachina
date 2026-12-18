#!/usr/bin/env python3
"""Freeze-first capture for evaluation OPERATIONAL_RESUME run 50397468847.

Resumes the persisted producer snapshot of run 50388500859 (team head
0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c, parent 65980df38da13c77f73fb4a5f36351f6172aa74c).

Committed BEFORE any claim-bearing execution: raw public-REST captures of run
50388500859 and its jobs/annotations (plus live re-checks of the predecessor
job annotations), the full ref list, the workflow/wrapper blob shas, the
48-file snapshot manifest and the frozen pins.

No claim-bearing measurement is executed by this script.  Network calls are
recorded verbatim with their HTTP status; a 403 body is stored as-is.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50397468847"
RESUMED = "50388500859"
SNAP_HEAD = "0ea1dd7e6b32ecf0c3648c2e4c3c37b310af0c5c"
SNAP_PARENT = "65980df38da13c77f73fb4a5f36351f6172aa74c"
SNAP_BASE = "1a7723b3478db52729755f5c32abd6abdfdac42c"
DISPATCH_SHA = "2233af46515ed961b65323692dd97ec53dd5882d"
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
ORCH = REPO / "results/evaluation/orchestration"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

API = "https://api.github.com/repos/Mickalive/LexMachina"


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def fetch(url: str, dest: Path) -> dict:
    rec = {"url": url, "file": dest.name, "expected": 200}
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "lex-evaluation-freeze"})
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read()
            status = r.status
    except urllib.error.HTTPError as e:
        body = e.read()
        status = e.code
    except Exception as e:  # network failure recorded as-is
        body = json.dumps({"error": str(e)}).encode()
        status = 0
    dest.write_bytes(body)
    rec.update(http_status=status, bytes=len(body), sha256=sha_bytes(body))
    return rec


def git_out(args: list[str]) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    CAP.mkdir(parents=True, exist_ok=True)
    captures = []

    # --- run 50388500859 own public REST records (observed, not inferred) ---
    captures.append(fetch(f"{API}/actions/runs/{RESUMED}", CAP / f"run_{RESUMED}.json"))
    captures.append(fetch(f"{API}/actions/runs/{RESUMED}/jobs?per_page=50",
                          CAP / f"jobs_{RESUMED}.json"))
    for job_id in ("155459875503", "155490217416", "155490900416"):
        captures.append(fetch(f"{API}/check-runs/{job_id}/annotations",
                              CAP / f"annotations_{job_id}.json"))
    for job_id in ("155459875503", "155490217416"):
        captures.append(fetch(f"{API}/actions/jobs/{job_id}/logs",
                              CAP / f"joblog_{job_id}_403.json"))
    # live re-check of the predecessor annotations claimed by the resumed
    # snapshot's frozen hypothesis H1 (its own capture was a 403 body)
    for job_id in ("155450281982", "155459741712", "155459740724"):
        captures.append(fetch(f"{API}/check-runs/{job_id}/annotations",
                              CAP / f"live_recheck_annotations_{job_id}.json"))

    # --- full ref list (ls-remote) ---
    ls = subprocess.run(["git", "ls-remote", "origin"], cwd=REPO,
                        capture_output=True, text=True, timeout=90).stdout
    (CAP / "git_ls_remote_all_refs.txt").write_text(ls, encoding="utf-8")
    captures.append({"file": "git_ls_remote_all_refs.txt", "url": "git ls-remote origin",
                     "expected": 0, "http_status": 0, "bytes": len(ls.encode()),
                     "sha256": sha_bytes(ls.encode())})

    # --- workflow / wrapper blob shas at the dispatch sha and origin/main ---
    wf = git_out(["show", "origin/main:.github/workflows/core-lane.yml"])
    wr = git_out(["show", "origin/main:.github/scripts/run-ox-with-retry.sh"])
    blob_doc = {
        "schema": "lex-evaluation-workflow-wrapper-blob-shas/1",
        "generated_at_utc": NOW,
        "dispatch_shas": {RESUMED: DISPATCH_SHA},
        "origin_main_sha": git_out(["rev-parse", "origin/main"]).strip(),
        "shas": {
            ".github/workflows/core-lane.yml": sha_bytes(wf.encode()),
            ".github/scripts/run-ox-with-retry.sh": sha_bytes(wr.encode()),
        },
        "matches_dispatch_sha_recorded_in_resumed_snapshot": {
            ".github/workflows/core-lane.yml":
                sha_bytes(wf.encode()) == "2bd0f49f2eb877abf4a8e080f15586168d773b780c3a531bd9bb05995efed1e1",
            ".github/scripts/run-ox-with-retry.sh":
                sha_bytes(wr.encode()) == "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e",
        },
    }
    (CAP / "workflow_wrapper_blob_shas.json").write_text(
        json.dumps(blob_doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    captures.append({"file": "workflow_wrapper_blob_shas.json",
                     "url": "git show origin/main:.github/*", "expected": 0,
                     "http_status": 0,
                     "bytes": len(json.dumps(blob_doc).encode()),
                     "sha256": sha_file(CAP / "workflow_wrapper_blob_shas.json")})

    token_shaped = sum(
        1 for c in captures
        for tok in ("ghp_", "github_pat_", "gho_", "ghs_")
        if tok in (CAP / c["file"]).read_text(encoding="utf-8", errors="ignore")
    )
    manifest = {
        "schema": "lex-evaluation-rest-capture-manifest/1",
        "run_id": RUN,
        "auth": "unauthenticated public REST",
        "generated_at_utc": NOW,
        "captures": captures,
        "token_shaped_matches": token_shaped,
    }
    (CAP / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    # --- 48-file snapshot manifest of the resumed run 50388500859 ---
    src_manifest = ORCH / f"{RESUMED}_snapshot_manifest.json"
    src = json.loads(src_manifest.read_text(encoding="utf-8"))
    files = []
    mismatches = []
    for f in src["files"]:
        p = REPO / f["path"]
        cur = sha_file(p) if p.is_file() else None
        rec = dict(f)
        rec["working_tree_sha256_at_freeze"] = cur
        rec["matches_at_freeze"] = (cur == f["sha256"])
        if not rec["matches_at_freeze"]:
            mismatches.append({"path": f["path"], "manifest_sha256": f["sha256"],
                               "working_tree_sha256": cur})
        files.append(rec)
    out_manifest = {
        "schema": "lex-evaluation-snapshot-manifest/1",
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD,
        "snapshot_parent": SNAP_PARENT,
        "snapshot_base_of_resumed_run": SNAP_BASE,
        "generated_at_utc": NOW,
        "source_manifest": f"results/evaluation/orchestration/{RESUMED}_snapshot_manifest.json",
        "source_manifest_sha256": sha_file(src_manifest),
        "pack_of_record": src.get("pack_of_record"),
        "pack_note": src.get("pack_note"),
        "pack_commits": src.get("pack_commits"),
        "resumed_run_own_pack_files": 0,
        "resumed_run_own_pack_paths": [],
        "n_files": len(files),
        "files_match_manifest_at_freeze": len(files) - len(mismatches),
        "mismatches_at_freeze": mismatches,
        "mismatch_explanation": (
            "state/evaluation.json was recorded in the snapshot manifest at freeze "
            "time (pre-execution sha d5b3fda4...) while the producer of run " + RESUMED +
            " later replaced it in place (working tree sha a2327206...); the twin "
            "evaluation/state/evaluation.json still holds d5b3fda4...."),
        "files": files,
    }
    (ORCH / f"{RUN}_snapshot_manifest.json").write_text(
        json.dumps(out_manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    # --- pins frozen before execution ---
    pins = {
        f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json":
            sha_file(REPO / f"evaluation/OPERATIONAL_RESUME_{RESUMED}_HYPOTHESIS_V1.json"),
        f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json":
            sha_file(REPO / f"evaluation/OPERATIONAL_RESUME_{RESUMED}_FREEZE_V1.json"),
        f"evaluation/operational_resume_{RESUMED}.py":
            sha_file(REPO / f"evaluation/operational_resume_{RESUMED}.py"),
        f"results/evaluation/orchestration/{RESUMED}_snapshot_manifest.json":
            sha_file(src_manifest),
        "evaluation/minimal_ret_ca_benchmark.py":
            sha_file(REPO / "evaluation/minimal_ret_ca_benchmark.py"),
        "state/evaluation.json": sha_file(REPO / "state/evaluation.json"),
        "evaluation/state/evaluation.json": sha_file(REPO / "evaluation/state/evaluation.json"),
        "reports/evaluation/MINIMAL_RET_CA_BENCHMARK_50388500859.md":
            sha_file(REPO / "reports/evaluation/MINIMAL_RET_CA_BENCHMARK_50388500859.md"),
        "results/evaluation/minimal_ret_ca_benchmark/minimal_ret_ca_1797631048.json":
            sha_file(REPO / "results/evaluation/minimal_ret_ca_benchmark/minimal_ret_ca_1797631048.json"),
        "results/evaluation/minimal_ret_ca_benchmark/minimal_ret_ca_1797631100.json":
            sha_file(REPO / "results/evaluation/minimal_ret_ca_benchmark/minimal_ret_ca_1797631100.json"),
        "evaluation/counter_evidence_quality_benchmark.py":
            sha_file(REPO / "evaluation/counter_evidence_quality_benchmark.py"),
        "evaluation/v68_item2_precondition_gate_v2.py":
            sha_file(REPO / "evaluation/v68_item2_precondition_gate_v2.py"),
        "evaluation/frozen_bars/RULES_LABEL.json":
            sha_file(REPO / "evaluation/frozen_bars/RULES_LABEL.json"),
        "evaluation/frozen_bars/RULES_GEOMETRY.json":
            sha_file(REPO / "evaluation/frozen_bars/RULES_GEOMETRY.json"),
        "tests/evaluation/test_minimal_ret_ca_benchmark.py":
            sha_file(REPO / "tests/evaluation/test_minimal_ret_ca_benchmark.py"),
        "tests/evaluation/test_operational_resume_50385748159.py":
            sha_file(REPO / "tests/evaluation/test_operational_resume_50385748159.py"),
        "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
            sha_file(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"),
        "results/evaluation/bypass_clause_correction/40113448025.json":
            sha_file(REPO / "results/evaluation/bypass_clause_correction/40113448025.json"),
        "results/evaluation/counter_authority_falsify_v68/68.json":
            sha_file(REPO / "results/evaluation/counter_authority_falsify_v68/68.json"),
        "mount:/tmp/lex_accepted/product/state/product.json":
            sha_file(Path("/tmp/lex_accepted/product/state/product.json")),
        "mount:/tmp/lex_accepted/product/product/query/counter_evidence_span.py":
            sha_file(Path("/tmp/lex_accepted/product/product/query/counter_evidence_span.py")),
    }
    freeze = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "run_id": RUN,
        "lane": "evaluation",
        "direction_version": 68,
        "resumed_run_id": RESUMED,
        "snapshot_head": SNAP_HEAD,
        "snapshot_parent": SNAP_PARENT,
        "snapshot_base": SNAP_BASE,
        "frozen_at_utc": NOW,
        "hypothesis_file": f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        "no_claiming_execution_yet": True,
        "statement": "Committed BEFORE any claim-bearing execution for this run.",
        "snapshot_manifest": f"results/evaluation/orchestration/{RUN}_snapshot_manifest.json",
        "snapshot_manifest_files": len(files),
        "pack_carried_by_snapshot_files": len(files),
        "resumed_run_own_pack_files": 0,
        "rest_capture_manifest": f"results/evaluation/orchestration/{RUN}_github_api/MANIFEST.json",
        "rest_captures": len(captures),
        "rest_capture_statuses": sorted({c["http_status"] for c in captures}),
        "controls": {
            "job_log_endpoint_http_403_admin": any(
                c["file"].startswith("joblog_") and c["http_status"] == 403
                for c in captures),
            "workflow_wrapper_byte_identical_to_dispatch_sha": all(
                blob_doc["matches_dispatch_sha_recorded_in_resumed_snapshot"].values()),
        },
        "pins_frozen_before_execution": pins,
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json").write_text(
        json.dumps(freeze, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "run_id": RUN,
        "direction_version": 68,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": NOW,
        "resumed_run_id": RESUMED,
        "resumed_snapshot_head": SNAP_HEAD,
        "resumed_snapshot_parent": SNAP_PARENT,
        "resumed_snapshot_base": SNAP_BASE,
        "pack_author_run_id": RESUMED,
        "claim_ceiling": "operational-resume verification, diagnosis and bookkeeping only",
        "explicitly_not_executed": [
            "conditional item-(2) re-measure",
            "standing falsifier re-run",
            "D2 path-scope probe",
            "universal-174k benchmark",
            "any frozen-bar, rubric, threshold or verdict-contract edit",
            "any write under reports/audit/** or results/audit/**",
            "any edit under .github/**",
        ],
        "H1_resumed_run_failure_class": (
            "Run " + RESUMED + "'s PRODUCER leg SUCCEEDED: team job 155459875503 "
            "conclusion=success with steps 1-10 all success (Run lane cycle "
            "21:08:12Z->22:00:02Z = 3110 s; Validate active MVP producer state, "
            "Enforce lane write scope and Persist team snapshot all success; the "
            "team job's 3 wrapper annotations LEX_NETWORK_STALL / "
            "LEX_MODEL_AUTH_FAILURE(mimo-v2.6-flash-free) / "
            "LEX_MODEL_ROTATE(nemotron-3.5-lightning-free) were recovered inside "
            "the run). The AUDIT leg FAILED: audit job 155490217416 "
            "conclusion=failure at step 5 'Independent audit' 22:01:01Z->22:01:17Z "
            "= 16 s with a single generic annotation 'Process completed with exit "
            "code 1.'; steps 6 'Enforce audit scope and read gate' and 7 'Persist "
            "audit snapshot' were skipped; integrate 155490902302 was skipped; "
            "resilience 155490900416 succeeded and dispatched THIS run. Failure "
            "class FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5; the agent-level "
            "mechanism is INFERRED because the job-log endpoint returns HTTP 403 "
            "'Must have admin rights to Repository'."),
        "H2_producer_overwrote_accepted_instrument": (
            "Commit " + SNAP_HEAD[:8] + " replaced the accepted FAST-MVP 2-leg "
            "falsification instrument evaluation/minimal_ret_ca_benchmark.py "
            "(sha256 70f8158c9049df2d03ebcc460b782178967ab9da7a11e48dd1b5b132d9f17167 at "
            "parent " + SNAP_PARENT[:8] + ") IN PLACE with a 336-line quality probe "
            "(sha256 a4119924078ffda752582c17ca4318963309aaa0d82a154a85a4d7cf10aceb64). "
            "The replacement (a) changes the VERDICT_CONTRACT-aligned exit-code "
            "semantics (0 BENCHMARK_VALID_NO_FALSIFICATION / 1 PRODUCT_FALSIFIED / "
            "2 ENVIRONMENT_OR_VACUOUS) to a new 0 QUALITY_BENCHMARK_CLEAN / "
            "1 DEFECTS_DETECTED / 2 ENVIRONMENT_ERROR; (b) RE-TYPES the D1-D4 "
            "defect predicates with different logic instead of importing the "
            "accepted instrument evaluation/counter_evidence_quality_benchmark.py "
            "(sha256 aac86527...) classify_verified_row; (c) reports 66 verified "
            "rows and 105 defects (n_defective > n_verified), D4=57 vs the "
            "accepted 4, and flags the accepted SOUND row bstger_SK.2023.49 as "
            "defective with sound_decision_id=null, contradicting accepted "
            "40105794124; (d) breaks the accepted test "
            "tests/evaluation/test_minimal_ret_ca_benchmark.py (IMPORT_ERROR: "
            "GEOMETRY_INCUMBENT/LABEL_INCUMBENT/_leg_summary/DEFAULT_OUT_DIR no "
            "longer exist). REPAIR: restore the accepted instrument bytes from "
            "parent " + SNAP_PARENT[:8] + " and re-home the replacement to a NEW "
            "run-id-named file; delete nothing."),
        "H3_producer_destructively_overwrote_state": (
            "Commit " + SNAP_HEAD[:8] + " replaced state/evaluation.json (285 keys, "
            "1539 evidence_refs at the accepted twin evaluation/state/evaluation.json "
            "sha256 d5b3fda4...) with a 16-key / 28-ref document (sha256 a2327206...): "
            "269 keys and 1511 refs dropped, including operational_resume_50385748159 "
            "and the accepted_run_id_advance provenance; evidence_refs_count=1541 "
            "contradicts the 28 listed refs; 5 of the 28 refs do not resolve. The "
            "twin was NOT overwritten. Consequence: the previously-green predecessor "
            "contract test (19/0 at run 50385748159) now fails 16/3. REPAIR: restore "
            "state/evaluation.json additively from the twin, re-home the overwritten "
            "bytes, keep both state files byte-identical, add this run's keys only."),
        "H4_frozen_hypothesis_annotation_claim_was_unreproduced_from_committed_capture": (
            "The resumed snapshot's frozen hypothesis H1 asserted that the "
            "annotations API returned THREE annotations for job 155450281982 "
            "including two wrapper LEX_* events; its committed capture "
            "annotations_155450281982.json is a 278-byte HTTP 403 rate-limit body. "
            "A LIVE re-query at this resume returns HTTP 200 with exactly those 3 "
            "annotations (LEX_MODEL_ROTATE mimo-v2.6-flash-free, "
            "LEX_MODEL_AUTH_FAILURE deepseek-v4.1-flash-free, generic exit code 1), "
            "so the claim is TRUE but was NOT reproducible from the committed "
            "snapshot bytes. Publish the live capture and a correction note; never "
            "edit the frozen hypothesis."),
        "H5_lane_deliverable_unchanged": (
            "The v68 ordered work items (1)-(5) remain as carried by the parent "
            "snapshot: item (1) report-only correction-of-record note + companion "
            "byte-exact; item (2) precondition gate recomputed on the current "
            "accepted product mount returns NOT_YET_DISCRIMINATING with no "
            "re-measure executed; item (3) standing falsification record untouched; "
            "item (4) report-only; item (5) no re-derivation of closed work."),
        "falsifiers": {
            "H1": "a team-leg step with conclusion != success, a non-skipped audit step 6/7, or an audit job annotation carrying a wrapper LEX_* event",
            "H2": "the replacement's predicates matching the accepted classify_verified_row, the accepted test passing against the replacement, or the restored bytes not re-hashing to 70f8158c...",
            "H3": "the twin differing from d5b3fda4..., no keys removed by the replacement, or all 28 replacement refs resolving",
            "H4": "the live annotations not matching the frozen claim, or a committed capture already carrying the annotation payload",
            "H5": "any deliverable pin mismatch or a gate verdict other than NOT_YET_DISCRIMINATING",
        },
        "success_rules": {
            "snapshot": "every one of the 48 manifest files verified; the single state mismatch explained by the producer overwrite; twin byte-exact",
            "diagnosis": "cites observed job ids, step numbers, timestamps and annotations; unobservable mechanism labelled INFERRED",
            "repair": "restored instrument re-hashes to 70f8158c...; re-homed files byte-identical; state additive-only with 0 removed / 0 modified keys, all refs resolve, twin byte-identical; predecessor contract test restored to 19/0",
            "deliverable": "items (1)-(5) carry machine-readable verdicts; no frozen bar, rubric, threshold or verdict contract touched; no gate authored",
        },
    }
    (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json").write_text(
        json.dumps(hyp, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({
        "run_id": RUN,
        "captures": len(captures),
        "capture_statuses": sorted({c["http_status"] for c in captures}),
        "manifest_files": len(files),
        "manifest_mismatches": mismatches,
        "token_shaped_matches": token_shaped,
        "pins": len(pins),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
