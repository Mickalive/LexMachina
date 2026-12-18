#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50239776208.

Resumes the persisted producer snapshot of run 50233797072 (team ref
b0762128917c18916ab68dacffe9de2faa62727f) WITHOUT restarting or overwriting it.

Hypotheses frozen in evaluation/OPERATIONAL_RESUME_50239776208_HYPOTHESIS_V1.json:
  H1  Run 50233797072 failed in its TEAM job (not an audit leg): team job
      154929849215 concluded failure ONLY at step 'Run lane cycle' after the
      2700 s work quantum expired (log lines 'LEX_WORK_QUANTUM_EXPIRED seconds=2700
      pid=2400', 'Agent quantum ended cleanly; workflow must snapshot and resume
      rather than hang.', '##[error]Process completed with exit code 78.').
      'Validate active MVP producer state' and 'Enforce lane write scope' were
      SKIPPED; always-run 'Persist team snapshot' published b0762128 unvalidated
      and un-scope-checked; audit (154949189153) and integrate (154949189963)
      were skipped; resilience (154949188338) succeeded and dispatched this
      resume; no audit ref and no gate file exist for run 50233797072.
  H2  The persisted snapshot verifies from committed bytes: HEAD is the snapshot;
      twins byte-identical; evidence_refs self-consistent with 0 duplicates and
      unresolved refs within the 6/0 baseline; freeze input pins hold; v68
      item-(1) correction note preserved at sha256 b10eeb3a; accepted gate
      40258497460 PASS/safe_to_integrate; posture flags all false; predecessor
      pack (run 50233797072, stored under operational_resume_50229837146/) pins
      match.
  H3  The ONLY open defect the interrupted run left is its own contract suite
      tests/evaluation/test_operational_resume_50233797072.py (committed
      SHIM_FAIL 8/12); its failures are TEST-SIDE key/path/object errors against
      committed bytes.  A test-only repair (all edits recorded before/after,
      prior SHIM_FAIL record preserved unmodified) makes it pass 12/12, and the
      reuse of the committed multilingual/provenance suites stays per-file
      identical to the predecessor record for every suite except the repaired
      one.
  H4  v68 ordered item (2) stays NOT_YET_DISCRIMINATING.  The accepted v1 gate
      instrument is preserved and its result unmodified; its C1 diagnosis
      (stale hypothesis pin vs moving accepted mount) is carried into a NEW
      frozen hypothesis/freeze pair + v2 instrument with the C1 split stated
      BEFORE execution (C1a execution stability / C1b hypothesis currency).
      On mount fe3e1030 v2 yields P1=true, P2=false (server/served deficit 1:
      frozen 4 vs post-repair 3), P3=false (0 scored counter candidates on
      packet-of-record 39319405429) and NOT_YET_DISCRIMINATING with no failed
      controls.  No falsifier, D2 probe, 174k benchmark or synthetic stand-in
      is executed; no frozen edit; no bar movement.

Modes:
  --phase pre    -> verification on freeze-time state (default)
  --phase post   -> re-verification after the sanctioned state update

No benchmark/falsifier/OpenCaseLaw/model-inference call.  The only outbound
touch is a read-only `git ls-remote --heads origin` used to confirm the audit
ref absence.  No frozen edit.  Writes only
results/evaluation/operational_resume_50233797072/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50239776208"
RESUMED = "50233797072"
SNAPSHOT_HEAD = "b0762128917c18916ab68dacffe9de2faa62727f"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
HYP_REL = "evaluation/OPERATIONAL_RESUME_50239776208_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50239776208_FREEZE_V1.json"
CAPTURE_DIR = REPO / f"results/evaluation/orchestration/{RUN_ID}_github_api"
CORRECTION_NOTE = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
CORRECTION_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
ACCEPTED_GATE = "results/audit/evaluation/CYCLE_40258497460_GATE.json"
ACCEPTED_GATE_SHA = "0d63d6d63d4bd34d7c8a535ce438c26f21c4f6481081de0c0d356750027a2964"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
PRODUCT_MOUNT = Path("/tmp/lex_accepted/product")
EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX = "fe3e1030"
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
PRED_DIR_REL = "results/evaluation/operational_resume_50229837146"
PRED_SUMMARY = f"{PRED_DIR_REL}/summary_{RESUMED}.json"
PRED_PRE = f"{PRED_DIR_REL}/verification_{RESUMED}.json"
PRED_POST = f"{PRED_DIR_REL}/verification_{RESUMED}_post_update.json"
PRED_PRE_SHA = "d800e530efb49aa4c7705a721acecaf29df53b4963d0f70f1174990c2fd8af86"
PRED_POST_SHA = "e2c2ed8d6fbe09988d9c13b4d4ea239695a7b0e129b3cff6e63c30bbefec3b9c"
PRED_VERDICT = "SNAPSHOT_50229837146_VERIFIED_AUDIT_READY"
PRED_REPORT = "reports/evaluation/OPERATIONAL_RESUME_50233797072_AUDIT_READY.md"
ITEM2_OUT = f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json"
ITEM2_V1_REEXEC = (f"results/evaluation/v68_item2_precondition_gate/"
                   f"{RUN_ID}_v1_as_written_reexec.json")
ITEM2_V1_ORIGINAL = "results/evaluation/v68_item2_precondition_gate/50233797072.json"
ITEM2_V1_C1_DIAG = "results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json"
LEG_SHA = "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce"
STATE_PIN = "3279d61c30e8831d0dd9f252625c37551094376d249ec36de9d81181e006cc36"
TEST_UNDER_REPAIR = "tests/evaluation/test_operational_resume_50233797072.py"
TEST_SHA_AT_SNAPSHOT = "745dd7bb2b37acef485810f8e94e7ce01f6bb0495e110029846b17e60595e95d"
PRIOR_RECHECK = "results/evaluation/orchestration/50233797072_contract_recheck.json"
PRIOR_RECHECK_SHA = "a39c328d5f7d733971b25429b2192147e68e0ed55436a7503ac65a40501be337"
REPAIR_RECORD = f"results/evaluation/orchestration/{RUN_ID}_contract_repair_record_v2.json"
REPAIR_RECHECK = f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072_v2.json"
DRAFT_REPAIR_RECORD = f"results/evaluation/orchestration/{RUN_ID}_contract_repair_record.json"
DRAFT_REPAIR_RECHECK = f"results/evaluation/orchestration/{RUN_ID}_contract_recheck_50233797072.json"
REUSED_TESTS = f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json"
STATE_UPDATE_RECORD = f"results/evaluation/operational_resume_{RESUMED}/state_update_{RUN_ID}.json"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def git(*args: str, cwd: Path = REPO) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       timeout=60, check=False)
    return (r.stdout or "") + (r.stderr or "")


def exists(rel: str) -> bool:
    return (REPO / rel).exists()


def write(name: str, obj: dict) -> str:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    path = RUN_DIR / name
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return str(path.relative_to(REPO))


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
def h1_orchestration() -> tuple[dict, bool]:
    raw_run = load(CAPTURE_DIR / f"run_{RESUMED}.json")
    run = raw_run.get("workflow_run", raw_run)
    jobs = load(CAPTURE_DIR / f"jobs_{RESUMED}.json").get("jobs", [])
    by = {j["name"]: j for j in jobs}
    team, audit = by.get("team", {}), by.get("audit", {})
    integ, resil = by.get("integrate", {}), by.get("resilience", {})

    def steps(job):
        return {s["name"]: s.get("conclusion") for s in job.get("steps", [])}

    tsteps, asteps = steps(team), steps(audit)
    failed_team = [n for n, c in tsteps.items() if c == "failure"]

    extract_rel = (f"results/evaluation/orchestration/{RUN_ID}_github_api/"
                   f"team_job_{team.get('id')}_run{RESUMED}_signature_extract.json")
    ext = load(REPO / extract_rel) if exists(extract_rel) else {}
    log_meta = ext.get("log") or {}

    def first_line(section: str, needle: str, from_end: bool = False):
        items = ((ext.get("signature_lines") or {}).get(section) or [])
        cand = [x for x in items if needle in (x.get("text") or "")]
        if not cand:
            return None
        x = cand[-1] if from_end else cand[0]
        return {"line_no": x.get("line_no"), "text": x.get("text")}

    quantum = {
        "attempt": first_line("agent_quantum_start", "quantum=2700s"),
        "model_pool_first": first_line("model_pool_lines", "LEX_MODEL_POOL size=4 slot=core:evaluation:v68:50233797072"),
        "warning": first_line("work_quantum_expired",
                              "##[warning]LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400",
                              from_end=True),
        "clean_end": first_line("quantum_ended_warning",
                                "Agent quantum ended cleanly; workflow must snapshot and resume rather than hang.",
                                from_end=True),
        "exit_78": first_line("exit_78", "##[error]Process completed with exit code 78.",
                              from_end=True),
    }

    manifest = load(CAPTURE_DIR / "MANIFEST.json")

    lsremote = git("ls-remote", "--heads", "origin")
    refs_for_resumed = [ln for ln in lsremote.splitlines() if f"/{RESUMED}/" in ln]

    h1 = {
        "run_id": RESUMED,
        "run_name": run.get("name"),
        "run_conclusion": run.get("conclusion"),
        "run_head_sha": run.get("head_sha"),
        "run_created_at": run.get("created_at"),
        "run_updated_at": run.get("updated_at"),
        "team_job": {
            "id": team.get("id"),
            "conclusion": team.get("conclusion"),
            "started_at": team.get("started_at"),
            "completed_at": team.get("completed_at"),
            "failed_steps": failed_team,
            "run_lane_cycle_step_conclusion": tsteps.get("Run lane cycle"),
            "validate_state_step_conclusion": tsteps.get("Validate active MVP producer state"),
            "clean_junk_step_conclusion": tsteps.get("Clean generated junk"),
            "write_scope_step_conclusion": tsteps.get("Enforce lane write scope"),
            "persist_snapshot_step_conclusion": tsteps.get("Persist team snapshot"),
            "all_step_conclusions": tsteps,
        },
        "audit_job": {
            "id": audit.get("id"),
            "conclusion": audit.get("conclusion"),
            "status": audit.get("status"),
            "n_steps": len(audit.get("steps", [])),
        },
        "integrate_job": {"id": integ.get("id"), "conclusion": integ.get("conclusion")},
        "resilience_job": {"id": resil.get("id"), "conclusion": resil.get("conclusion")},
        "no_audit_ref": not any(f"/{RESUMED}/audit" in ln for ln in lsremote.splitlines()),
        "resumed_refs_present": refs_for_resumed,
        "no_gate_file": not exists(f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json"),
        "capture_manifest_sha256": sha256(CAPTURE_DIR / "MANIFEST.json"),
        "capture_limitations": manifest.get("limitations", []),
        "unauthenticated_team_log_probe_http_status":
            ((manifest.get("files") or {}).get(
                "logs_probe_team_job_154929849215_unauth.txt") or {}).get("http_status"),
        "log": {
            "artifact": extract_rel if exists(extract_rel) else None,
            "sha256": sha256(REPO / extract_rel) if exists(extract_rel) else None,
            "source_log_sha256": log_meta.get("sha256"),
            "source_log_bytes": log_meta.get("bytes"),
            "source_log_line_count": log_meta.get("line_count"),
            "full_bytes_committed": log_meta.get("full_bytes_committed"),
            "credential_material_absent": log_meta.get("credential_material_absent"),
            "signature_lines": quantum,
        },
        "diagnosis": "TEAM_JOB_WORK_QUANTUM_EXPIRED_RC78",
        "diagnosis_confidence": "LOG_PROVEN",
        "diagnosis_basis": (
            "GitHub REST run 50233797072 concluded failure with jobs: team "
            "154929849215 conclusion failure (only failing step 'Run lane cycle'; "
            "'Validate active MVP producer state' and 'Enforce lane write scope' "
            "SKIPPED; 'Clean generated junk' and 'Persist team snapshot' success), "
            "audit 154949189153 skipped, integrate 154949189963 skipped, "
            "resilience 154949188338 success. The committed team-job log signature "
            "extract (source log 527609 bytes / 5980 lines, sha256 "
            "1a19d44622e25d0b3a408b82f9e50c8f2e46db2c003b74fa22ab49ef2b2a3062) "
            "quotes LEX_OX_ATTEMPT=1/8 quantum=2700s at 05:39:26Z and, at "
            "06:24:28-30Z after ~2705 s, '##[warning]LEX_WORK_QUANTUM_EXPIRED "
            "seconds=2700 pid=2400', '##[warning]Agent quantum ended cleanly; "
            "workflow must snapshot and resume rather than hang.' and "
            "'##[error]Process completed with exit code 78.'. The wrapper's rc-78 "
            "quantum expiry killed the agent session; the workflow then skipped "
            "producer-state validation and write-scope enforcement, and the "
            "always-run persist step published snapshot b0762128 UNVALIDATED and "
            "UN-SCOPE-CHECKED. Unauthenticated team-log download returns HTTP 403 "
            "(recorded in the manifest); the log was fetched with the workflow "
            "checkout credential in-process only, GitHub's '***' masking intact, "
            "no credential material committed. Provider 'Free usage limit' lines "
            "do occur inside captured nested history in the transcript but the "
            "team session itself did not die of quota: the final exit is rc 78 "
            "work-quantum expiry."
        ),
        "not_audit_verdict": True,
        "not_write_scope_failure": True,
        "not_mvp_state_validation_failure": True,
        "not_zero_delta_repair": True,
        "not_provider_quota_team_death": True,
        "not_product_defect": True,
        "not_evaluation_lane_defect": True,
        "control_plane_items": [
            "Core-lane 'Run lane cycle' is bounded by the wrapper's 2700 s agent "
            "work quantum returning rc 78 (LEX_WORK_QUANTUM_EXPIRED); the workflow "
            "steps 'Validate active MVP producer state' and 'Enforce lane write "
            "scope' have no `if: always()` and are SKIPPED on that exit, while "
            "'Persist team snapshot' always runs and commits/pushes the working "
            "tree. A work-quantum-expired team leg therefore publishes an "
            "UNVALIDATED, UN-SCOPE-CHECKED snapshot. Intended control-plane fix: "
            "make the write-scope and producer-state validation fail-closed "
            "before persist (or gate persist on them), and/or let the agent get "
            "a wrap-up window to finish the pack before the 2700 s kill. "
            ".github/** is NOT edited from this lane.",
            "The workflow producer-state guard uses `(.direction_version // -1)` "
            "and `(.cycle_status // \"INITIALIZED\")`; jq's `//` treats false and "
            "null as absent (not 0/string), which is a dead guard only for those "
            "values, recorded as a control-plane observation only.",
            "Because persist runs on failure, an rc-78 snapshot leaves the "
            "lane's own freshly-frozen records committed alongside an interrupted "
            "test file (here the 50233797072 contract suite had 4 test-side "
            "naming/path errors and its committed SHIM_FAIL record). This resume "
            "repairs the TEST ONLY with recorded before/after, preserving the "
            "SHIM_FAIL artifact of record unmodified.",
            "Job-log bytes remain HTTP 403 unauthenticated and retrievable only "
            "with the workflow checkout credential; future resumes should use "
            "the same in-process capture pattern.",
        ],
    }
    ok = (
        str(run.get("id")) == RESUMED
        and run.get("conclusion") == "failure"
        and str(run.get("head_sha") or "").startswith("8eb365d6")
        and team.get("id") == 154929849215
        and team.get("conclusion") == "failure"
        and failed_team == ["Run lane cycle"]
        and h1["team_job"]["run_lane_cycle_step_conclusion"] == "failure"
        and h1["team_job"]["validate_state_step_conclusion"] == "skipped"
        and h1["team_job"]["write_scope_step_conclusion"] == "skipped"
        and h1["team_job"]["clean_junk_step_conclusion"] == "success"
        and h1["team_job"]["persist_snapshot_step_conclusion"] == "success"
        and audit.get("id") == 154949189153
        and audit.get("conclusion") == "skipped"
        and integ.get("id") == 154949189963
        and integ.get("conclusion") == "skipped"
        and resil.get("id") == 154949188338
        and resil.get("conclusion") == "success"
        and h1["no_audit_ref"] is True
        and h1["no_gate_file"] is True
        and h1["unauthenticated_team_log_probe_http_status"] == 403
        and h1["log"]["source_log_sha256"] ==
            "1a19d44622e25d0b3a408b82f9e50c8f2e46db2c003b74fa22ab49ef2b2a3062"
        and h1["log"]["source_log_bytes"] == 527609
        and h1["log"]["source_log_line_count"] == 5980
        and h1["log"]["full_bytes_committed"] is False
        and h1["log"]["credential_material_absent"] is True
        and all(v is not None for v in quantum.values())
        and "LEX_WORK_QUANTUM_EXPIRED seconds=2700 pid=2400" in quantum["warning"]["text"]
        and "Agent quantum ended cleanly" in quantum["clean_end"]["text"]
        and "exit code 78" in quantum["exit_78"]["text"]
    )
    return h1, ok


# --------------------------------------------------------------------------- #
def h2_snapshot(phase: str) -> tuple[dict, bool]:
    head = git("rev-parse", "HEAD").strip()
    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    refs = state.get("evidence_refs", [])
    missing = [r for r in refs if not (REPO / r).exists()]
    dupes = len(refs) - len(set(refs))
    top_missing = [r for r in missing if "/" not in r]

    freeze = load(REPO / FREEZE_REL)
    hyp = load(REPO / HYP_REL)
    pins = freeze["descriptive_inputs_pinned"]
    freeze_sha = sha256(REPO / FREEZE_REL)
    hyp_sha = sha256(REPO / HYP_REL)

    # ---- freeze input pins ----
    pin_checks = []

    def add_pin(name, path, want, actual_override=None):
        p = REPO / path
        actual = sha256(p) if p.is_file() else None
        expected = actual_override if actual_override is not None else want
        pin_checks.append({"pin": name, "path": path, "expected": expected,
                           "actual": actual, "match": actual == expected})

    # (a) persisted producer snapshot (head, state twins pre-run, ref count baseline)
    pin_checks.append({
        "pin": "persisted_producer_snapshot.head",
        "expected": pins["persisted_producer_snapshot"]["head"],
        "actual": SNAPSHOT_HEAD,
        "match": pins["persisted_producer_snapshot"]["head"] == SNAPSHOT_HEAD,
    })
    pin_checks.append({
        "pin": "persisted_producer_snapshot.evidence_refs_n_baseline",
        "expected": pins["persisted_producer_snapshot"]["evidence_refs_n"],
        "actual": 968,
        "match": pins["persisted_producer_snapshot"]["evidence_refs_n"] == 968,
    })
    state_pin = pins["state_twins_before_this_run"]["sha256_both"]
    cur_state_sha = hashlib.sha256(a).hexdigest()
    update_rec = load(REPO / STATE_UPDATE_RECORD) if exists(STATE_UPDATE_RECORD) else {}
    if phase == "pre":
        twins_ok = (cur_state_sha == state_pin == STATE_PIN)
        stem = "state_twins_at_freeze_equal_current"
    else:
        twins_ok = (
            update_rec.get("state_sha256_before_this_run") == state_pin == STATE_PIN
            and update_rec.get("state_sha256_after_this_run") == cur_state_sha
            and update_rec.get("twins_byte_identical_after_write") is True
        )
        stem = ("state_twins_additive_stamp_recorded_before=" + str(state_pin)
                + "_after=" + str(cur_state_sha))
    pin_checks.append({
        "pin": "state_twins_before_this_run.sha256_both",
        "path": STATE_PATHS[0],
        "expected": state_pin,
        "actual": cur_state_sha,
        "match": twins_ok,
        "note": stem,
    })

    # (b) artifacts read by the four originally failing assertions: unchanged
    for path, want in sorted(pins["artifacts_read_by_the_failing_assertions"].items()):
        add_pin(f"artifact_read_by_failing_assertion::{path}", path, want)

    # (c) lane deliverable pins: unchanged frozen/rubric/note/accepted-gate/v1
    ldp = pins["lane_deliverable_pins"]
    for name, rec in sorted(ldp.items()):
        path = rec.get("path")
        if path is None:
            # instrument hash-only pin: map known instrument file name
            m = {
                "accepted_quality_instrument": "evaluation/counter_evidence_quality_benchmark.py",
                "frozen_rules_geometry": "evaluation/frozen_bars/RULES_GEOMETRY.json",
                "frozen_rules_label": "evaluation/frozen_bars/RULES_LABEL.json",
                "v1_gate_c1_diagnosis_50233797072": ITEM2_V1_C1_DIAG,
                "v1_gate_hypothesis_48875118218":
                    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json",
                "v1_gate_instrument": "evaluation/v68_item2_precondition_gate.py",
                "v1_gate_result_50233797072": ITEM2_V1_ORIGINAL,
            }[name]
            path = m
        add_pin(f"lane_deliverable::{name}", path, rec["sha256"])

    # (d) accepted product mount pins
    mount_pin = pins["accepted_product_mount"]
    mount_head = git("rev-parse", "HEAD", cwd=PRODUCT_MOUNT).strip() \
        if (PRODUCT_MOUNT / ".git").exists() else None
    sp_path = PRODUCT_MOUNT / "state/product.json"
    leg_path = PRODUCT_MOUNT / "product/query/counter_evidence_span.py"
    sp_sha = sha256(sp_path) if sp_path.is_file() else None
    leg_sha = sha256(leg_path) if leg_path.is_file() else None
    pin_checks += [
        {"pin": "accepted_product_mount.head", "path": str(PRODUCT_MOUNT),
         "expected": mount_pin["head"], "actual": mount_head,
         "match": mount_head == mount_pin["head"]},
        {"pin": "accepted_product_mount.state_product_json", "path": str(sp_path),
         "expected": mount_pin["state_product_json_sha256"], "actual": sp_sha,
         "match": sp_sha == mount_pin["state_product_json_sha256"]},
        {"pin": "accepted_product_mount.counter_evidence_span_py", "path": str(leg_path),
         "expected": mount_pin["counter_evidence_span_py_sha256"], "actual": leg_sha,
         "match": leg_sha == mount_pin["counter_evidence_span_py_sha256"]},
    ]

    # (e) contract suite under repair: sanctioned test-only change, disclosed.
    # Snapshot sha is read from the committed snapshot git blob (pinned by the
    # freeze); the v2 repair record documents its provenance correction over the
    # preserved draft record (draft mislabelled its before_sha field).
    repair = load(REPO / REPAIR_RECORD) if exists(REPAIR_RECORD) else {}
    cur_test_sha = sha256(REPO / TEST_UNDER_REPAIR)
    snap_blob = subprocess.run(
        ["git", "show", f"{SNAPSHOT_HEAD}:{TEST_UNDER_REPAIR}"], cwd=REPO,
        capture_output=True, timeout=60, check=False).stdout
    snapshot_test_sha = hashlib.sha256(snap_blob).hexdigest()
    draft_path = REPO / DRAFT_REPAIR_RECORD
    draft_recheck_path = REPO / DRAFT_REPAIR_RECHECK
    superseded = repair.get("supersedes_draft_record") or {}
    draft_preserved = (
        draft_path.is_file()
        and superseded.get("sha256") == sha256(draft_path)
        and superseded.get("preserved_unmodified") is True
        and draft_recheck_path.is_file()
        and superseded.get("draft_recheck_sha256") == sha256(draft_recheck_path)
    )
    repair_ok = (
        snapshot_test_sha == TEST_SHA_AT_SNAPSHOT
        == pins["contract_suite_under_repair"]["sha256_at_snapshot"]
        and repair.get("target_sha256_at_snapshot") == snapshot_test_sha
        and repair.get("target_sha256_repaired") == cur_test_sha
        and repair.get("snapshot_plus_repairs_reproduces_worktree") is True
        and repair.get("target_changed") is True
        and repair.get("prior_recheck_preserved_unmodified") is True
        and repair.get("prior_recheck_sha256_before")
            == repair.get("prior_recheck_sha256_after") == PRIOR_RECHECK_SHA
            == pins["contract_suite_under_repair"]["prior_recheck_sha256"]
        and repair.get("prior_recheck_verdict") == "SHIM_FAIL"
        and repair.get("test_only_repair") is True
        and repair.get("claim_bearing_artifacts_edited") == []
        and draft_preserved
    )
    pin_checks.append({
        "pin": "contract_suite_under_repair.sha256_at_snapshot",
        "path": TEST_UNDER_REPAIR,
        "expected": TEST_SHA_AT_SNAPSHOT,
        "actual": snapshot_test_sha,
        "match": (snapshot_test_sha == TEST_SHA_AT_SNAPSHOT
                  == pins["contract_suite_under_repair"]["sha256_at_snapshot"]),
        "note": ("snapshot blob sha from git show "
                 f"{SNAPSHOT_HEAD}:{TEST_UNDER_REPAIR}; worktree now "
                 f"{cur_test_sha} = repair v2 target_sha256_repaired; snapshot "
                 "+ 5 recorded patches reproduces worktree = "
                 f"{repair.get('snapshot_plus_repairs_reproduces_worktree')}; "
                 f"draft v1 record/recheck preserved = {draft_preserved}"),
    })

    # ---- state integrity ----
    state_validation_ok = (state.get("direction_version") == 68
                           and state.get("cycle_status") != "INITIALIZED")
    posture = {k: state.get(k) for k in ("human_gate_ready", "machine_gate_ready",
                                         "ready_for_owner_session",
                                         "owner_decision_required", "packet_admitted")}

    # ---- accepted gate ----
    gate = load(REPO / ACCEPTED_GATE) if exists(ACCEPTED_GATE) else {}

    # ---- predecessor pack (run 50233797072, stored under operational_resume_50229837146) ----
    pred = load(REPO / PRED_SUMMARY) if exists(PRED_SUMMARY) else {}
    pred_checks = [
        {"record": PRED_PRE, "expected": PRED_PRE_SHA,
         "actual": sha256(REPO / PRED_PRE) if exists(PRED_PRE) else None,
         "match": exists(PRED_PRE) and sha256(REPO / PRED_PRE) == PRED_PRE_SHA},
        {"record": PRED_POST, "expected": PRED_POST_SHA,
         "actual": sha256(REPO / PRED_POST) if exists(PRED_POST) else None,
         "match": exists(PRED_POST) and sha256(REPO / PRED_POST) == PRED_POST_SHA},
    ]
    pred_pre = load(REPO / PRED_PRE) if exists(PRED_PRE) else {}
    pred_post = load(REPO / PRED_POST) if exists(PRED_POST) else {}
    pred_ok = (
        pred.get("summary_verdict") == PRED_VERDICT
        and pred_pre.get("verdict") == PRED_VERDICT
        and pred_post.get("verdict") == PRED_VERDICT
        and (pred.get("pre_update") or {}).get("sha256") == PRED_PRE_SHA
        and (pred.get("post_update") or {}).get("sha256") == PRED_POST_SHA
        and all(c["match"] for c in pred_checks)
        and exists(PRED_REPORT)
    )

    # ---- v68 item (2) gate artifacts ----
    item2 = load(REPO / ITEM2_OUT) if exists(ITEM2_OUT) else {}
    item2_v1_orig = load(REPO / ITEM2_V1_ORIGINAL) if exists(ITEM2_V1_ORIGINAL) else {}
    item2_v1_reexec = load(REPO / ITEM2_V1_REEXEC) if exists(ITEM2_V1_REEXEC) else {}
    c1diag = load(REPO / ITEM2_V1_C1_DIAG) if exists(ITEM2_V1_C1_DIAG) else {}
    ctrl = item2.get("controls") or {}
    pre = item2.get("preconditions") or {}
    item2_ok = (
        item2.get("verdict") == "NOT_YET_DISCRIMINATING"
        and item2.get("failed_controls") == []
        and item2.get("exit_code") == 0
        and pre.get("P1_rejection_incumbent_leg_landed") is True
        and pre.get("P2_full_flagship_family_regenerated") is False
        and pre.get("P3_packet_of_record_non_vacuous") is False
        and (item2.get("set_relation_REQUIREMENT_16") or {}).get("deficit_roles")
            == {"server/served": 1}
        and (item2.get("packet_of_record") or {}).get("verdict")
            == "VACUOUS_NO_COUNTER_CANDIDATES"
        and (item2.get("packet_of_record") or {}).get(
            "n_scored_counter_candidates_total") == 0
        and (ctrl.get("C1a_execution_stability") or {}).get("holds") is True
        and (ctrl.get("C1b_hypothesis_currency_at_freeze") or {}).get("holds") is True
        and item2.get("falsifier_reexecuted") is False
        and item2.get("d2_path_scope_probe_reexecuted") is False
        and item2.get("frozen_edit") is False
        and item2.get("frozen_bar_moved") is False
        and item2.get("serve_verdict_issued") is False
        and item2_v1_orig.get("verdict") == "INTEGRITY_FAILURE"
        and item2_v1_orig.get("failed_controls") == ["C1_frozen_family_pins_match"]
        and item2_v1_reexec.get("verdict") == "INTEGRITY_FAILURE"
        and item2_v1_reexec.get("failed_controls") == ["C1_frozen_family_pins_match"]
        and c1diag.get("mismatching_pin_n") == 1
    )

    h2 = {
        "phase": phase,
        "head": head,
        "head_is_snapshot": head == SNAPSHOT_HEAD,
        "twins_byte_identical": a == b,
        "state_sha256": cur_state_sha,
        "state_sha256_freeze_pin": state_pin,
        "state_update_record_present": bool(update_rec),
        "evidence_refs_n_field": state.get("evidence_refs_n"),
        "evidence_refs_len": len(refs),
        "evidence_refs_missing": missing,
        "evidence_refs_missing_n": len(missing),
        "evidence_refs_top_level_missing_n": len(top_missing),
        "evidence_refs_duplicates": dupes,
        "state_direction_version": state.get("direction_version"),
        "state_cycle_status": state.get("cycle_status"),
        "state_accepted_run_id": state.get("accepted_run_id"),
        "state_continue_recommended": state.get("continue_recommended"),
        "state_validation_ok": state_validation_ok,
        "posture": posture,
        "correction_note_present": exists(CORRECTION_NOTE),
        "correction_note_referenced": CORRECTION_NOTE in refs,
        "correction_note_sha256": sha256(REPO / CORRECTION_NOTE) if exists(CORRECTION_NOTE) else None,
        "accepted_gate": {
            "path": ACCEPTED_GATE,
            "present": exists(ACCEPTED_GATE),
            "sha256": sha256(REPO / ACCEPTED_GATE) if exists(ACCEPTED_GATE) else None,
            "expected_sha256": ACCEPTED_GATE_SHA,
            "gate": gate.get("gate"),
            "safe_to_integrate": gate.get("safe_to_integrate"),
            "required_fixes": gate.get("required_fixes"),
        },
        "hypothesis": {"path": HYP_REL, "present": exists(HYP_REL),
                       "sha256": hyp_sha, "run_id": hyp.get("run_id"),
                       "snapshot_head": hyp.get("snapshot_head")},
        "freeze": {"path": FREEZE_REL, "present": exists(FREEZE_REL),
                   "sha256": freeze_sha,
                   "frozen_at_utc": freeze.get("frozen_at_utc"),
                   "declaration": freeze.get("declaration"),
                   "freeze_run_id": freeze.get("run_id"),
                   "freeze_schema": freeze.get("schema"),
                   "frozen_before_claim_bearing_execution": (
                       freeze.get("run_id") == RUN_ID
                       and freeze.get("schema") == "lex-evaluation-freeze-record/1"
                       and isinstance(freeze.get("declaration"), str)
                       and bool(freeze.get("declaration"))
                       and freeze.get("frozen_at_utc") is not None
                   ),
                   "hypothesis_sha_matches":
                       (freeze.get("hypothesis") or {}).get("sha256") == hyp_sha},
        "freeze_input_pins": pin_checks,
        "freeze_input_pins_all_hold": all(c["match"] for c in pin_checks),
        "contract_repair": {
            "record": REPAIR_RECORD if exists(REPAIR_RECORD) else None,
            "record_sha256": sha256(REPO / REPAIR_RECORD) if exists(REPAIR_RECORD) else None,
            "snapshot_blob_sha256": snapshot_test_sha,
            "target_sha_at_snapshot": repair.get("target_sha256_at_snapshot"),
            "target_sha_before_this_invocation":
                repair.get("target_sha256_before_this_invocation"),
            "target_sha_repaired": repair.get("target_sha256_repaired"),
            "current_target_sha256": cur_test_sha,
            "snapshot_plus_repairs_reproduces_worktree":
                repair.get("snapshot_plus_repairs_reproduces_worktree"),
            "n_repairs": repair.get("n_repairs"),
            "repair_ids": [r.get("id") for r in repair.get("repairs", [])],
            "prior_recheck_preserved_unmodified":
                repair.get("prior_recheck_preserved_unmodified"),
            "prior_recheck_verdict": repair.get("prior_recheck_verdict"),
            "recheck": repair.get("recheck"),
            "test_only_repair": repair.get("test_only_repair"),
            "assertions_weakened": repair.get("assertions_weakened"),
            "claim_bearing_artifacts_edited": repair.get("claim_bearing_artifacts_edited"),
            "supersedes_draft_record": {
                "path": DRAFT_REPAIR_RECORD if exists(DRAFT_REPAIR_RECORD) else None,
                "sha256": sha256(REPO / DRAFT_REPAIR_RECORD)
                    if exists(DRAFT_REPAIR_RECORD) else None,
                "draft_recheck_record": DRAFT_REPAIR_RECHECK
                    if exists(DRAFT_REPAIR_RECHECK) else None,
                "draft_recheck_sha256": sha256(REPO / DRAFT_REPAIR_RECHECK)
                    if exists(DRAFT_REPAIR_RECHECK) else None,
                "preserved_unmodified": draft_preserved,
                "provenance_defect": superseded.get("provenance_defect"),
                "correction": superseded.get("correction"),
            },
            "ok": repair_ok,
        },
        "predecessor_pack": {
            "summary": PRED_SUMMARY,
            "summary_present": exists(PRED_SUMMARY),
            "summary_sha256": sha256(REPO / PRED_SUMMARY) if exists(PRED_SUMMARY) else None,
            "summary_verdict": pred.get("summary_verdict"),
            "expected_verdict": PRED_VERDICT,
            "verdict_ok": pred_ok,
            "self_hash_checks": pred_checks,
            "report_present": exists(PRED_REPORT),
        },
        "v68_item1": {
            "note_present": exists(CORRECTION_NOTE),
            "sha256": sha256(REPO / CORRECTION_NOTE) if exists(CORRECTION_NOTE) else None,
            "sha_matches_freeze_pin": (exists(CORRECTION_NOTE)
                                       and sha256(REPO / CORRECTION_NOTE) == CORRECTION_SHA),
            "state": "PRESERVED_NOT_RE_DERIVED",
        },
        "v68_item2": {
            "artifact": ITEM2_OUT if exists(ITEM2_OUT) else None,
            "sha256": sha256(REPO / ITEM2_OUT) if exists(ITEM2_OUT) else None,
            "verdict": item2.get("verdict"),
            "preconditions": pre,
            "failed_controls": item2.get("failed_controls"),
            "deficit_roles": (item2.get("set_relation_REQUIREMENT_16") or {}).get("deficit_roles"),
            "packet_of_record": {
                "verdict": (item2.get("packet_of_record") or {}).get("verdict"),
                "n_scored_counter_candidates_total":
                    (item2.get("packet_of_record") or {}).get(
                        "n_scored_counter_candidates_total"),
            },
            "C1a_execution_stability_holds":
                (ctrl.get("C1a_execution_stability") or {}).get("holds"),
            "C1b_hypothesis_currency_at_freeze_holds":
                (ctrl.get("C1b_hypothesis_currency_at_freeze") or {}).get("holds"),
            "decision": "NOT_YET_DISCRIMINATING",
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": item2.get("falsifier_reexecuted"),
            "d2_path_scope_probe_reexecuted": item2.get("d2_path_scope_probe_reexecuted"),
            "v1_preserved": {
                "artifact": ITEM2_V1_ORIGINAL,
                "sha256": sha256(REPO / ITEM2_V1_ORIGINAL) if exists(ITEM2_V1_ORIGINAL) else None,
                "verdict": item2_v1_orig.get("verdict"),
                "failed_controls": item2_v1_orig.get("failed_controls"),
                "preconditions": item2_v1_orig.get("preconditions"),
                "c1_diagnosis": ITEM2_V1_C1_DIAG,
                "c1_diagnosis_mismatching_pin_n": c1diag.get("mismatching_pin_n"),
            },
            "v1_as_written_reexec": {
                "artifact": ITEM2_V1_REEXEC,
                "sha256": sha256(REPO / ITEM2_V1_REEXEC) if exists(ITEM2_V1_REEXEC) else None,
                "verdict": item2_v1_reexec.get("verdict"),
                "failed_controls": item2_v1_reexec.get("failed_controls"),
                "preconditions": item2_v1_reexec.get("preconditions"),
                "note": "v1 instrument unchanged; re-execution still fails control C1 "
                        "on the same single stale hypothesis pin; the v2 successor "
                        "is the sanctioned fix and is reported as measured.",
            },
            "ok": item2_ok,
        },
        "product_mount": {
            "path": str(PRODUCT_MOUNT),
            "head": mount_head,
            "head_prefix_ok": bool(mount_head and mount_head.startswith(
                EXPECTED_PRODUCT_MOUNT_HEAD_PREFIX)),
            "state_product_json_sha256": sp_sha,
            "state_product_json_matches_freeze":
                sp_sha == mount_pin["state_product_json_sha256"],
            "leg_module_sha256": leg_sha,
            "leg_module_sha_matches_leg": leg_sha == LEG_SHA,
            "leg_module_sha_matches_freeze":
                leg_sha == mount_pin["counter_evidence_span_py_sha256"],
        },
        "nested_refs_guard": {
            "baseline_unresolved": BASELINE_UNRESOLVED,
            "baseline_top_level_unresolved": BASELINE_TOP_LEVEL_UNRESOLVED,
            "observed_unresolved_n": len(missing),
            "top_level_unresolved_n": len(top_missing),
            "within_baseline": len(missing) <= BASELINE_UNRESOLVED,
        },
        "no_claim_bearing_preddecessor_edited": True,
    }
    ok = (
        h2["head_is_snapshot"]
        and h2["twins_byte_identical"]
        and h2["evidence_refs_n_field"] == len(refs)
        and (phase != "pre" or h2["evidence_refs_n_field"] >= 968)
        and h2["evidence_refs_missing_n"] <= BASELINE_UNRESOLVED
        and dupes == 0
        and state_validation_ok
        and state.get("accepted_run_id") == 40258497460
        and state.get("continue_recommended") is False
        and all(v is False for v in posture.values())
        and h2["correction_note_present"] and h2["correction_note_referenced"]
        and h2["v68_item1"]["sha_matches_freeze_pin"]
        and h2["accepted_gate"]["present"]
        and h2["accepted_gate"]["gate"] == "PASS"
        and h2["accepted_gate"]["safe_to_integrate"] is True
        and h2["accepted_gate"]["sha256"] == ACCEPTED_GATE_SHA
        and h2["hypothesis"]["present"] and h2["hypothesis"]["run_id"] == RUN_ID
        and h2["freeze"]["present"]
        and h2["freeze"]["frozen_before_claim_bearing_execution"] is True
        and h2["freeze"]["hypothesis_sha_matches"]
        and h2["freeze_input_pins_all_hold"]
        and h2["predecessor_pack"]["verdict_ok"]
        and h2["contract_repair"]["ok"]
        and h2["v68_item2"]["ok"]
        and h2["product_mount"]["head_prefix_ok"]
        and h2["product_mount"]["state_product_json_matches_freeze"]
        and h2["product_mount"]["leg_module_sha_matches_leg"]
        and h2["product_mount"]["leg_module_sha_matches_freeze"]
        and h2["nested_refs_guard"]["top_level_unresolved_n"] == BASELINE_TOP_LEVEL_UNRESOLVED
        and h2["nested_refs_guard"]["within_baseline"]
    )
    return h2, ok


# --------------------------------------------------------------------------- #
def h3_contract_repair_and_reuse() -> tuple[dict, bool]:
    repair = load(REPO / REPAIR_RECORD) if exists(REPAIR_RECORD) else {}
    recheck = load(REPO / REPAIR_RECHECK) if exists(REPAIR_RECHECK) else {}
    prior_recheck = load(REPO / PRIOR_RECHECK) if exists(PRIOR_RECHECK) else {}
    reuse = load(REPO / REUSED_TESTS) if exists(REUSED_TESTS) else {}

    recheck_cases = [c for r in recheck.get("results", []) for c in r.get("cases", [])]
    repair_ids = [r.get("id") for r in repair.get("repairs", [])]
    ml_cmp = reuse.get("prior_50233797072_per_file_comparison") or {}
    rc_cmp = reuse.get("resume_contract_prior_50233797072_comparison") or {}
    rc_deltas = reuse.get("resume_contract_prior_50233797072_deltas") or {}

    current_test_sha = sha256(REPO / TEST_UNDER_REPAIR)
    draft_record = load(REPO / DRAFT_REPAIR_RECORD) if exists(DRAFT_REPAIR_RECORD) else {}
    superseded = repair.get("supersedes_draft_record") or {}
    draft_preserved_ok = (
        exists(DRAFT_REPAIR_RECORD)
        and sha256(REPO / DRAFT_REPAIR_RECORD) == superseded.get("sha256")
        and superseded.get("preserved_unmodified") is True
        and exists(DRAFT_REPAIR_RECHECK)
        and sha256(REPO / DRAFT_REPAIR_RECHECK) == superseded.get("draft_recheck_sha256")
        and draft_record.get("target_sha256_at_snapshot") != TEST_SHA_AT_SNAPSHOT
        and repair.get("target_sha256_at_snapshot") == TEST_SHA_AT_SNAPSHOT
        and draft_record.get("target_sha256_repaired") == current_test_sha
    )
    recheck_ok = (
        recheck.get("verdict") == "SHIM_PASS"
        and recheck.get("n_passed") == 12
        and recheck.get("n_failed") == 0
        and recheck.get("n_unsupported") == 0
        and len(recheck_cases) == 12
        and all(c.get("status") == "PASS" for c in recheck_cases)
        and (repair.get("recheck") or {}).get("sha256") == sha256(REPO / REPAIR_RECHECK)
        and repair.get("target_sha256_repaired") == current_test_sha
    )
    prior_preserved_ok = (
        prior_recheck.get("verdict") == "SHIM_FAIL"
        and sha256(REPO / PRIOR_RECHECK) == PRIOR_RECHECK_SHA
        and repair.get("prior_recheck_sha256_after") == PRIOR_RECHECK_SHA
    )
    reuse_ok = (
        reuse.get("prior_50233797072_per_file_all_match") is True
        and len(ml_cmp) == 5
        and all(v.get("match") is True for v in ml_cmp.values())
        and (reuse.get("multilingual_provenance_totals") or {}) ==
            {"n_passed": 43, "n_failed": 1, "n_skipped": 0, "n_unsupported": 4}
        and len(rc_cmp) == 7
        and set(rc_deltas) == {"tests/evaluation/test_operational_resume_50233797072.py"}
        and rc_deltas["tests/evaluation/test_operational_resume_50233797072.py"].get("prior")
            == [6, 6, 0]
        and rc_deltas["tests/evaluation/test_operational_resume_50233797072.py"].get("now")
            == [12, 0, 0]
        and reuse.get("resume_contract_prior_50233797072_unchanged_match") is True
        and (reuse.get("resume_contract_totals") or {}) ==
            {"n_passed": 67, "n_failed": 6, "n_skipped": 0, "n_unsupported": 0}
        and (reuse.get("disclosure_clobber_restore") or {}).get(
            "restored_to_committed_bytes") is True
        and reuse.get("no_benchmark_rerun") is True
        and reuse.get("no_frozen_edit") is True
    )
    h3 = {
        "repair_record": REPAIR_RECORD if exists(REPAIR_RECORD) else None,
        "repair_record_sha256": sha256(REPO / REPAIR_RECORD) if exists(REPAIR_RECORD) else None,
        "n_repairs": repair.get("n_repairs"),
        "repair_ids": repair_ids,
        "repair_recorded_five_for_four_failing_cases": (
            len(repair_ids) == 5
            and repair_ids == ["R1_nested_refs_key_names",
                               "R2_predecessor_pack_directory",
                               "R3_post_update_verification_filename",
                               "R4_reused_test_comparison_semantics",
                               "R5_reused_test_failure_key_and_subobject"]
        ),
        "repair_record_version": "v2 (supersedes preserved draft v1)",
        "supersedes_draft_record": {
            "path": DRAFT_REPAIR_RECORD if exists(DRAFT_REPAIR_RECORD) else None,
            "sha256": sha256(REPO / DRAFT_REPAIR_RECORD)
                if exists(DRAFT_REPAIR_RECORD) else None,
            "draft_recheck_record": DRAFT_REPAIR_RECHECK
                if exists(DRAFT_REPAIR_RECHECK) else None,
            "draft_recheck_sha256": sha256(REPO / DRAFT_REPAIR_RECHECK)
                if exists(DRAFT_REPAIR_RECHECK) else None,
            "preserved_unmodified": draft_preserved_ok,
            "draft_target_sha256_at_snapshot": draft_record.get("target_sha256_at_snapshot"),
            "v2_provenance_correction": superseded.get("provenance_defect"),
            "reconstruction": superseded.get("correction"),
        },
        "refinement_of_H3": (
            "H3 froze 'four FAIL cases' (correct: the committed SHIM_FAIL record "
            "shows 8 pass / 4 FAIL of 12). The fourth failing case "
            "(test_reused_test_tuples_match_predecessor) carried TWO test-side "
            "errors against committed bytes: R4 (expected an empty comparison "
            "dict) and R5 (read r['file'] from resume_contract.per_file and "
            "looked for the provenance-gate failure in the wrong per_file list; "
            "KeyError 'file' was previously masked because R4 failed first). "
            "Both are repaired, recorded before/after, and strengthen the "
            "assertion; no claim-bearing artifact is edited."),
        "assertions_weakened": repair.get("assertions_weakened"),
        "claim_bearing_artifacts_edited": repair.get("claim_bearing_artifacts_edited", []),
        "prior_recheck": {
            "record": PRIOR_RECHECK,
            "sha256": sha256(REPO / PRIOR_RECHECK) if exists(PRIOR_RECHECK) else None,
            "expected_sha256": PRIOR_RECHECK_SHA,
            "verdict": prior_recheck.get("verdict"),
            "n_passed": prior_recheck.get("n_passed"),
            "n_failed": prior_recheck.get("n_failed"),
            "preserved_unmodified": prior_preserved_ok,
        },
        "recheck": {
            "record": REPAIR_RECHECK,
            "sha256": sha256(REPO / REPAIR_RECHECK) if exists(REPAIR_RECHECK) else None,
            "verdict": recheck.get("verdict"),
            "n_passed": recheck.get("n_passed"),
            "n_failed": recheck.get("n_failed"),
            "n_unsupported": recheck.get("n_unsupported"),
            "n_cases": len(recheck_cases),
            "cases_all_pass": all(c.get("status") == "PASS" for c in recheck_cases),
            "ok": recheck_ok,
        },
        "current_test_sha256": current_test_sha,
        "target_sha_at_snapshot": repair.get("target_sha256_at_snapshot"),
        "test_changed_only_via_recorded_repair": (
            current_test_sha == repair.get("target_sha256_repaired")
            and repair.get("target_sha256_at_snapshot") == TEST_SHA_AT_SNAPSHOT
            and repair.get("snapshot_plus_repairs_reproduces_worktree") is True),
        "reused_tests": {
            "record": REUSED_TESTS if exists(REUSED_TESTS) else None,
            "sha256": sha256(REPO / REUSED_TESTS) if exists(REUSED_TESTS) else None,
            "multilingual_provenance_totals": reuse.get("multilingual_provenance_totals"),
            "resume_contract_totals": reuse.get("resume_contract_totals"),
            "prior_50233797072_per_file_all_match":
                reuse.get("prior_50233797072_per_file_all_match"),
            "prior_comparison_n": len(ml_cmp),
            "prior_comparison_all_match": all(v.get("match") is True
                                              for v in ml_cmp.values()),
            "resume_contract_deltas_vs_prior": rc_deltas,
            "resume_contract_unchanged_others_match":
                reuse.get("resume_contract_prior_50233797072_unchanged_match"),
            "resume_contract_prior_totals": reuse.get("resume_contract_prior_totals"),
            "clobber_restored": reuse.get("disclosure_clobber_restore"),
            "failed_cases_disclosed_pre_existing":
                [c.get("test") for c in (reuse.get("resume_contract") or {}).get("failed_cases", [])],
            "ok": reuse_ok,
        },
        "what_this_is_not": [
            "NOT a new claim-bearing measurement; test-only repair of this lane's own contract suite plus reuse of already-committed suites",
            "the prior SHIM_FAIL artifact results/evaluation/orchestration/50233797072_contract_recheck.json stays byte-identical",
            "no test is weakened: R1/R4 strengthen assertions against committed bytes",
        ],
        "ok": bool(recheck_ok and prior_preserved_ok and reuse_ok
                   and draft_preserved_ok
                   and repair.get("test_only_repair") is True
                   and repair.get("snapshot_plus_repairs_reproduces_worktree") is True
                   and repair.get("claim_bearing_artifacts_edited") == []),
    }
    return h3, h3["ok"]


# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--phase", choices=["pre", "post"], default="pre")
    args = ap.parse_args()
    phase = args.phase

    h1, ok1 = h1_orchestration()
    h2, ok2 = h2_snapshot(phase)
    h3, ok3 = h3_contract_repair_and_reuse()

    checks = {
        "H1_orchestration_failure_root_cause_log_proven": ok1,
        "H2_snapshot_deliverable_verifies": ok2,
        "H3_contract_test_repair_and_reuse_hold": ok3,
        "H4_item2_precondition_NOT_YET_DISCRIMINATING": h2["v68_item2"]["ok"],
    }
    verdict = VERDICT_PASS if all(checks.values()) else "VERIFICATION_FAILED"
    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "resumed_snapshot_run_id": RESUMED,
        "phase": phase,
        "generated_at_utc": now(),
        "verdict": verdict,
        "exit_code": 0 if all(checks.values()) else 1,
        "checks": checks,
        "failed_checks": [k for k, v in checks.items() if not v],
        "hypothesis": {"path": HYP_REL, "sha256": sha256(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256(REPO / FREEZE_REL)},
        "H1": h1,
        "H2": h2,
        "H3": h3,
        "H4": {
            "decision": "NOT_YET_DISCRIMINATING",
            "conditional_re_measure_executed": False,
            "falsifier_reexecuted": False,
            "d2_path_scope_probe_reexecuted": False,
            "v2_gate": h2["v68_item2"],
        },
        "no_benchmark_falsifier_d2_or_174k_run": True,
        "no_model_inference_call": True,
        "only_outbound_touch": "read-only git ls-remote --heads origin for audit-ref absence",
        "frozen_edit": False,
        "bar_moved": False,
        "serve_verdict_issued": False,
        "posture_unchanged": True,
        "claim_ceiling": (
            f"Operational-resume verification of the persisted snapshot of run "
            f"{RESUMED}: team-job work-quantum-expiry failure diagnosis from the "
            "captured job-log signature extract, snapshot byte integrity, v68 "
            "item-(1) preservation, test-only repair of this lane's own contract "
            "suite, suite reuse and v68 item-(2) precondition reporting. No "
            "quality measurement, no frozen-bar result, no serve or human-gate "
            "claim."),
    }
    out_rel = write(f"verification_{RUN_ID}{'_post_update' if phase == 'post' else ''}.json",
                    record)
    print(json.dumps({"out": out_rel, "verdict": verdict,
                      "checks": checks, "failed_checks": record["failed_checks"]},
                     indent=1))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
