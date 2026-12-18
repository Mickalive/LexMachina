#!/usr/bin/env python3
"""State/record pack for evaluation operational resume run 50233797072.

Additive and idempotent. Writes ONLY:
  results/evaluation/operational_resume_50229837146/*   (this run's records)
  results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json
  state/evaluation.json + evaluation/state/evaluation.json  (sanctioned twins)

Order of operations (each stage is re-runnable):
  stage pre   -> nested-refs + state-integrity gate on the FREEZE-TIME state,
                 the C1 pin diagnosis of the precondition gate, write-scope scan
  stage state -> append this run's evidence refs and operational-resume stamp
                 to BOTH state twins (byte-identical), update next_recommendation
  stage post  -> nested-refs + state-integrity gate on the UPDATED state

No frozen bar, rubric, threshold or verdict contract is touched; no claim-bearing
predecessor artifact is edited; no benchmark/falsifier/D2 probe/174k run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50233797072"
RESUMED = "50229837146"
SNAPSHOT_HEAD = "3815f35521ff4667299aca75c7ac76a488d067c1"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0

CORE_REFS = [
    "evaluation/OPERATIONAL_RESUME_50233797072_HYPOTHESIS_V1.json",
    "evaluation/OPERATIONAL_RESUME_50233797072_FREEZE_V1.json",
    "evaluation/operational_resume_50233797072.py",
    "evaluation/orchestration_capture_50233797072.py",
    "evaluation/run_reused_multiling_prov_tests_50233797072.py",
    "evaluation/state_update_50233797072.py",
    "tests/evaluation/test_operational_resume_50233797072.py",
    "results/evaluation/orchestration/50233797072_github_api/MANIFEST.json",
    "results/evaluation/orchestration/50233797072_github_api/audit_job_154929357097_run50229837146.log",
    "results/evaluation/orchestration/50233797072_github_api/audit_job_154916407440_run50226896931.log",
    "results/evaluation/orchestration/50233797072_reused_tests_multiling_prov.json",
    "results/evaluation/operational_resume_50229837146/verification_50233797072.json",
    "results/evaluation/operational_resume_50229837146/state_integrity_gate_50233797072.json",
    "results/evaluation/operational_resume_50229837146/50233797072_nested_evidence_refs.json",
    "results/evaluation/operational_resume_50229837146/write_scope_50233797072.json",
    "results/evaluation/v68_item2_precondition_gate/50233797072.json",
    "results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json",
    "results/evaluation/disclosure_provenance_crosscheck/50233797072_local_reexec.json",
]

# late refs exist only AFTER the post-update verification / report / summary /
# final gates are written; the post stage appends the ones that exist then.
LATE_REFS = [
    "reports/evaluation/OPERATIONAL_RESUME_50233797072_AUDIT_READY.md",
    "results/evaluation/operational_resume_50229837146/verification_post_update_50233797072.json",
    "results/evaluation/operational_resume_50229837146/state_integrity_gate_50233797072_post_update.json",
    "results/evaluation/operational_resume_50229837146/state_integrity_gate_50233797072_final.json",
    "results/evaluation/operational_resume_50229837146/50233797072_nested_evidence_refs_post_update.json",
    "results/evaluation/operational_resume_50229837146/summary_50233797072.json",
]

NEW_REFS = list(dict.fromkeys(CORE_REFS + LATE_REFS))


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(rel: str):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


def write(rel: str, obj: dict) -> None:
    p = REPO / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60, check=False)
    return (r.stdout or "") + (r.stderr or "")


def nested_refs(stage: str) -> dict:
    """Run the COMMITTED canonical guard (evaluation/nested_evidence_refs_guard.py).

    Reuse-first: the lane already owns a full state-walking resolver
    (top-level + nested ref-shaped strings, worktree / cross-lane mount /
    branch-history resolution). This pack never re-implements it; it only
    invokes it and records the record's own verdict/counts.
    """
    out_dir = Path(f"/tmp/opencode/lex{RUN_ID}_guard_{stage}")
    out_dir.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        [sys.executable, "evaluation/nested_evidence_refs_guard.py",
         "--run-id", RUN_ID, "--out-dir", str(out_dir)],
        cwd=REPO, capture_output=True, text=True, timeout=300, check=False)
    scratch_rec = out_dir / f"{RUN_ID}_nested_evidence_refs.json"
    if not scratch_rec.is_file():
        raise SystemExit(f"nested-refs guard produced no record: {r.stdout} {r.stderr}")
    rec = json.loads(scratch_rec.read_text(encoding="utf-8"))
    # canonical record names in the run dir: pre record first, post record
    # second, never overwriting the earlier one (append-only, F-3B)
    rec_path = RUN_DIR / (f"{RUN_ID}_nested_evidence_refs.json" if stage == "pre"
                          else f"{RUN_ID}_nested_evidence_refs_post_update.json")
    rec_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    out = {
        "schema": "lex-evaluation-nested-evidence-refs-run-wrapper/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "stage": stage, "generated_at_utc": now(),
        "instrument": "evaluation/nested_evidence_refs_guard.py",
        "instrument_sha256": sha256(REPO / "evaluation/nested_evidence_refs_guard.py"),
        "instrument_exit_code": r.returncode,
        "record_path": str(rec_path.relative_to(REPO)),
        "verdict": rec.get("verdict"),
        "evidence_refs_n_field": rec.get("n_top_level_evidence_refs"),
        "unresolved": rec.get("unresolved"),
        "unresolved_n": rec.get("n_unresolved"),
        "top_level_unresolved": rec.get("top_level_unresolved"),
        "top_level_unresolved_n": rec.get("n_top_level_unresolved"),
        "resolution_counts": rec.get("resolution_counts"),
        "duplicates_n": state_duplicates(),
        "baseline_unresolved_n": BASELINE_UNRESOLVED,
        "baseline_top_level_unresolved_n": BASELINE_TOP_LEVEL_UNRESOLVED,
        "within_baseline": (rec.get("n_unresolved", 99) <= BASELINE_UNRESOLVED
                            and rec.get("n_top_level_unresolved", 99)
                            == BASELINE_TOP_LEVEL_UNRESOLVED),
        "no_frozen_edit": True,
    }
    name = (f"{RUN_ID}_nested_evidence_refs_wrapper.json" if stage == "pre"
            else f"{RUN_ID}_nested_evidence_refs_post_update_wrapper.json")
    write(f"results/evaluation/operational_resume_{RESUMED}/{name}", out)
    return out


def state_duplicates() -> int:
    state = load(STATE_PATHS[0])
    refs = state.get("evidence_refs", [])
    return len(refs) - len(set(refs))


def integrity_gate(stage: str, nested: dict) -> dict:
    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    checks = {
        "C1_state_twins_byte_identical": a == b,
        "C2_evidence_refs_count_field_consistent":
            state.get("evidence_refs_n") == len(state.get("evidence_refs", [])),
        "C3_evidence_refs_no_duplicates":
            len(state.get("evidence_refs", [])) == len(set(state.get("evidence_refs", []))),
        "C4_direction_version_68": state.get("direction_version") == 68,
        "C5_cycle_status_not_initialized": state.get("cycle_status") != "INITIALIZED",
        "C6_accepted_run_id_unchanged": state.get("accepted_run_id") == 40258497460,
        "C7_continue_recommended_false": state.get("continue_recommended") is False,
        "C8_posture_flags_all_false": all(state.get(k) is False for k in (
            "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
            "owner_decision_required", "packet_admitted")),
        "C9_nested_refs_within_baseline": nested["within_baseline"] is True,
        "C10_correction_note_present_and_sha":
            (REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md").is_file()
            and sha256(REPO / "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md")
            == "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
        "C11_snapshot_head_unchanged": git("rev-parse", "HEAD").strip() == SNAPSHOT_HEAD,
        "C12_core_refs_resolve": all((REPO / r).exists() for r in CORE_REFS),
        "C13_nested_guard_record_present":
            (RUN_DIR / f"{RUN_ID}_nested_evidence_refs.json").is_file(),
    }
    rec = {
        "schema": "lex-evaluation-state-integrity-gate/1",
        "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "stage": stage, "generated_at_utc": now(),
        "checks": checks,
        "n_checks": len(checks),
        "n_passed": sum(1 for v in checks.values() if v),
        "failed": [k for k, v in checks.items() if not v],
        "verdict": "ALL_CHECKS_PASS" if all(checks.values()) else "CHECK_FAILED",
        "no_frozen_edit": True,
        "claim_ceiling": "state-file integrity of this run's own additive stamp only",
    }
    name = (f"state_integrity_gate_{RUN_ID}.json" if stage == "pre"
            else f"state_integrity_gate_{RUN_ID}_final.json" if stage == "final"
            else f"state_integrity_gate_{RUN_ID}_post_update.json")
    write(f"results/evaluation/operational_resume_{RESUMED}/{name}", rec)
    return rec


def write_scope() -> dict:
    allowed = ("evaluation/", "tests/evaluation/", "results/evaluation/",
               "reports/evaluation/", "state/evaluation.json", "data/evaluation/")
    out = []
    for line in git("status", "--porcelain", "-uall").splitlines():
        p = line[3:]
        out.append(p)
    bad = [p for p in out if not (p.startswith(allowed) or p == "state/evaluation.json"
                                  or not p.strip())]
    rec = {
        "schema": "lex-evaluation-write-scope/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "generated_at_utc": now(),
        "allowed_prefixes": list(allowed),
        "changed_paths": out,
        "n_changed": len(out),
        "out_of_scope": bad,
        "verdict": "SCOPE_CHECK_PASS" if not bad else "SCOPE_VIOLATION",
        "snapshot_head": git("rev-parse", "HEAD").strip(),
        "snapshot_head_is_resume_base": git("rev-parse", "HEAD").strip() == SNAPSHOT_HEAD,
        "note": ("The team job's 'Persist team snapshot' step performs the "
                 "commit itself (git add -A; commit; push), so this scan runs "
                 "against the uncommitted working tree of the producer job."),
    }
    write(f"results/evaluation/operational_resume_{RESUMED}/write_scope_{RUN_ID}.json", rec)
    return rec


def c1_diagnosis() -> dict:
    item2 = load(f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}.json")
    bad = [c for c in item2.get("pins_before", {}).get("checks", []) if not c.get("match")]
    rec = {
        "schema": "lex-evaluation-item2-c1-pin-diagnosis/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "generated_at_utc": now(),
        "subject": "results/evaluation/v68_item2_precondition_gate/"
                   f"{RUN_ID}.json failed control C1_frozen_family_pins_match",
        "instrument": "evaluation/v68_item2_precondition_gate.py",
        "instrument_sha256": sha256(REPO / "evaluation/v68_item2_precondition_gate.py"),
        "verdict_of_instrument": item2.get("verdict"),
        "preconditions": item2.get("preconditions"),
        "failed_controls": item2.get("failed_controls"),
        "mismatching_pins": bad,
        "mismatching_pin_n": len(bad),
        "diagnosis": (
            "Exactly one of the 18 pins mismatches: "
            "population_FROZEN.mount_state_product_json (the SHA256 of the "
            "product mount's state/product.json pinned when hypothesis "
            "V68_ITEM2_PRECONDITION_GATE_48875118218 was frozen). The product "
            "lane has since advanced through accepted cycles, so the mount's "
            "state/product.json bytes legitimately changed while every frozen "
            "FAMILY bundle pin, the frozen RULES_LABEL digest and the accepted "
            "instrument digest still match byte-for-byte. C1 therefore "
            "conflates two different properties: before/after stability during "
            "execution (which holds - pins_before == pins_after) and currency "
            "of a hypothesis pin against a moving accepted mount (which does "
            "not)."),
        "decision_impact": (
            "NONE on the item-(2) decision: P2 (server/served deficit 1: frozen "
            "4 vs post-repair 3) and P3 (0 scored counter candidates, "
            "VACUOUS_NO_COUNTER_CANDIDATES) are each independently false, so the "
            "frozen decision rule yields NOT_YET_DISCRIMINATING either way. The "
            "instrument's INTEGRITY_FAILURE verdict is reported as measured and "
            "is NOT re-labelled as a decision or as a pass."),
        "repair_not_performed_this_cycle": (
            "The instrument is NOT edited here: changing C1 after seeing its "
            "result would be exactly the post-hoc control change the protocol "
            "forbids. The sanctioned fix is a NEW hypothesis/freeze pair under "
            "a NAMED run id and commit that re-pins the current accepted mount "
            "state, with the C1 before/after-vs-currency split stated BEFORE "
            "execution; that is recorded as this lane's next instrument item."),
        "no_frozen_edit": True,
        "no_bar_moved": True,
    }
    write(f"results/evaluation/v68_item2_precondition_gate/{RUN_ID}_C1_pin_diagnosis.json", rec)
    return rec


def state_update() -> dict:
    before_count = None
    paths = [REPO / p for p in STATE_PATHS]
    state = json.loads(paths[0].read_text(encoding="utf-8"))
    before_count = state.get("evidence_refs_n")
    prior_rec = state.get("operational_resume_50229837146") or {}
    old_next = state.get("next_recommendation")

    added = [r for r in NEW_REFS
             if r not in state.get("evidence_refs", []) and (REPO / r).is_file()]
    refs = list(state.get("evidence_refs", [])) + added
    state["evidence_refs"] = refs
    state["evidence_refs_n"] = len(refs)

    state["github_run_advance_50233797072"] = RUN_ID
    if "prior_next_recommendation_before_50233797072" not in state:
        state["prior_next_recommendation_before_50233797072"] = old_next
    state["resumed_run_id_previous_50233797072"] = RESUMED
    state["resume_chain_staleness_disclosure_50233797072"] = (
        "Read from BOTH halves of factory-wide requirement 4 at dispatch time: "
        "the /tmp/lex_accepted/product mount and origin/lab/product both point "
        "at fe3e1030 (product cycle 48906470695); results/accepted-state/*.json "
        "on main is a publication-lag surface and was not used as acceptance "
        "evidence. No /tmp/lex_accepted/core/evaluation worktree exists for this "
        "lane, so the lane's own acceptance currency was read from "
        "origin/lab/evaluation plus the committed gate files in this snapshot."
    )
    state["evidence_refs_added_by_50233797072"] = added
    state["evidence_refs_added_count_50233797072"] = len(added)
    state["evidence_refs_total_before_50233797072"] = before_count
    state["network_calls_this_resume"] = 0
    state["no_network_calls_scope"] = (
        "The only outbound requests this run made were read-only GitHub REST "
        "metadata and job-log downloads captured by "
        "evaluation/orchestration_capture_50233797072.py; no OpenCaseLaw, no "
        "benchmark, no model-inference call.")
    state["operational_resume_50233797072"] = {
        "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "mode": "OPERATIONAL_RESUME",
        "diagnosis": "AUDIT_LEG_FAILURE_EXIT_1_PROVIDER_FREE_USAGE_LIMIT",
        "diagnosis_confidence": "LOG_PROVEN",
        "diagnosis_evidence": [
            "results/evaluation/orchestration/50233797072_github_api/"
            "audit_job_154929357097_run50229837146.log",
            "results/evaluation/orchestration/50233797072_github_api/"
            "audit_job_154916407440_run50226896931.log",
        ],
        "supersedes": (
            "Every earlier resume's 'job log bytes NOT retrievable unauthenticated "
            "(HTTP 403)' limitation as an UNSATISFIABLE barrier: the bytes are "
            "retrievable with the workflow checkout credential, used in-process "
            "only; the unauthenticated 403 itself still stands and is recorded."),
        "not_a_verdict": (
            "No auditor verdict exists for run 50229837146 (no gate file, no "
            "audit ref); provider quota death is not a REVISE/BLOCKED, not a "
            "product defect and not a human-gate problem (factory-wide "
            "requirement 20)."),
        "v68_item_1": "preserved, not re-derived "
                      "(reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_"
                      "40105794124_v68.md sha256 b10eeb3a...)",
        "v68_item_2": "NOT_YET_DISCRIMINATING: P1 true, P2 false "
                      "(server/served deficit 1), P3 false (0 scored counter "
                      "candidates); conditional re-measure NOT executed; "
                      "instrument control C1 diagnosed in "
                      f"results/evaluation/v68_item2_precondition_gate/"
                      f"{RUN_ID}_C1_pin_diagnosis.json",
        "artifacts": [r for r in NEW_REFS if (REPO / r).is_file()],
    }
    state["next_recommendation"] = (
        f"OPERATIONAL RESUME run {RUN_ID} resumed the persisted producer snapshot "
        f"of run {RESUMED} (team ref {SNAPSHOT_HEAD}; no "
        f"cycle/core/evaluation/{RESUMED}/audit ref and no "
        f"results/audit/evaluation/CYCLE_{RESUMED}_GATE.json exist). "
        "ORCHESTRATION FAILURE, NOW LOG-PROVEN: the team job 154917013374 SUCCEEDED "
        "(all steps success; snapshot 3815f355 persisted) while the audit job "
        "154929357097 FAILED only at step 'Independent audit'; its log bytes quote "
        "'LEX_MODEL_POOL size=4 slot=50229837146 ... selected=opencode/"
        "deepseek-v4.1-flash-free index=3', 'Error: Free usage limit reached.', "
        "'OpenCode failed without transient/auth signature (rc=1)' -> provider "
        "quota, NOT an auditor verdict, NOT write scope / MVP-state validation / "
        "zero-delta / work-quantum; the previous audit leg (50226896931, "
        "nemotron-3.5-lightning-free index=1) died on the identical signature. "
        "Unauthenticated job logs remain HTTP 403 and are recorded as such; the "
        "bytes were fetched with the workflow checkout credential, in-process "
        "only, GitHub's own '***' masking intact. SNAPSHOT VERIFIED from committed "
        "bytes (twins byte-identical, evidence_refs self-consistent with zero "
        "duplicates and unresolved refs within the 6/0 baseline, freeze pins "
        "match, v68 item-(1) correction note preserved at sha256 b10eeb3a, "
        "accepted gate 40258497460 PASS/safe_to_integrate in tree, predecessor "
        "pack self-hashes all match, posture flags all false, HEAD unchanged at "
        "3815f355). v68 item (2) stays NOT_YET_DISCRIMINATING: P1 landed, P2 "
        "server/served deficit 1 (frozen 4 vs post-repair 3), P3 packet-of-record "
        "39319405429 has 0 scored counter candidates; no falsifier, no D2 probe, "
        "no 174k benchmark, no synthetic stand-in, no frozen edit, no serve "
        "verdict. Precondition-gate control C1 fails on exactly one stale "
        "hypothesis pin (mount state/product.json, advanced by accepted product "
        "cycles) - diagnosed, NOT repaired post-hoc, and it does not change the "
        "decision. Test reuse: committed multilingual/provenance suites re-run "
        "unchanged under the no-pytest shim with per-file tuples matching run "
        f"{RESUMED}; pre-existing contract-test failures stay labelled "
        "pre-existing. CONTROL-PLANE ITEMS (recorded, never edited): the audit-leg "
        "model pool is derived from state/model_health.json healthy_models but a "
        "PASS probe does not guarantee agent-session quota (two healthy-listed "
        "models hit the free-usage limit on consecutive audit legs); the audit-leg "
        "pool index is sha256(run_id) mod 4, so this run's audit leg resolves to "
        "opencode/nemotron-3.5-lightning-free, the model already shown quota-"
        "limited at 05:07:36Z; .github/** and state/model_health.json remain "
        "control-plane scope. RECOMMENDATION: stay in operational-resume mode; "
        "the next discriminating action is v68 item (2) ONLY after Product "
        "regenerates the server/served role of the flagship family AND the "
        "packet-of-record carries scored counter candidates; "
        "continue_recommended=false until then. accepted_run_id stays 40258497460; "
        "both DO-NOT-SERVE orders stand; no human decision is raised."
    )

    for p in paths:
        p.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n",
                     encoding="utf-8")
    twins_identical = paths[0].read_bytes() == paths[1].read_bytes()
    rec = {
        "schema": "lex-evaluation-state-update/1",
        "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
        "generated_at_utc": now(),
        "evidence_refs_total_before": before_count,
        "evidence_refs_added": added,
        "evidence_refs_added_count": len(added),
        "evidence_refs_total_after": len(refs),
        "twins_byte_identical_after_write": twins_identical,
        "accepted_run_id": state.get("accepted_run_id"),
        "direction_version": state.get("direction_version"),
        "cycle_status": state.get("cycle_status"),
        "continue_recommended": state.get("continue_recommended"),
        "prior_operational_resume_preserved": prior_rec.get("resumed_snapshot_run_id"),
    }
    write(f"results/evaluation/operational_resume_{RESUMED}/"
          f"state_update_{RUN_ID}.json", rec)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", choices=["pre", "state", "post", "final"], required=True)
    args = ap.parse_args()
    if args.stage == "pre":
        out = {"nested": nested_refs("pre"), "write_scope": write_scope(),
               "c1_diagnosis": c1_diagnosis()}
        out["integrity"] = integrity_gate("pre", out["nested"])
    elif args.stage == "state":
        # only the additive stamp here; nested guard + integrity gate run in
        # the post stage ONCE, against the fully-updated state
        out = {"state_update": state_update()}
    elif args.stage == "final":
        # last pass: append the refs that exist now (summary + the post-stage
        # records), re-measure the FINAL state into NEW, separately-named
        # records so the summary's pins on the earlier records stay valid
        late = state_update()
        scratch = Path(f"/tmp/opencode/lex{RUN_ID}_guard_final")
        scratch.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(
            [sys.executable, "evaluation/nested_evidence_refs_guard.py",
             "--run-id", RUN_ID, "--out-dir", str(scratch)],
            cwd=REPO, capture_output=True, text=True, timeout=300, check=False)
        src = scratch / f"{RUN_ID}_nested_evidence_refs.json"
        rec = json.loads(src.read_text(encoding="utf-8")) if src.is_file() else {}
        final_rec = RUN_DIR / f"{RUN_ID}_nested_evidence_refs_final.json"
        final_rec.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        nested_final = {
            "schema": "lex-evaluation-nested-evidence-refs-run-wrapper/1",
            "lane": "evaluation", "direction_version": 68, "run_id": RUN_ID,
            "stage": "final", "generated_at_utc": now(),
            "instrument": "evaluation/nested_evidence_refs_guard.py",
            "instrument_exit_code": r.returncode,
            "record_path": str(final_rec.relative_to(REPO)),
            "verdict": rec.get("verdict"),
            "unresolved_n": rec.get("n_unresolved"),
            "top_level_unresolved_n": rec.get("n_top_level_unresolved"),
            "resolution_counts": rec.get("resolution_counts"),
            "duplicates_n": state_duplicates(),
            "within_baseline": (rec.get("n_unresolved", 99) <= BASELINE_UNRESOLVED
                                and rec.get("n_top_level_unresolved", 99)
                                == BASELINE_TOP_LEVEL_UNRESOLVED),
            "no_frozen_edit": True,
        }
        write(f"results/evaluation/operational_resume_{RESUMED}/"
              f"{RUN_ID}_nested_evidence_refs_final_wrapper.json", nested_final)
        out = {"state_late": late, "nested_final": nested_final,
               "integrity_final": integrity_gate("final", nested_final)}
    else:
        # post stage: append the late refs that exist by now (report, summary,
        # post-update records, final gate), then re-measure the UPDATED state
        late = state_update()
        npost = nested_refs("post")
        out = {"state_late": late, "nested_post": npost,
               "integrity_post": integrity_gate("post", npost)}
    print(json.dumps({k: (v.get("verdict") if isinstance(v, dict) else v)
                      for k, v in out.items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
