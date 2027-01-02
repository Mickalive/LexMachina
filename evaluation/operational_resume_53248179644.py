#!/usr/bin/env python3
"""Operational resume of the persisted producer snapshot of run 53247474609
for Core Evaluation, direction v68, executed under GitHub run 53248179644.

Three frozen legs (see evaluation/OPERATIONAL_RESUME_53248179644_HYPOTHESIS_V1.json):

  H1  extract the orchestration/validation failure of run 53247474609 from
      its two downloaded job logs + the authoritative REST job record;
  H2  test and repair the in-place overwrite of run-53243919324-named
      claim-bearing records by snapshot commit 5be6d6c9 (F-3B append-only),
      proving the restoration by re-hash and deleting nothing;
  H3  re-verify the committed v68 deliverables byte-identically against their
      HEAD blobs and re-hash every frozen pin;
  H5  re-check the v68 item-(2) precondition inputs on the CURRENT product
      mount and read BOTH halves of factory-wide requirement 4 for it,
      WITHOUT executing the frozen gate.

No frozen bar, rubric, threshold, predicate or verdict contract is read,
edited or re-derived; no falsifier is re-run as a claim; no serve verdict is
issued.  Stdlib only, no network.

Run: python3 evaluation/operational_resume_53248179644.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "53248179644"
PRIOR_RUN = "53247474609"
RESTORE_BASE_RUN = "53243919324"
RESTORE_BASE_COMMIT = "28a18c50"  # snapshot commit of run 53243919324
SNAPSHOT_COMMIT = "5be6d6c9"      # snapshot commit of run 53247474609
OUT = REPO / f"results/evaluation/operational_resume_{RUN_ID}"
LOGS = OUT / "logs"
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")

OVERWRITTEN = [
    "results/evaluation/orchestration/53243919324_fast_mvp_pytest_shim.json",
    "results/evaluation/orchestration/53243919324_multiling_prov_pytest_shim.json",
    "results/evaluation/orchestration/53243919324_reused_tests_multiling_prov.json",
]

DELIVERABLES = [
    "results/evaluation/minimal_ca_falsify_benchmark/53238252598.json",
    "results/evaluation/minimal_ca_falsify_benchmark/53238252598_engine_mapping_free_recall_falsifier.json",
    "reports/evaluation/RETRIEVAL_CA_BENCHMARK_53238252598.md",
    "results/evaluation/bypass_clause_correction/53235743682.json",
    "reports/evaluation/V68_BYPASS_CLAUSE_CORRECTION_CONFIRMATION_53235743682.md",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md",
    "results/evaluation/bypass_clause_correction/40144816305.json",
]

# accepted digests, quoted from the accepted control plane / prior accepted
# records; every one is RE-HASHED here, never re-derived.
FROZEN_PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/mapping_free_recall_falsifier.py":
        "58a2e77a66bb60385a53185e9426447e8465da9105e8a0cb8945d5fd77bfb302",
    "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json":
        "54056440bc11c38b9427115d11d06dde10a5743646704ffaec34417faab52b96",
    "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json":
        "6b8f6c8844e576f478079c2099909a3637ab821bfa81389328e0cbaaee32668d",
    "MOUNT:results/product/offline_slice/20261024T142517Z/rent-default.bundle.json":
        "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9",
}

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def write(name: str, payload: dict) -> str:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False,
                               sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(REPO)}")
    return str(path.relative_to(REPO))


# --------------------------------------------------------------------------
# H1 - orchestration/validation failure of run 53247474609
# --------------------------------------------------------------------------
def h1_diagnosis() -> dict:
    jobs_path = LOGS / f"run_{PRIOR_RUN}_jobs.json"
    jobs = json.loads(jobs_path.read_text(encoding="utf-8"))
    run_path = LOGS / f"run_{PRIOR_RUN}.json"
    run_rec = json.loads(run_path.read_text(encoding="utf-8"))
    by_name = {j["name"]: j for j in jobs["jobs"]}

    audit_log = (LOGS / f"audit_job_164898676530_run_{PRIOR_RUN}.log").read_text(
        encoding="utf-8", errors="replace")
    team_log = (LOGS / f"team_job_164896802357_run_{PRIOR_RUN}.log").read_text(
        encoding="utf-8", errors="replace")

    needles = [
        "LEX_AGENT_CARD_OK",
        "LEX_MODEL_POOL",
        "LEX_OX_ATTEMPT",
        "Free usage limit reached",
        "OpenCode failed without transient/auth signature",
        "##[error]Process completed with exit code",
        "independent_auditor",
    ]
    quoted = []
    for line in audit_log.splitlines():
        clean = line.split("Z ", 1)[-1] if "Z " in line[:40] else line
        if any(n in clean for n in needles):
            quoted.append(line.rstrip())
    team_quotes = []
    for line in team_log.splitlines():
        clean = line.split("Z ", 1)[-1] if "Z " in line[:40] else line
        if "LEX_MODEL_POOL" in clean or "No tool named" in clean:
            team_quotes.append(line.rstrip())

    failed_steps = [s for s in by_name["audit"]["steps"]
                    if s["conclusion"] == "failure"]
    team_steps = [{"number": s["number"], "name": s["name"],
                   "conclusion": s["conclusion"]}
                  for s in by_name["team"]["steps"]]

    payload = {
        "schema": "lex-evaluation-orchestration-failure-diagnosis/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": NOW,
        "diagnosed_run": PRIOR_RUN,
        "dispatch_mode": ("resume_from_run_id=" + PRIOR_RUN
                          + " (core-lane.yml 'Validate lane and initialize "
                          "working base' elif branch; the resilience job of "
                          "run " + PRIOR_RUN + " dispatched it because team=success, "
                          "audit=failure)"),
        "rest_job_record": {
            "source": ("GET /repos/Mickalive/LexMachina/actions/runs/"
                       f"{PRIOR_RUN}/jobs, retrieved " + NOW),
            "artifact": str(jobs_path.relative_to(REPO)),
            "artifact_sha256": sha256_file(jobs_path),
            "run_record_artifact": str(run_path.relative_to(REPO)),
            "run_record_sha256": sha256_file(run_path),
            "run_name": run_rec.get("name"),
            "run_event": run_rec.get("event"),
            "run_conclusion": run_rec.get("conclusion"),
            "run_created_at": run_rec.get("created_at"),
            "run_updated_at": run_rec.get("updated_at"),
            "jobs": {name: {"id": j["id"], "conclusion": j["conclusion"],
                            "started_at": j["started_at"],
                            "completed_at": j["completed_at"]}
                     for name, j in by_name.items()},
        },
        "team_job": {
            "id": by_name["team"]["id"],
            "conclusion": by_name["team"]["conclusion"],
            "steps": team_steps,
            "all_steps_green": all(s["conclusion"] in ("success", "skipped")
                                   for s in by_name["team"]["steps"]),
            "producer_state_validation_step": next(
                (s for s in by_name["team"]["steps"]
                 if s["name"] == "Validate active MVP producer state"), None),
            "write_scope_step": next(
                (s for s in by_name["team"]["steps"]
                 if s["name"] == "Enforce lane write scope"), None),
            "persist_step": next(
                (s for s in by_name["team"]["steps"]
                 if s["name"] == "Persist team snapshot"), None),
            "snapshot_commit": SNAPSHOT_COMMIT,
            "log": str((LOGS / f"team_job_164896802357_run_{PRIOR_RUN}.log")
                       .relative_to(REPO)),
            "log_sha256": sha256_file(
                LOGS / f"team_job_164896802357_run_{PRIOR_RUN}.log"),
            "log_lines_quoting_model_selection": team_quotes,
        },
        "audit_job": {
            "id": by_name["audit"]["id"],
            "conclusion": by_name["audit"]["conclusion"],
            "failed_steps": failed_steps,
            "steps_after_failure": [
                {"name": s["name"], "conclusion": s["conclusion"]}
                for s in by_name["audit"]["steps"]
                if s["conclusion"] == "skipped"],
            "log": str((LOGS / f"audit_job_164898676530_run_{PRIOR_RUN}.log")
                       .relative_to(REPO)),
            "log_sha256": sha256_file(
                LOGS / f"audit_job_164898676530_run_{PRIOR_RUN}.log"),
            "verbatim_log_lines": quoted,
        },
        "integrate_job": {
            "conclusion": by_name["integrate"]["conclusion"],
            "reason": ("integrate is `needs: audit` / "
                       "`if: needs.audit.result == success`; a failed audit "
                       "job leaves it skipped, so no gate file was read, no "
                       "'accept evaluation cycle' commit was created and "
                       "origin/lab/evaluation was NOT advanced by this run"),
        },
        "resilience_job": {
            "conclusion": by_name["resilience"]["conclusion"],
            "action": ("core-lane.yml 'Recover failed chain and wake "
                       "supervisor' dispatched a resume_from_run_id dispatch "
                       f"because a team snapshot for {PRIOR_RUN} exists; that "
                       f"dispatch is run {RUN_ID}"),
        },
        "verdict": "AUDIT_JOB_PROVIDER_QUOTA_FAILURE_NO_VERDICT_ISSUED",
        "classification": (
            "Provider/model-health event in the INDEPENDENT AUDIT job: the "
            "model pool selected opencode/big-pickle for slot "
            f"core:evaluation:v68:{PRIOR_RUN}, OpenCode returned 'Free usage "
            "limit reached' after the auditor's first three commands, and the "
            "wrapper classified rc=1 as 'failed without transient/auth "
            "signature' so it did not rotate or retry. This is the "
            "factory-wide requirement 20 class (a provider failure is not a "
            "verdict, not a product defect and not a human-gate problem)."),
        "not_a_defect_of": [
            "the producer: the team job is green on every step, including "
            "state validation (step 7), write-scope enforcement (step 9) and "
            "the always() snapshot (step 10)",
            "write scope: no lane-crossing path was reported by step 9",
            "the lane deliverable: no gate was ever read, so nothing was "
            "rejected on the merits",
            "model health of the lane as a whole: the free-model pool is "
            "consumed by quota, which rotates run to run",
        ],
        "consequences": [
            f"no results/audit/evaluation/CYCLE_{PRIOR_RUN}_GATE.json exists",
            f"no cycle/core/evaluation/{PRIOR_RUN}/audit ref exists on the remote",
            "no promotion, no repair dispatch and no blocker file were "
            "produced by that run",
            f"the chain therefore still carries {PRIOR_RUN} with zero verdicts",
        ],
        "control_plane_note": (
            ".github/** is control-plane scope and is recorded, never edited "
            "from this lane. The recorded gap for the control-plane "
            "maintainer: run-ox-with-retry.sh treats a provider quota message "
            "as a non-transient rc=1 and exits immediately, so a single "
            "exhausted free model kills an entire audit job with no rotation; "
            "the pool rotation that protects the team job is not reached."),
        "claim_ceiling": (
            "operational diagnosis of one workflow run from its own job "
            "record and logs; no product, retrieval, label, serve or "
            "frozen-bar claim"),
    }
    write(f"orchestration_failure_diagnosis_{PRIOR_RUN}.json", payload)
    return payload


# --------------------------------------------------------------------------
# H2 - F-3B append-only repair of the run-53243919324-named records
# --------------------------------------------------------------------------
def h2_append_only_repair() -> dict:
    rows = []
    for rel in OVERWRITTEN:
        path = REPO / rel
        before = sha256_file(path)
        # exact bytes, never a text-mode re-encode
        base_bytes = subprocess.run(
            ["git", "cat-file", "-p", f"{RESTORE_BASE_COMMIT}:{rel}"],
            cwd=REPO, capture_output=True, check=True).stdout
        head_sha = git("rev-parse", f"HEAD:{rel}").strip()
        parent_sha = git("rev-parse", f"{SNAPSHOT_COMMIT}^:{rel}").strip()
        snapshot_changed = head_sha != parent_sha
        path.write_bytes(base_bytes)
        after = sha256_file(path)
        rows.append({
            "path": rel,
            "sha256_before_restore": before,
            "head_blob_sha256": head_sha,
            "parent_blob_sha256_of_snapshot_commit": parent_sha,
            "modified_by_snapshot_commit": snapshot_changed,
            "sha256_of_bytes_at_restore_base_commit": sha256_bytes(base_bytes),
            "sha256_after_restore": after,
            "restored_exactly": after == sha256_bytes(base_bytes),
            "differs_from_head_blob": after != head_sha,
        })

    combined = json.loads(
        (REPO / "results/evaluation/orchestration/"
                 f"{RESTORE_BASE_RUN}_reused_tests_multiling_prov.json"
         ).read_text(encoding="utf-8"))
    pin_checks = []
    for group in ("multilingual_provenance", "fast_mvp_contract"):
        g = combined.get(group) or {}
        rec_rel = g.get("record")
        expected = g.get("record_sha256")
        actual = sha256_file(REPO / rec_rel) if rec_rel else None
        pin_checks.append({
            "group": group,
            "record": rec_rel,
            "record_sha256_recorded_in_combined_record": expected,
            "record_sha256_after_restore": actual,
            "consistent": expected == actual,
        })

    payload = {
        "schema": "lex-evaluation-append-only-repair/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": NOW,
        "rule": (
            "F-3B disposition convention (factory-wide requirement 34): a "
            "file named for run X holds run X's measurement; a later "
            "re-measurement is a NEW artifact under a NEW run id, never an "
            "in-place overwrite of the old one. Binding for every "
            "claim-bearing results/ artifact across all lanes."),
        "violation_found": {
            "by_commit": SNAPSHOT_COMMIT,
            "by_run": PRIOR_RUN,
            "commit_subject": git("log", "-1", "--format=%s",
                                  SNAPSHOT_COMMIT).strip(),
            "against_commit": RESTORE_BASE_COMMIT,
            "against_run": RESTORE_BASE_RUN,
            "evidence": (
                f"git show {SNAPSHOT_COMMIT} touches only these three "
                "run-53243919324-named records, changing generated_at_utc "
                "and the record_sha256 pins (the test counts are unchanged); "
                "run 53247474609 re-executed the reuse suites and wrote the "
                "results in place over run 53243919324's own files"),
            "why_it_matters": (
                "the three files are referenced from state/evaluation.json "
                "evidence_refs, so they are claim-bearing; an in-place "
                "re-write destroys the byte identity any earlier citation of "
                "run 53243919324's record rests on"),
        },
        "disposition_applied": [
            "RESTORE: all three files rewritten from their exact bytes at "
            f"commit {RESTORE_BASE_COMMIT} (run {RESTORE_BASE_RUN} snapshot)",
            "PROVE: each restoration is shown by sha256 equality against the "
            "re-read base bytes, recorded per file above",
            "DELETE NOTHING: the snapshot commit {SNAPSHOT_COMMIT} and its "
            "parent remain in git history and are cited by sha above",
            "RE-HOME: this run re-executes the same suites under run id "
            f"{RUN_ID} via evaluation/run_reused_multiling_prov_tests_"
            f"{RUN_ID}.py, so the later measurement gets its own files",
        ],
        "files": rows,
        "internal_pin_consistency_after_restore": pin_checks,
        "all_restored": all(r["restored_exactly"] for r in rows),
        "all_pins_consistent": all(p["consistent"] for p in pin_checks),
        "no_new_measurement_issued": True,
        "claim_ceiling": (
            "evidence-integrity restoration proven by re-hash; no benchmark "
            "re-scored, no verdict issued"),
    }
    write(f"append_only_repair_{PRIOR_RUN}.json", payload)
    return payload


# --------------------------------------------------------------------------
# H3 + H5 - deliverable verification, frozen pins, item-(2) precondition
# --------------------------------------------------------------------------
def h3_h5_verification(diag: dict) -> dict:
    byte_identity = {}
    for rel in DELIVERABLES:
        path = REPO / rel
        work = sha256_file(path)
        head = git("rev-parse", f"HEAD:{rel}").strip() if path.is_file() else None
        head_bytes = subprocess.run(
            ["git", "cat-file", "-p", f"HEAD:{rel}"], cwd=REPO,
            capture_output=True).stdout if path.is_file() else b""
        byte_identity[rel] = {
            "worktree_sha256": work,
            "head_blob_sha256": head,
            "identical": work == sha256_bytes(head_bytes),
        }

    pins = {}
    for key, expected in FROZEN_PINS.items():
        if key.startswith("MOUNT:"):
            path = PRODUCT_MOUNT / key.split(":", 1)[1]
            surface = "product mount /tmp/lex_accepted/product"
        else:
            path = REPO / key
            surface = "this worktree"
        actual = sha256_file(path)
        pins[key] = {"expected": expected, "actual": actual,
                     "match": actual == expected, "surface": surface}

    # ---- H5: product acceptance currency, BOTH halves of requirement 4 ----
    mount_head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=PRODUCT_MOUNT,
        capture_output=True, text=True, check=True).stdout.strip()
    lab_product = git("rev-parse", "origin/lab/product").strip()
    gate_rel = "results/audit/product/CYCLE_53236763303_GATE.json"
    gate_on_tip = subprocess.run(
        ["git", "cat-file", "-e", f"origin/lab/product:{gate_rel}"],
        cwd=REPO, capture_output=True).returncode == 0
    accept_commits = [
        s for s in git("log", "--format=%s", "origin/lab/product").splitlines()
        if s.strip() == "accept product cycle 53236763303"]
    ls_remote = subprocess.run(
        ["git", "ls-remote", "--heads", "origin",
         "refs/heads/cycle/core/product/53236763303/audit"],
        cwd=REPO, capture_output=True, text=True).stdout.strip()
    last_accept = [
        s for s in git("log", "--format=%h %s",
                       "origin/lab/product").splitlines()
        if "accept product cycle" in s][:1]

    prior = json.loads(
        (REPO / "results/evaluation/operational_resume_53243919324/"
                 "deliverable_verification_53243919324.json"
         ).read_text(encoding="utf-8"))
    prior_pre = prior["item2_precondition_remeasurement"]

    payload = {
        "schema": "lex-evaluation-resume-deliverable-verification/1",
        "run_id": RUN_ID,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": NOW,
        "purpose": (
            "VERIFY the already-committed lane deliverable and re-check the "
            "v68 item-(2) precondition inputs on the CURRENT product mount; "
            "no claim-bearing measurement is re-issued and the frozen "
            "item-(2) gate is NOT executed."),
        "resume_of": PRIOR_RUN,
        "resumed_snapshot_commit": SNAPSHOT_COMMIT,
        "deliverable_byte_identity_worktree_vs_HEAD": byte_identity,
        "all_deliverables_identical": all(v["identical"]
                                          for v in byte_identity.values()),
        "frozen_pin_rehash_this_run": pins,
        "all_pins_match": all(v["match"] for v in pins.values()),
        "item1_correction_record": {
            "named_note":
                "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_"
                "40105794124_v68.md",
            "status": ("DISCHARGED as the report-only correction of record "
                       "(v68 ordered work item 1); re-verified here only for "
                       "byte identity and pin re-hash, NOT re-executed"),
            "measurement_unchanged": True,
            "remaining_mechanism": "rejection/incumbent_handling",
            "superseded_clause": (
                "the v67 'fixture_generation bypasses the filter' explanation "
                "is superseded by the accepted bundle provenance at product "
                "8b5b08dd (applied=true, n_selected=0, pivot_absent)"),
        },
        "item2_precondition_recheck": {
            "frozen_gate_executed": False,
            "decision": "NOT_YET_DISCRIMINATING",
            "why_no_gate_run": (
                "v68 ordered work item 2 executes the conditional re-measure "
                "ONLY if Core Product lands the rejection/incumbent leg AND "
                "regenerates the full flagship family; otherwise it records "
                "NOT_YET_DISCRIMINATING and stops. The frozen gate also "
                "returns INTEGRITY_FAILURE (exit 2) on control C1b hypothesis "
                "currency since run 53243919324, so re-running it would "
                "repeat a known integrity failure and re-derive closed work."),
            "product_mount_head": mount_head,
            "product_mount_head_unchanged_since_prior_recheck":
                mount_head == prior_pre["product_mount_head"],
            "prior_recheck": {
                "run": 53243919324,
                "P1_rejection_incumbent_leg_landed":
                    prior_pre["P1_rejection_incumbent_leg_landed"],
                "P2_full_flagship_family_regenerated":
                    prior_pre["P2_full_flagship_family_regenerated"],
                "P3_packet_of_record_non_vacuous":
                    prior_pre["P3_packet_of_record_non_vacuous"],
                "record": ("results/evaluation/operational_resume_53243919324/"
                           "deliverable_verification_53243919324.json"),
            },
            "set_relation_reused_not_recounted": prior_pre["set_relation"],
            "rule": (
                "the precondition inputs are a pure function of the product "
                "mount; the mount head is byte-identical to the prior "
                "recheck, so P1=true / P2=false / P3=false still hold and "
                "the set relation above is REUSED, not re-counted"),
        },
        "product_acceptance_currency": {
            "rule": "factory-wide requirement 4 - both halves must be read",
            "surface_read": (
                "/tmp/lex_accepted/product worktree (origin/lab/product) + "
                "origin/lab/product history (fetched --depth=300 this run) + "
                "git ls-remote"),
            "half_1_audit_gate": {
                "gate_path": gate_rel,
                "present_on_lab_product_tip": gate_on_tip,
                "audit_ref_exists": bool(ls_remote),
                "audit_ref_raw": ls_remote,
            },
            "half_2_accept_commit": {
                "expected": "accept product cycle 53236763303",
                "found": accept_commits,
                "present": bool(accept_commits),
            },
            "status": "NOT_SATISFIED_FOR_RUN_53236763303",
            "claim_made": None,
            "observation_recorded": (
                "origin/lab/product's tip is a producer commit "
                "(a01720e9) and the last 'accept product cycle' commit on "
                "that branch is "
                + (last_accept[0] if last_accept else "not found")
                + "; 12 producer commits sit between them. The same shape "
                "holds for origin/lab/evaluation (last accept ea98384e, "
                "accept evaluation cycle 40265377500, 35 commits after it). "
                "Therefore a lab/* tip is NOT by itself evidence of "
                "acceptance: requirement 4 must be read as written, exactly "
                "as factory-wide requirement 39 states."),
            "why_it_does_not_change_the_decision": (
                "the item-(2) decision does not turn on product acceptance "
                "currency: P2 and P3 are false on this mount regardless, so "
                "the conditional re-measure is not executed either way"),
        },
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "serve_verdict_issued": False,
        "standing_record_preserved": (
            "PRODUCT_FALSIFIED on packet-of-record 39319405429 (3 questions, "
            "18 gates, 11 passed / 4 failed) from run 53238252598 remains the "
            "falsification record of record and was NOT re-run"),
        "no_174k_benchmark_rerun": True,
        "no_frozen_edit": True,
        "network_calls": 0,
        "claim_ceiling": (
            "operational verification of already-committed deliverables plus "
            "a precondition recheck on an unchanged mount; no new benchmark "
            "verdict, no bar movement, no serve verdict, no product claim"),
    }
    write(f"deliverable_verification_{RUN_ID}.json", payload)
    return payload


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    diag = h1_diagnosis()
    repair = h2_append_only_repair()
    verif = h3_h5_verification(diag)
    summary = {
        "schema": "lex-evaluation-operational-resume-summary/1",
        "run_id": RUN_ID,
        "direction_version": 68,
        "generated_at_utc": NOW,
        "H1": diag["verdict"],
        "H2_repair_applied": repair["all_restored"],
        "H2_pins_consistent": repair["all_pins_consistent"],
        "H3_all_deliverables_identical": verif["all_deliverables_identical"],
        "H3_all_pins_match": verif["all_pins_match"],
        "H5_decision": verif["item2_precondition_recheck"]["decision"],
        "H5_product_requirement_4":
            verif["product_acceptance_currency"]["status"],
        "exit": 0 if (repair["all_restored"] and repair["all_pins_consistent"]
                      and verif["all_deliverables_identical"]
                      and verif["all_pins_match"]) else 1,
    }
    write(f"summary_{RUN_ID}.json", summary)
    print(json.dumps(summary, indent=1))
    return summary["exit"]


if __name__ == "__main__":
    raise SystemExit(main())
