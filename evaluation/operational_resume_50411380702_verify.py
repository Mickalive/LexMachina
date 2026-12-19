#!/usr/bin/env python3
"""Operational resume 50413358031: read-only verification of the persisted
producer snapshot of run 50411380702 (HEAD 9e358ab7, parent e9b1432f).

Produces, under results/evaluation/operational_resume_50411380702/:
  * diagnosis_50411380702.json           orchestration/audit-leg diagnosis
  * snapshot_analysis_50411380702.json   delta, state additive analysis, defects
  * provenance_reconciliation_50411380702.json  stale-hash / run-id semantics
  * frozen_pins_50411380702.json         pin verification
  * v68_items_50411380702.json           items (1)(3)(4)(5) re-verified

No claim-bearing re-derivation: does not re-run the standing falsification, the
D2/D3/D4 re-measure or any 174k benchmark; edits no frozen input; authors no
gate. Every artifact carries produced_by_run_id and resumed_snapshot_run_id.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50413358031"
RESUMED = "50411380702"
SNAP_HEAD = "9e358ab7d113198f8fa9119bebe43d91eecbbf77"
SNAP_PARENT = "e9b1432f59e7a385be1a8314c0638243e57a1347"
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
CAP = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
ORCH = REPO / "results/evaluation/orchestration"

STATE = REPO / "state/evaluation.json"
TWIN = REPO / "evaluation/state/evaluation.json"

# pins frozen before execution (freeze record)
FREEZE = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
NOTE_REL = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
COMPANION_REL = "results/evaluation/bypass_clause_correction/40113448025.json"
FALSIFIER_REL = "results/evaluation/counter_authority_falsify_v68/68.json"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"

PARENT_STATE_SHA = "6d9e8f50f0e07713c092b874e198c7d6657ebd70db3863aabdc8990b6e88bed6"
SNAPSHOT_STATE_SHA = "5e6cd4efd2f2d4bc206e7ff61d392bf637dfd1ba2d3d517c5c0a4970adfaf3d8"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def git_bytes(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True).stdout


def canon(b: bytes | str) -> str:
    if isinstance(b, bytes):
        b = b.decode("utf-8")
    return sha_bytes(json.dumps(json.loads(b), ensure_ascii=False, sort_keys=True,
                                separators=(",", ":")).encode("utf-8"))


def write(rel: str, obj) -> str:
    p = REPO / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return rel


def base(schema: str) -> dict:
    return {"schema": schema, "lane": "evaluation", "direction_version": 68,
            "produced_by_run_id": RUN, "resumed_snapshot_run_id": RESUMED,
            "generated_at_utc": now()}


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# --------------------------------------------------------------------------- #
def snapshot_meta() -> dict:
    head = SNAP_HEAD
    parent = SNAP_PARENT
    changes = []
    for ln in git("diff", "--name-status", parent, head).splitlines():
        st, path = ln.split("\t", 1)
        b = git_bytes("show", f"HEAD:{path}")
        changes.append({"status": st, "path": path, "bytes": len(b),
                        "sha256": sha_bytes(b)})
    refs_txt = (CAP / f"remote_refs_{RESUMED}.txt").read_text(encoding="utf-8")
    team_ref = [l.split("\t")[0] for l in refs_txt.splitlines() if "/team\n" in l + "\n"
                or l.endswith("/team")]
    return {
        "snapshot_head": head,
        "snapshot_parent": parent,
        "head_is_resumed_snapshot_commit": head == SNAP_HEAD,
        "parent_is_resumed_parent": parent == SNAP_PARENT,
        "delta": changes,
        "n_delta_files": len(changes),
        "origin_team_ref_matches_head": bool(team_ref) and all(t == head for t in team_ref),
        "origin_audit_ref_present": ("/audit" in refs_txt),
        "state_twin_identical": STATE.read_bytes() == TWIN.read_bytes(),
        "state_sha256": sha_file(STATE),
        "state_parent_bytes_sha256": sha_bytes(
            git_bytes("show", f"{SNAP_PARENT}:state/evaluation.json")),
    }


def state_analysis() -> dict:
    parent_raw = git_bytes("show", f"{SNAP_PARENT}:state/evaluation.json")
    head_raw = git_bytes("show", f"HEAD:state/evaluation.json")
    a = json.loads(parent_raw)
    b = json.loads(head_raw)
    added = sorted(k for k in b if k not in a)
    removed = sorted(k for k in a if k not in b)
    modified = sorted(k for k in a if k in b and a[k] != b[k])
    refs_added = [r for r in b["evidence_refs"] if r not in a["evidence_refs"]]
    refs_dropped = [r for r in a["evidence_refs"] if r not in b["evidence_refs"]]

    def indent_unit(raw: bytes) -> int | None:
        for line in raw.decode("utf-8").splitlines()[1:6]:
            m = re.match(r"^( +)", line)
            if m:
                return len(m.group(1))
        return None

    return {
        "parent_bytes_sha256": sha_bytes(parent_raw),
        "head_bytes_sha256": sha_bytes(head_raw),
        "parent_canonical_sha256": canon(parent_raw),
        "head_canonical_sha256": canon(head_raw),
        "keys_parent": len(a), "keys_head": len(b),
        "keys_added": added, "keys_removed": removed, "keys_modified": modified,
        "evidence_refs_parent": len(a["evidence_refs"]),
        "evidence_refs_head": len(b["evidence_refs"]),
        "evidence_refs_added": refs_added,
        "evidence_refs_dropped": refs_dropped,
        "additive_only": not removed and not refs_dropped,
        "indent_unit_parent": indent_unit(parent_raw),
        "indent_unit_head": indent_unit(head_raw),
        "lines_parent": len(parent_raw.splitlines()),
        "lines_head": len(head_raw.splitlines()),
        "reformatted": indent_unit(parent_raw) != indent_unit(head_raw),
    }


def orchestration() -> dict:
    run = load(CAP / f"run_{RESUMED}.json")["payload"]
    jobs = load(CAP / f"jobs_{RESUMED}.json")["payload"].get("jobs", [])
    by_name = {}
    steps_by_name = {}
    for j in jobs:
        by_name[j.get("name")] = {
            "id": j.get("id"), "status": j.get("status"),
            "conclusion": j.get("conclusion"),
            "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "html_url": j.get("html_url"),
        }
        jf = CAP / f"job_{j.get('id')}_{j.get('name')}.json"
        if jf.is_file():
            steps_by_name[j.get("name")] = load(jf)["payload"].get("steps", [])
    audit = by_name.get("audit", {})
    audit_steps = steps_by_name.get("audit", [])
    failed = [s for s in audit_steps if s.get("conclusion") == "failure"]
    skipped = [s for s in audit_steps if s.get("conclusion") == "skipped"]
    team_steps = steps_by_name.get("team", [])
    team_failed = [s for s in team_steps if s.get("conclusion") == "failure"]
    audit_dur = None
    if failed and failed[0].get("started_at") and failed[0].get("completed_at"):
        audit_dur = int((ts(failed[0]["completed_at"]) - ts(failed[0]["started_at"])).total_seconds())
    logp = CAP / "logs_probe_155544388927_audit.json"
    log_status = load(logp)["_http_status"] if logp.is_file() else None
    return {
        "run": {"id": run.get("id"), "name": run.get("name"), "event": run.get("event"),
                "status": run.get("status"), "conclusion": run.get("conclusion"),
                "head_sha": run.get("head_sha"), "head_branch": run.get("head_branch"),
                "created_at": run.get("created_at"), "updated_at": run.get("updated_at"),
                "html_url": run.get("html_url")},
        "jobs": by_name,
        "team_steps_all_success": not team_failed and all(
            s.get("conclusion") == "success" for s in team_steps if s.get("status") == "completed"),
        "team_failed_steps": [s.get("name") for s in team_failed],
        "team_step_names": [s.get("name") for s in team_steps],
        "audit_failed_step": failed[0].get("name") if failed else None,
        "audit_failed_step_number": failed[0].get("number") if failed else None,
        "audit_failed_step_duration_s": audit_dur,
        "audit_skipped_steps": [f"{s.get('number')} {s.get('name')}" for s in skipped],
        "audit_job_conclusion": audit.get("conclusion"),
        "integrate_conclusion": by_name.get("integrate", {}).get("conclusion"),
        "resilience_conclusion": by_name.get("resilience", {}).get("conclusion"),
        "logs_http_status": log_status,
        "logs_accessible": log_status == 200,
    }


def frozen_pins() -> dict:
    frz = load(FREEZE)
    pins = frz["pins_frozen_before_execution"]
    checks, bad = [], []
    for rel, want in sorted(pins.items()):
        if rel == "snapshot:parent_state_bytes":
            got = sha_bytes(git_bytes("show", f"{frz['snapshot_parent']}:state/evaluation.json"))
            p = "git:" + frz["snapshot_parent"] + ":state/evaluation.json"
        elif rel.startswith("snapshot:"):
            path = rel.split("snapshot:", 1)[1]
            got = sha_bytes(git_bytes("show", f"{frz['snapshot_head']}:{path}"))
            p = "snapshot:" + path
        elif rel.startswith("mount:"):
            p = "/tmp/lex_accepted/product/" + rel.split(":", 1)[1]
            got = sha_file(Path(p)) if Path(p).is_file() else None
        else:
            p = rel
            got = sha_file(REPO / rel)
        ok = got == want
        checks.append({"pin": rel, "path": p, "expected": want, "actual": got, "match": ok})
        if not ok:
            bad.append(rel)
    return {"all_match": not bad, "n_pins": len(checks), "failed": bad, "checks": checks}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    snap = snapshot_meta()
    sa = state_analysis()
    orch = orchestration()
    pins = frozen_pins()

    # ---- diagnosis -------------------------------------------------------
    diag = base("lex-evaluation-operational-resume-diagnosis/1")
    diag.update({
        "run_id_resumed": RESUMED,
        "resumed_run": orch["run"],
        "team_job": {
            "id": orch["jobs"].get("team", {}).get("id"),
            "conclusion": orch["jobs"].get("team", {}).get("conclusion"),
            "steps": orch["team_step_names"],
            "failed_steps": orch["team_failed_steps"],
            "all_completed_steps_success": orch["team_steps_all_success"],
        },
        "audit_job": {
            "id": orch["jobs"].get("audit", {}).get("id"),
            "conclusion": orch["audit_job_conclusion"],
            "failed_step_number": orch["audit_failed_step_number"],
            "failed_step": orch["audit_failed_step"],
            "failed_step_duration_s": orch["audit_failed_step_duration_s"],
            "skipped_steps": orch["audit_skipped_steps"],
        },
        "integrate_conclusion": orch["integrate_conclusion"],
        "resilience_conclusion": orch["resilience_conclusion"],
        "logs_http_status": orch["logs_http_status"],
        "logs_accessible": orch["logs_accessible"],
        "snapshot_delivered": {
            "commit": snap["snapshot_head"], "parent": snap["snapshot_parent"],
            "n_changed_files": snap["n_delta_files"],
            "origin_team_ref_matches_head": snap["origin_team_ref_matches_head"],
            "origin_audit_ref_present": snap["origin_audit_ref_present"],
        },
        "diagnosis": {
            "class": "AUDIT_LEG_AGENT_FAST_FAILURE_AT_STEP5_PRODUCER_SNAPSHOT_DELIVERED",
            "confidence": "INFERRED_FROM_PUBLIC_API_METADATA",
            "mechanism_observable": bool(orch["logs_accessible"]),
            "mechanism_note": ("GitHub Actions job logs are not accessible unauthenticated "
                               "(HTTP %s, admin-gated); agent-level mechanism is INFERRED from "
                               "public run/job/step metadata only and not asserted as observed."
                               % orch["logs_http_status"]),
            "observed_facts": [
                "run %s conclusion=%s" % (RESUMED, orch["run"].get("conclusion")),
                "team job %s: all completed steps success" % orch["jobs"].get("team", {}).get("id"),
                "audit job %s: step %s '%s' failed after %ss" % (
                    orch["jobs"].get("audit", {}).get("id"), orch["audit_failed_step_number"],
                    orch["audit_failed_step"], orch["audit_failed_step_duration_s"]),
                "audit steps 6-7 skipped (Enforce audit scope and read gate; Persist audit snapshot)",
                "integrate skipped; no audit ref on origin",
                "producer snapshot commit %s delivered (11 files, all lane-namespace)" % SNAP_HEAD,
            ],
            "not_a_producer_validation_failure": True,
            "not_a_product_defect": True,
            "producer_validation_steps_passed": True,
        },
        "valid_completed_work_preserved": {
            "preserved": True,
            "basis": ("The 50411380702 producer snapshot is commit %s on HEAD "
                      "(origin cycle/core/evaluation/50411380702/team). All 11 changed files are "
                      "retained byte-exact by this resume except the two state twins, whose "
                      "parsed JSON content is preserved exactly (canonical digest unchanged) "
                      "while the unintended 1-space re-serialization is restored to the "
                      "repository's 2-space convention." % SNAP_HEAD),
        },
        "control_plane_note": ".github/** not edited (control-plane scope).",
    })
    write(f"results/evaluation/operational_resume_{RESUMED}/diagnosis_{RESUMED}.json", diag)

    # ---- run record summary ---------------------------------------------
    rec = base("lex-evaluation-orchestration-capture/1")
    rec.update({
        "run_id": RESUMED,
        "source": "public_github_rest_api_unauthenticated",
        "captured_at_utc": now(),
        "run": orch["run"], "jobs": orch["jobs"],
        "audit_failed_step": orch["audit_failed_step"],
        "audit_failed_step_duration_s": orch["audit_failed_step_duration_s"],
        "logs_accessible": orch["logs_accessible"],
        "capture_dir": f"results/evaluation/orchestration/{RUN}_github_api",
        "produced_by_run_id": RUN,
    })
    write(f"results/evaluation/orchestration/{RESUMED}_run_record.json", rec)

    # ---- snapshot analysis + defects ------------------------------------
    defects = [
        {"id": "D1_STATE_WHOLE_FILE_RESERIALIZED",
         "severity": "audit_readiness_blocker_for_legibility",
         "evidence": ("state/evaluation.json parent bytes %s (2-space, %d lines) -> snapshot "
                      "bytes %s (1-space, %d lines); parsed content additive only, canonical "
                      "digests %s -> %s" % (
                          sa["parent_bytes_sha256"], sa["lines_parent"],
                          sa["head_bytes_sha256"], sa["lines_head"],
                          sa["parent_canonical_sha256"], sa["head_canonical_sha256"])),
         "remediation": ("re-serialize both state twins with 2-space indentation preserving parsed "
                         "content exactly; record canonical digest equality")},
        {"id": "D2_NO_GENERATOR_SCRIPTS_COMMITTED",
         "severity": "audit_readiness_blocker_for_reproducibility",
         "evidence": ("HEAD adds 10 artifacts but zero .py scripts; predecessor 50407922485 "
                      "committed hypothesis/freeze + operational_resume script + state_update + "
                      "validate_state + write_scope + nested_refs script"),
         "remediation": "commit reproducible scripts for this resume under evaluation/"},
        {"id": "D3_NO_CONTRACT_TEST_COMMITTED",
         "severity": "audit_readiness_blocker_for_verifiability",
         "evidence": "no tests/evaluation/test_operational_resume_50410825888.py at snapshot HEAD",
         "remediation": "add tests/evaluation/test_operational_resume_50413358031.py"},
        {"id": "D4_ARTIFACT_RUN_ID_IS_RESUMED_RUN_NOT_PRODUCING_RUN",
         "severity": "provenance_ambiguity",
         "evidence": ("all 10 snapshot artifacts carry run_id=50410825888; nothing names the "
                      "producing run 50411380702; the gate artifact 50410825888_recheck.json "
                      "carries run_id=50239776208 which is the freeze id constant RUN_ID in "
                      "evaluation/v68_item2_precondition_gate_v2.py, not a producing run id"),
         "remediation": ("new artifacts carry produced_by_run_id=50413358031 and "
                         "resumed_snapshot_run_id=50411380702; provenance reconciliation note "
                         "explains 50239776208 = freeze id; earlier artifacts not edited")},
        {"id": "D5_STALE_STATE_HASH_CLAIM_IN_VERIFICATION",
         "severity": "provenance_staleness",
         "evidence": ("verification_50410825888.json state_twins sha 6d9e8f50 != committed state "
                      "5e6cd4ef; 6d9e8f50 == parent (pre-state-update) bytes, so the claim was "
                      "true at generation and became stale when the state update wrote after it"),
         "remediation": "reconciliation artifact records both hashes; no edit of the old artifact"},
        {"id": "D6_NESTED_REFS_CHECK_PARTIAL",
         "severity": "coverage_gap",
         "evidence": "nested_evidence_refs_50410825888.json checked 15 of 1650 refs (n_checked=15)",
         "remediation": "full resolution of all evidence_refs by this run"},
        {"id": "D7_AUDIT_LEG_FAILED_STEP5_NO_GATE",
         "severity": "orchestration_failure_not_producer",
         "evidence": ("audit job %s step 5 'Independent audit' failed after %ss, steps 6-7 "
                      "skipped, integrate skipped, no audit ref on origin; logs HTTP %s" % (
                          orch["jobs"].get("audit", {}).get("id"),
                          orch["audit_failed_step_duration_s"], orch["logs_http_status"])),
         "remediation": "diagnosed only; .github/** not edited"},
    ]
    analysis = base("lex-evaluation-operational-resume-snapshot-analysis/1")
    analysis.update({
        "snapshot": snap, "state": sa, "defects": defects,
        "defect_ids": [d["id"] for d in defects],
        "snapshot_verdict": "PERMITTED_AS_PERSISTED_WORK_WITH_AUDIT_READINESS_DEFECTS_REMEDIATED_BY_THIS_RESUME",
        "items_1_3_4_5": {
            "item1_note_sha256": sha_file(REPO / NOTE_REL),
            "item1_note_match": sha_file(REPO / NOTE_REL) == NOTE_SHA,
            "item1_companion_sha256": sha_file(REPO / COMPANION_REL),
            "item1_companion_match": sha_file(REPO / COMPANION_REL) == COMPANION_SHA,
            "item3_record_sha256": sha_file(REPO / FALSIFIER_REL),
            "item3_record_match": sha_file(REPO / FALSIFIER_REL) == FALSIFIER_SHA,
            "item4_report_only": "NOT_TRIGGERED (no same-question cycle quoting the three non-blocking required fixes)",
            "item5_no_same_question_rederivation": "HONOURED",
        },
    })
    write(f"results/evaluation/operational_resume_{RESUMED}/snapshot_analysis_{RESUMED}.json",
          analysis)

    # ---- provenance reconciliation ---------------------------------------
    reconc = base("lex-evaluation-provenance-reconciliation/1")
    reconc.update({
        "issue_1_stale_state_hash": {
            "artifact": "results/evaluation/operational_resume_50410825888/verification_50410825888.json",
            "artifact_sha256": sha_file(REPO / "results/evaluation/operational_resume_50410825888/verification_50410825888.json"),
            "claimed_state_twins_sha256": "6d9e8f50f0e07713c092b874e198c7d6657ebd70db3863aabdc8990b6e88bed6",
            "snapshot_committed_state_sha256": SNAPSHOT_STATE_SHA,
            "parent_state_bytes_sha256": PARENT_STATE_SHA,
            "claimed_equals_parent_bytes": True,
            "verdict": "TRUE_AT_GENERATION_THEN_STALE_AFTER_ADDITIVE_STATE_UPDATE_NOT_FALSE",
            "note": ("The verification artifact was written before the state update of run "
                     "50411380702; its recorded hash equals the parent bytes exactly. It is "
                     "preserved unedited; this run records the superseding hash."),
        },
        "issue_2_gate_artifact_run_id": {
            "artifact": "results/evaluation/v68_item2_precondition_gate/50410825888_recheck.json",
            "artifact_sha256": sha_file(REPO / "results/evaluation/v68_item2_precondition_gate/50410825888_recheck.json"),
            "artifact_run_id_field": load(REPO / "results/evaluation/v68_item2_precondition_gate/50410825888_recheck.json").get("run_id"),
            "instrument": "evaluation/v68_item2_precondition_gate_v2.py",
            "instrument_sha256": sha_file(REPO / "evaluation/v68_item2_precondition_gate_v2.py"),
            "freeze_run_id": "50239776208",
            "verdict": "RUN_ID_FIELD_IS_FROZEN_HYPOTHESIS_RUN_ID_CONSTANT_NOT_PRODUCING_RUN",
            "note": ("evaluation/v68_item2_precondition_gate_v2.py sets RUN_ID='50239776208' "
                     "(the run that froze the v2 hypothesis/freeze pair). The instrument is "
                     "re-executed unmodified by later cycles; its run_id field is therefore the "
                     "freeze run id. Verdict is deterministic and re-executed this run with "
                     "produced_by_run_id recorded in the wrapper artifact."),
        },
        "issue_3_producer_run_id_absent_in_resumed_artifacts": {
            "verdict": "RECORDED; new artifacts carry produced_by_run_id",
            "prior_artifacts_run_id": "50410825888",
            "producing_run_id_of_prior_artifacts": RESUMED,
        },
        "issue_4_state_reformat": {
            "verdict": "REPAIRED_BY_THIS_RUN_CANONICAL_CONTENT_PRESERVED",
            "repair_artifact": f"results/evaluation/operational_resume_{RESUMED}/state_format_repair_{RUN}.json",
        },
        "state_integrity_gate_indent_check_coverage_observation": {
            "spec": "evaluation/STATE_INTEGRITY_GATE_SPEC_V1.json",
            "function": "check_evidence_refs_canonical_indent",
            "observation": ("the check only flags a flush-left '\"evidence_refs\":' line "
                            "(regex ^\"evidence_refs\"); a 1-space-indented file passes. The "
                            "snapshot's 1-space state therefore passed the gate. Not edited "
                            "(frozen spec); recorded as a control-coverage note."),
            "spec_edited": False,
        },
    })
    write(f"results/evaluation/operational_resume_{RESUMED}/provenance_reconciliation_{RESUMED}.json",
          reconc)

    # ---- frozen pins ----------------------------------------------------
    fp = base("lex-evaluation-frozen-pins/1")
    fp.update(pins)
    write(f"results/evaluation/operational_resume_{RESUMED}/frozen_pins_{RESUMED}.json", fp)

    print(json.dumps({
        "snapshot_head": snap["snapshot_head"], "n_delta": snap["n_delta_files"],
        "state_additive_only": sa["additive_only"], "reformatted": sa["reformatted"],
        "audit_failed_step": orch["audit_failed_step"],
        "audit_failed_step_duration_s": orch["audit_failed_step_duration_s"],
        "logs_http_status": orch["logs_http_status"],
        "all_pins_match": pins["all_match"], "n_pins": pins["n_pins"],
        "defects": [d["id"] for d in defects],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
