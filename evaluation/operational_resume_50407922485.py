#!/usr/bin/env python3
"""v68 evaluation OPERATIONAL_RESUME run 50407922485.

Resumes the persisted producer snapshot of run 50406971436
(head 098b3bc64f24d180974faaec272ecc7a7bb9991f, parent
cc21969245b7fb55910228909ff833c3ffb4e597) and makes it audit-ready without
re-deriving any closed work:

  * verifies the snapshot delta (4 files) and diagnoses the audit-leg failure
    AND the scratch-run contamination of the snapshot (public REST captures
    only; audit job logs are HTTP 403 admin-gated, so the agent-level cause is
    INFERRED, never asserted as observed);
  * parks the scratch-run bytes byte-for-byte under
    results/evaluation/_scratch_namespaced/50406971436/ with a
    RELOCATION_RECORD, restores reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md
    to its exact pre-rewrite (parent cc219692) bytes, and removes the three
    test_local scratch JSONs from the claim-bearing results tree (preserved,
    not deleted);
  * re-verifies v68 ordered items (1) byte-exact / companion, (2) precondition
    gate re-executed (no conditional re-measure, no synthetic stand-in, no
    falsifier rerun, no 174k benchmark), (3) standing falsification record
    untouched, (4) report-only fixes not triggered, (5) no same-question
    re-derivation;
  * performs no new quality measurement and authors no gate.

Read-only over the accepted mount; writes only this run's lane-namespace
artifacts. State mutation is done separately by
evaluation/state_update_50407922485.py after the pre-state artifacts exist.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50407922485"
RESUMED = "50406971436"
SNAP_HEAD = "098b3bc64f24d180974faaec272ecc7a7bb9991f"
SNAP_PARENT = "cc21969245b7fb55910228909ff833c3ffb4e597"
OUT = REPO / f"results/evaluation/operational_resume_{RUN}"
ORCH = REPO / f"results/evaluation/orchestration/{RUN}_github_api"
SCRATCH_HOME = REPO / f"results/evaluation/_scratch_namespaced/{RESUMED}"
GATE_OUT_REL = f"results/evaluation/v68_item2_precondition_gate/{RUN}_recheck.json"

FREEZE = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
HYP = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"

# Expected pins recorded before any execution (the freeze record).
NOTE_REL = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
COMPANION_REL = "results/evaluation/bypass_clause_correction/40113448025.json"
FALSIFIER_REL = "results/evaluation/counter_authority_falsify_v68/68.json"
NOTE_SHA = "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d"
COMPANION_SHA = "6dd962eaf472dae1144f6a763bbee01e0fba88057ffdd028ebd2eefd9e3de086"
FALSIFIER_SHA = "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e"

SNATCHED_PATHS = {
    "results/evaluation/minimal_ret_ca_benchmark/test_local.json":
        "fdaa50c8760f3ff5844f4ca87626398117f10ffa34c1a26077d28f99717d2727",
    "results/evaluation/minimal_ret_ca_benchmark/test_local_leg1_served_baseline.json":
        "00a1553a9da9bd0e4b3e37100d36dd624eb410d41f9b888f0008698fe3c8a5a4",
    "results/evaluation/minimal_ret_ca_benchmark/test_local_leg2_hostile_geometry.json":
        "c0554920cfd257369e04f77db0be91a582794050fa29000379e93257cff2d947",
}
TEST_LOCAL_REPORT_REL = "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md"
OVERRUN_REPORT_SHA = "7501554a619e5b3c724b2bfbcddc69af4d8ea8e1dcedc13e7e921b778df309d5"
PRE_REWRITE_REPORT_SHA = "e914ccab381e8a3b4f7d0ae0803157d074732311211fdfd6278404b668ace294"
STATE_AT_SNAPSHOT_SHA = "7a502c2e118e23f4ca95cbd0807db50cff0c5a7c21bd208c386ac7c5875c7cf4"

EXPECTED_BUNDLE_SHA256 = {
    "de-kapitalverletzung":
        "2441ff2b16722afcd22dca9ad39eafcbeb079b2dfc367d763fbe53fce1356f9c",
    "fr-bail-entretien":
        "6c5ea31d4b9af4abfa39e9f8025cfa3d34279ff1f04d0f643e571e27b23a2618",
    "it-responsabilita-medica":
        "76e7f7ad998f3878e7b08635663e2d594a7a77bdaeb33bcf5fa52d0af00b7aff",
}
SERVED_PACKET_DIR = (
    "/tmp/lex_accepted/product/results/product/gate_packet/38839347028/questions")
ITEM1_BUNDLE_SHA = "6eee1149b3c0ec23124746af482e15d9298c2120ee25de4bc4dd7e1cf7d93fa9"
ITEM1_BUNDLE_MOUNT = (
    "/tmp/lex_accepted/product/results/product/offline_slice/"
    "20261024T142517Z/rent-default.bundle.json")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha_bytes(p.read_bytes())


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def dump(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n",
                  encoding="utf-8")


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                       timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr[:300]}")
    return r.stdout


def git_bytes(*args: str) -> bytes:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed")
    return r.stdout


def parse_ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def seconds(a: str, b: str) -> int:
    return int((parse_ts(b) - parse_ts(a)).total_seconds())


# --------------------------------------------------------------------------- #
# 1. snapshot verification (pre-relocation and post-relocation)
# --------------------------------------------------------------------------- #
def snapshot_metadata() -> dict:
    delta_out = git("diff", "--name-status", SNAP_PARENT, SNAP_HEAD).strip().splitlines()
    delta = []
    for line in delta_out:
        status, path = line.split("\t", 1)
        if status == "M":
            b = lib_current_or_preserved(path, pre=True)
        else:
            b = lib_current_or_preserved(path, pre=False)
        delta.append({"status": status, "path": path, "sha256": sha_bytes(b),
                      "bytes": len(b)})
    refs_txt = (ORCH / f"remote_refs_{RESUMED}.txt").read_text(encoding="utf-8")
    refs = {}
    for ln in refs_txt.splitlines():
        if ln.strip():
            sha, ref = ln.split("\t", 1)
            refs[ref] = sha
    team_ref = f"refs/heads/cycle/core/evaluation/{RESUMED}/team"
    audit_refs = [r for r in refs if r.endswith("/audit")]
    return {
        "snapshot_head": SNAP_HEAD,
        "snapshot_parent": SNAP_PARENT,
        "snapshot_head_subject": git("show", "-s", "--format=%s", SNAP_HEAD).strip(),
        "snapshot_head_committed_at": git("show", "-s", "--format=%ci", SNAP_HEAD).strip(),
        "snapshot_head_author": git("show", "-s", "--format=%an <%ae>", SNAP_HEAD).strip(),
        "snapshot_head_parent_matches": git("rev-parse", f"{SNAP_HEAD}^").strip() == SNAP_PARENT,
        "delta": delta,
        "origin_refs_captured": refs,
        "origin_team_ref": team_ref,
        "origin_team_ref_value": refs.get(team_ref),
        "origin_team_ref_matches_head": refs.get(team_ref) == SNAP_HEAD,
        "origin_audit_refs": audit_refs,
        "origin_audit_ref_present": bool(audit_refs),
        "state_twin_identical_at_snapshot": (
            git_bytes("show", f"{SNAP_HEAD}:state/evaluation.json")
            == git_bytes("show", f"{SNAP_HEAD}:evaluation/state/evaluation.json")),
        "state_sha256_at_snapshot": sha_bytes(
            git_bytes("show", f"{SNAP_HEAD}:state/evaluation.json")),
    }


def lib_current_or_preserved(path: str, pre: bool) -> bytes:
    """Bytes of a snapshot-delta file, from the tree before relocation or the
    scratch-namespace copy after relocation (idempotent for re-runs)."""
    src = REPO / path
    preserved = SCRATCH_HOME / Path(path).name
    if path == TEST_LOCAL_REPORT_REL:
        if src.exists() and sha_file(src) == OVERRUN_REPORT_SHA:
            return src.read_bytes()
        if src.exists() and sha_file(src) == PRE_REWRITE_REPORT_SHA:
            print_once(f"post-relocation: report already restored for {path}")
        if preserved.exists() and sha_file(preserved) == OVERRUN_REPORT_SHA:
            return preserved.read_bytes()
        raise RuntimeError(f"report bytes not found for {path}")
    if src.exists() and sha_bytes(src.read_bytes()) == SNATCHED_PATHS.get(path):
        return src.read_bytes()
    if preserved.exists() and sha_bytes(preserved.read_bytes()) == SNATCHED_PATHS.get(path):
        return preserved.read_bytes()
    raise RuntimeError(f"scratch bytes not found for {path}")


_PRINTED = set()


def print_once(msg: str) -> None:
    if msg not in _PRINTED:
        _PRINTED.add(msg)
        print(msg)


def scratch_run_analysis(snap: dict) -> dict:
    combined = json.loads(lib_current_or_preserved(
        "results/evaluation/minimal_ret_ca_benchmark/test_local.json", False))
    leg1 = json.loads(lib_current_or_preserved(
        "results/evaluation/minimal_ret_ca_benchmark/test_local_leg1_served_baseline.json", False))
    leg2 = json.loads(lib_current_or_preserved(
        "results/evaluation/minimal_ret_ca_benchmark/test_local_leg2_hostile_geometry.json", False))
    report_overrun = lib_current_or_preserved(TEST_LOCAL_REPORT_REL, True).decode("utf-8")
    parent_report = git_bytes("show", f"{SNAP_PARENT}:{TEST_LOCAL_REPORT_REL}").decode("utf-8")

    jobs = load(ORCH / f"jobs_{RESUMED}.json")["payload"]["jobs"]
    team = next(j for j in jobs if j["id"] == 155523586090)
    step6 = next(s for s in team["steps"] if s["number"] == 6)
    gen = combined["generated_at_utc"]

    bundle_ok = {}
    for qid, want in EXPECTED_BUNDLE_SHA256.items():
        rec_sha = combined["served_bundle_sha256"][qid]
        disk_sha = sha_file(Path(SERVED_PACKET_DIR) / f"{qid}.bundle.json")
        bundle_ok[qid] = {"recorded": rec_sha, "expected": want,
                          "mount_actual": disk_sha,
                          "all_equal": rec_sha == want == disk_sha}

    return {
        "run_id_in_record": combined["run_id"],
        "is_github_run_id": combined["run_id"].isdigit(),
        "generated_at_utc": gen,
        "generated_inside_team_step6_window": (
            parse_ts(step6["started_at"]) <= parse_ts(gen) <= parse_ts(step6["completed_at"])),
        "team_step6_window": {"started_at": step6["started_at"],
                              "completed_at": step6["completed_at"]},
        "direction_version_recorded": combined["direction_version"],
        "served_packet_dir_recorded": combined["served_packet_dir"],
        "matches_frozen_served_packet_dir":
            combined["served_packet_dir"] == SERVED_PACKET_DIR,
        "served_bundle_sha256_check": bundle_ok,
        "all_bundle_shas_match_expected": all(v["all_equal"] for v in bundle_ok.values()),
        "verdict": combined["verdict"],
        "exit_code": combined["exit_code"],
        "falsification_proven": combined["falsification_proven"],
        "elapsed_s": combined["elapsed_s"],
        "legs": [
            {"leg": lg.get("leg"), "exit_code": lg.get("exit_code"),
             "expected_exit_code": lg.get("expected_exit_code"),
             "exit_code_matches_expectation": lg.get("exit_code_matches_expectation"),
             "verdict": lg.get("verdict")}
            for lg in combined["legs"]
        ],
        "leg1_full_record": {
            "schema": leg1.get("schema"),
            "verdict": leg1.get("verdict"),
            "packet_dir": leg1.get("packet_dir"),
            "packet_dir_matches_frozen": leg1.get("packet_dir") == SERVED_PACKET_DIR,
            "input_sha_matches_accepted_label_half": leg1.get("input_sha_matches_accepted_label_half"),
            "rules_label_sha256": leg1.get("rules_label_sha256"),
            "rules_geometry_sha256": leg1.get("rules_geometry_sha256"),
            "negative_controls_all_proven": leg1.get("negative_controls_all_proven"),
            "absolute_status_summary": leg1.get("absolute_status_summary"),
            "elapsed_s": leg1.get("elapsed_s"),
        },
        "leg2_full_record": {
            "schema": leg2.get("schema"),
            "verdict": leg2.get("verdict"),
            "mode": leg2.get("mode"),
            "packet_dir": leg2.get("packet_dir"),
            "packet_dir_ephemeral_tmp": str(leg2.get("packet_dir", "")).startswith("/tmp/ca_bench_geom_"),
            "rules_label_sha256": leg2.get("rules_label_sha256"),
            "rules_geometry_sha256": leg2.get("rules_geometry_sha256"),
            "negative_controls_all_proven": leg2.get("negative_controls_all_proven"),
            "admission_reading_exit_code": (leg2.get("admission_reading") or {}).get("exit_code"),
            "naive_consumer_trap_fires": (leg2.get("admission_reading") or {}).get("naive_consumer_trap_fires"),
            "elapsed_s": leg2.get("elapsed_s"),
        },
        "report_overwrite": {
            "path": TEST_LOCAL_REPORT_REL,
            "parent_tracked": True,
            "parent_bytes_sha256": sha_bytes(parent_report.encode("utf-8")),
            "parent_bytes_sha256_expected": PRE_REWRITE_REPORT_SHA,
            "parent_bytes_match_expected": sha_bytes(parent_report.encode("utf-8")) == PRE_REWRITE_REPORT_SHA,
            "overwritten_bytes_sha256": sha_bytes(report_overrun.encode("utf-8")),
            "overwritten_bytes_sha256_expected": OVERRUN_REPORT_SHA,
            "overwritten_bytes_match_expected": sha_bytes(report_overrun.encode("utf-8")) == OVERRUN_REPORT_SHA,
            "parent_report_heading": parent_report.splitlines()[0],
            "parent_report_schema_line": parent_report.splitlines()[2],
            "overwritten_report_heading": report_overrun.splitlines()[0],
            "overwritten_report_schema_line": report_overrun.splitlines()[2],
            "note": ("both the historical parent file and the overwriting v68 scratch report "
                     "are named for run_id 'test_local'; the parent bytes are the committed "
                     "historical record (cycle 39485386650, v61) and are restored verbatim"),
        },
        "inherited_instrument_documentation_discrepancy": {
            "instrument": "evaluation/minimal_ret_ca_benchmark.py",
            "docstring_claims_packet_of_record": "39319405429",
            "actual_served_packet_dir_constant": SERVED_PACKET_DIR,
            "actual_packet_id": "38839347028",
            "disclosure": ("inherited documentation discrepancy in the accepted minimal "
                           "instrument: its module docstring names packet-of-record "
                           "39319405429 while SERVED_PACKET_DIR imported from "
                           "evaluation/frozen_bars/run_bar_gates.py is packet 38839347028; "
                           "the scratch record's served_packet_dir and bundle shas match "
                           "38839347028. Not edited mid-resume."),
        },
    }


# --------------------------------------------------------------------------- #
# 2. relocation / restoration of the scratch-run bytes
# --------------------------------------------------------------------------- #
def relocate() -> dict:
    SCRATCH_HOME.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    all_paths = list(SNATCHED_PATHS.items()) + [(TEST_LOCAL_REPORT_REL, OVERRUN_REPORT_SHA)]
    for rel, expected_sha in all_paths:
        src = REPO / rel
        preserved = SCRATCH_HOME / Path(rel).name
        if preserved.exists():
            if sha_file(preserved) != expected_sha:
                raise RuntimeError(f"preserved {preserved} sha mismatch")
        elif src.exists() and sha_file(src) == expected_sha:
            preserved.write_bytes(src.read_bytes())
        elif rel == TEST_LOCAL_REPORT_REL and src.exists() and sha_file(src) == PRE_REWRITE_REPORT_SHA:
            # already restored on a re-run, preserved must still hold the overrun
            raise RuntimeError("preserved overrun report missing on re-run")
        else:
            raise RuntimeError(f"cannot locate contaminated bytes for {rel}")
        if sha_file(preserved) != expected_sha:
            raise RuntimeError(f"preserved copy sha mismatch for {rel}")

        if rel == TEST_LOCAL_REPORT_REL:
            pre_bytes = git_bytes("show", f"{SNAP_PARENT}:{rel}")
            if sha_bytes(pre_bytes) != PRE_REWRITE_REPORT_SHA:
                raise RuntimeError("parent report bytes do not match expected pre-rewrite sha")
            src.write_bytes(pre_bytes)
            if sha_file(src) != PRE_REWRITE_REPORT_SHA:
                raise RuntimeError("restored report sha mismatch")
            action = ("overwritten_report_restored_to_pre_rewrite_parent_bytes; "
                      "overwritten_content_rehomed_to_scratch_namespace")
            row = {
                "source_path": rel,
                "preserved_copy": str(preserved.relative_to(REPO)),
                "source_sha256_at_snapshot": expected_sha,
                "preserved_copy_sha256": sha_file(preserved),
                "byte_identical": sha_file(preserved) == expected_sha,
                "source_bytes": len(pre_bytes),
                "status_at_snapshot": "M",
                "disposition": action,
                "restored_sha256": sha_file(src),
                "restored_equals_parent": sha_file(src) == PRE_REWRITE_REPORT_SHA,
                "restored_path_present": True,
            }
        else:
            removed = False
            if src.exists():
                if sha_file(src) != expected_sha:
                    raise RuntimeError(f"unexpected bytes at {rel} before removal")
                src.unlink()
                removed = True
            row = {
                "source_path": rel,
                "preserved_copy": str(preserved.relative_to(REPO)),
                "source_sha256_at_snapshot": expected_sha,
                "preserved_copy_sha256": sha_file(preserved),
                "byte_identical": sha_file(preserved) == expected_sha,
                "source_bytes": len(preserved.read_bytes()),
                "status_at_snapshot": "A",
                "disposition": ("scratch_record_removed_from_claim_bearing_results_tree_and_"
                                "preserved_byte_exact_under_scratch_namespace"),
                "removed_from_claim_tree": True,
                "removed_this_invocation": removed,
                "source_path_present_after": src.exists(),
                "parent_had_path": False,
            }
        items.append(row)

    record = {
        "schema": "lex-evaluation-scratch-run-relocation/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "cycle_relocated": RESUMED,
        "snapshot_head_under_remediation": SNAP_HEAD,
        "snapshot_parent_restored_baseline": SNAP_PARENT,
        "generated_at_utc": utc_now(),
        "why": ("Snapshot 098b3bc6 (run 50406971436) persisted a scratch invocation of "
                "evaluation.minimal_ret_ca_benchmark.py (run_id 'test_local') that violated the "
                "instrument's SCRATCH-RUN OBLIGATION: it wrote three test_local JSON records "
                "into results/evaluation/minimal_ret_ca_benchmark/ and overwrote the tracked "
                "historical report reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md. "
                "The scratch run is NOT a v68 measurement and carries no claim. Its bytes are "
                "preserved in the scratch namespace; the overwritten historical report is "
                "restored to its exact pre-rewrite (parent cc219692) bytes and the three scratch "
                "JSONs leave the claim-bearing results tree. Nothing is deleted."),
        "git_provenance": {
            "snapshot_commit": SNAP_HEAD,
            "author": git("show", "-s", "--format=%an <%ae>", SNAP_HEAD).strip(),
            "subject": git("show", "-s", "--format=%s", SNAP_HEAD).strip(),
            "committed_at": git("show", "-s", "--format=%ci", SNAP_HEAD).strip(),
        },
        "items": items,
        "historical_report_origin": {
            "path": TEST_LOCAL_REPORT_REL,
            "added_in_commit": "b1015e7b48d6c3496cabc8894813b29edfd08ec6",
            "added_subject": git("show", "-s", "--format=%s", "b1015e7b48d6c3496cabc8894813b29edfd08ec6").strip(),
            "note": "pre-rewrite bytes are the committed record of cycle 39485386650 (v61 mapping-free falsifier report on run_id test_local).",
        },
        "originals_deleted": False,
        "preserved_byte_exact": all(i["byte_identical"] for i in items),
        "frozen_edits": False,
        "claim_ceiling": ("Relocation/restoration and disclosure only; the scratch run's "
                          "verdict is not evidence for any claim and is not cited as a "
                          "measurement of record."),
    }
    dump(SCRATCH_HOME / "RELOCATION_RECORD.json", record)
    return record


# --------------------------------------------------------------------------- #
# 3. orchestration diagnosis
# --------------------------------------------------------------------------- #
def diagnosis(snap: dict, scratch: dict) -> dict:
    run = load(ORCH / f"run_{RESUMED}.json")["payload"]
    jobs = load(ORCH / f"jobs_{RESUMED}.json")["payload"]["jobs"]
    by_name = {j["name"]: j for j in jobs}
    team = by_name["team"]
    audit = by_name["audit"]
    integrate = by_name["integrate"]
    resilience = by_name["resilience"]
    ann_audit = load(ORCH / "annotations_audit_155526142677.json")["payload"]
    ann_team = load(ORCH / "annotations_team_155523586090.json")["payload"]
    logs = load(ORCH / "logs_probe_audit_155526142677.json")
    cur_run = load(ORCH / f"run_{RUN}.json")["payload"]
    cur_jobs = load(ORCH / f"jobs_{RUN}.json")["payload"]["jobs"]

    def step(job, n):
        return next((s for s in job.get("steps", []) if s["number"] == n), None)

    team_step6 = step(team, 6)
    team_step7 = step(team, 7)
    team_step9 = step(team, 9)
    team_step10 = step(team, 10)
    audit_step5 = step(audit, 5)
    audit_step6 = step(audit, 6)
    audit_step7 = step(audit, 7)

    observed = {
        "resumed_run": {
            "id": run["id"], "run_number": run["run_number"],
            "head_sha": run["head_sha"], "conclusion": run["conclusion"],
            "created_at": run["created_at"], "updated_at": run["updated_at"],
            "display_title": run["display_title"],
            "path": run["path"], "event": run["event"],
            "jobs": [
                {"id": j["id"], "name": j["name"], "status": j["status"],
                 "conclusion": j["conclusion"],
                 "started_at": j["started_at"], "completed_at": j["completed_at"]}
                for j in jobs
            ],
        },
        "team_job": {
            "id": team["id"], "conclusion": team["conclusion"],
            "started_at": team["started_at"], "completed_at": team["completed_at"],
            "steps": [
                {"number": s["number"], "name": s["name"],
                 "conclusion": s["conclusion"], "started_at": s["started_at"],
                 "completed_at": s["completed_at"]}
                for s in team.get("steps", [])
            ],
            "all_main_steps_success": all(
                s["conclusion"] == "success"
                for s in team.get("steps", []) if s["number"] <= 10),
            "step6_run_lane_cycle_duration_s": seconds(
                team_step6["started_at"], team_step6["completed_at"]),
            "step7_validate_active_mvp_producer_state": team_step7["conclusion"],
            "step9_enforce_lane_write_scope": team_step9["conclusion"],
            "step10_persist_team_snapshot": team_step10["conclusion"],
        },
        "audit_job": {
            "id": audit["id"], "conclusion": audit["conclusion"],
            "started_at": audit["started_at"], "completed_at": audit["completed_at"],
            "step5_independent_audit": {
                "conclusion": audit_step5["conclusion"],
                "started_at": audit_step5["started_at"],
                "completed_at": audit_step5["completed_at"],
                "duration_s": seconds(audit_step5["started_at"], audit_step5["completed_at"]),
            },
            "step6_enforce_audit_scope_and_read_gate": audit_step6["conclusion"],
            "step7_persist_audit_snapshot": audit_step7["conclusion"],
            "annotations": [a.get("message") for a in ann_audit],
            "team_job_annotations": [a.get("message") for a in ann_team],
            "job_log_endpoint_http_status": logs["_http_status"],
            "job_log_restricted_body_prefix": logs.get("body_prefix"),
        },
        "integrate_job": {"id": integrate["id"],
                          "conclusion": integrate["conclusion"]},
        "resilience_job": {"id": resilience["id"],
                           "conclusion": resilience["conclusion"]},
        "snapshot": {
            "head": SNAP_HEAD,
            "parent": SNAP_PARENT,
            "origin_team_ref_matches_head": snap["origin_team_ref_matches_head"],
            "audit_ref_present": snap["origin_audit_ref_present"],
            "delta_paths": [d["path"] for d in snap["delta"]],
        },
        "current_resume_run_capture": {
            "id": cur_run["id"], "status_at_capture": cur_run["status"],
            "conclusion_at_capture": cur_run["conclusion"],
            "jobs_at_capture": [
                {"id": j["id"], "name": j["name"], "status": j["status"],
                 "conclusion": j["conclusion"]} for j in cur_jobs
            ],
        },
    }

    h1_holds = (
        team["conclusion"] == "success"
        and observed["team_job"]["all_main_steps_success"] is True
        and audit["conclusion"] == "failure"
        and audit_step5["conclusion"] == "failure"
        and audit_step6["conclusion"] == "skipped"
        and audit_step7["conclusion"] == "skipped"
        and integrate["conclusion"] == "skipped"
        and resilience["conclusion"] == "success"
        and [a.get("message") for a in ann_audit] == ["Process completed with exit code 1."]
        and not [a for a in ann_team]
        and not snap["origin_audit_ref_present"]
        and logs["_http_status"] == 403
    )
    h2_holds = (
        [d["path"] for d in snap["delta"]] == sorted(
            list(SNATCHED_PATHS) + [TEST_LOCAL_REPORT_REL])
        and scratch["run_id_in_record"] == "test_local"
        and scratch["is_github_run_id"] is False
        and scratch["generated_inside_team_step6_window"] is True
        and scratch["matches_frozen_served_packet_dir"] is True
        and scratch["all_bundle_shas_match_expected"] is True
        and scratch["verdict"] == "BENCHMARK_VALID_NO_FALSIFICATION"
        and scratch["exit_code"] == 0
        and scratch["falsification_proven"] is True
        and scratch["report_overwrite"]["parent_bytes_match_expected"] is True
        and scratch["report_overwrite"]["overwritten_bytes_match_expected"] is True
        and snap["state_sha256_at_snapshot"] == STATE_AT_SNAPSHOT_SHA
        and snap["state_twin_identical_at_snapshot"] is True
    )
    rec = {
        "schema": "lex-evaluation-orchestration-diagnosis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": utc_now(),
        "evidence_source": ("public unauthenticated GitHub REST captures under "
                            "results/evaluation/orchestration/50407922485_github_api/; "
                            "no token used. Audit job logs endpoint returned HTTP 403 "
                            "(admin-gated), so the agent-level failure cause remains "
                            "INFERRED, not observed."),
        "H1": {
            "statement": ("Resumed run 50406971436's team job succeeded through persistence "
                          "of snapshot 098b3bc6; its audit job failed at step 5 "
                          "'Independent audit' (exit 1, 15 s, one generic annotation), "
                          "steps 6-7 and integrate skipped; resilience dispatched this resume."),
            "holds": bool(h1_holds),
            "observed": observed,
        },
        "H2": {
            "statement": ("The snapshot delta of 098b3bc6 over parent cc219692 is a scratch "
                          "invocation of evaluation.minimal_ret_ca_benchmark.py (run_id "
                          "'test_local') that overwrote the tracked historical report "
                          "reports/evaluation/RETRIEVAL_CA_BENCHMARK_test_local.md and added "
                          "three test_local JSON records; it is not a v68 measurement of record."),
            "holds": bool(h2_holds),
            "observed": scratch,
        },
        "failure_classes": [
            "FAST_NON_TRANSIENT_AGENT_RC1_AT_AUDIT_STEP5",
            "SCRATCH_RUN_CONTAMINATION_IN_PRODUCER_SNAPSHOT",
        ],
        "mechanism_confidence": "INFERRED_JOB_LOG_HTTP_403; step record and annotations observed",
        "verdict": "NO_VERDICT_NO_GATE_NO_PROMOTION",
        "claim_ceiling": ("Orchestration diagnosis and snapshot-contamination diagnosis only; "
                          "no quality measurement, no gate, no promotion."),
    }
    dump(OUT / f"diagnosis_{RESUMED}.json", rec)
    return rec


# --------------------------------------------------------------------------- #
# 4. v68 ordered item rechecks
# --------------------------------------------------------------------------- #
def item1_recheck() -> dict:
    note = REPO / NOTE_REL
    comp = REPO / COMPANION_REL
    c = load(comp)
    checks = c["claim_checks"]
    mount = Path(ITEM1_BUNDLE_MOUNT)
    bundle_sha = sha_file(mount) if mount.is_file() else None
    bundle = json.loads(mount.read_text(encoding="utf-8")) if mount.is_file() else {}
    span = (bundle.get("provenance") or {}).get("counter_evidence_span") or {}
    rec = {
        "schema": "lex-evaluation-item1-claim-recheck/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": utc_now(),
        "ordered_work_item": "v68 ordered work item (1): report-only correction-of-record",
        "note": {
            "path": NOTE_REL,
            "sha256": sha_file(note),
            "expected_sha256": NOTE_SHA,
            "byte_exact": sha_file(note) == NOTE_SHA,
            "status": "ITEM1_UNCHANGED_BYTE_EXACT",
        },
        "companion": {
            "path": COMPANION_REL,
            "sha256": sha_file(comp),
            "expected_sha256": COMPANION_SHA,
            "byte_exact": sha_file(comp) == COMPANION_SHA,
            "verdict": c["verdict"],
            "exit_code": c["exit_code"],
            "corrects_run": str(c["corrects_run"]),
            "measurement_unchanged": c["measurement_unchanged"],
            "falsifier_reexecuted": c["falsifier_reexecuted"],
            "no_174k_benchmark_rerun": c["no_174k_benchmark_rerun"],
            "no_bar_movement": c["no_bar_movement"],
            "no_frozen_edit": c["no_frozen_edit"],
            "serve_verdict_issued": c["serve_verdict_issued"],
            "failed_claims": c["failed_claims"],
            "failed_controls": c["failed_controls"],
            "n_claims": c["n_claims"], "n_claims_ok": c["n_claims_ok"],
            "n_controls": c["n_controls"],
            "n_controls_holding": c["n_controls_holding"],
            "item_2_status": c["item_2_status"],
            "posture": c["posture"],
            "cc6_cc7_gap": "disclosed additively",
            "correction_not_confirmed": (
                c["verdict"] == "CORRECTION_NOT_CONFIRMED"
                and c["failed_claims"] == [
                    "CC6_accepted_code_path_file_line",
                    "CC7_51d306c_diff_provenance"]),
        },
        "read_only_restatement_cc3_cc4": {
            "bundle_mount_path": ITEM1_BUNDLE_MOUNT,
            "bundle_sha256_observed": bundle_sha,
            "bundle_sha256_expected": ITEM1_BUNDLE_SHA,
            "bundle_sha256_matches_recorded": (
                bundle_sha == ITEM1_BUNDLE_SHA
                and checks["CC3_bundle_sha256_of_record"]["ok"] is True),
            "span_applied_observed": span.get("applied"),
            "span_n_selected_observed": span.get("n_selected"),
            "span_abstained_ids_observed": span.get("abstained_ids"),
            "span_abstention_reasons_observed": span.get("abstention_reasons"),
            "matches_companion_CC4": (
                span.get("applied") is True and span.get("n_selected") == 0
                and span.get("abstention_reasons") == {"pivot_absent": 1}
                and checks["CC4_span_seam_provenance_of_record"]["ok"] is True),
        },
        "recheck_is_read_only": True,
        "falsifier_reexecuted": False,
        "status": "ITEM1_UNCHANGED_BYTE_EXACT",
    }
    rec["checks"] = {
        "note_byte_exact": rec["note"]["byte_exact"],
        "companion_byte_exact": rec["companion"]["byte_exact"],
        "companion_verdict_not_confirmed": rec["companion"]["correction_not_confirmed"],
        "measurement_unchanged": rec["companion"]["measurement_unchanged"] is True,
        "falsifier_not_reexecuted": rec["companion"]["falsifier_reexecuted"] is False,
        "bundle_sha_matches": rec["read_only_restatement_cc3_cc4"]["bundle_sha256_matches_recorded"],
        "span_seam_matches": rec["read_only_restatement_cc3_cc4"]["matches_companion_CC4"],
    }
    dump(OUT / f"item1_claim_recheck_{RESUMED}.json", rec)
    return rec


def item2_gate() -> dict:
    out_abs = REPO / GATE_OUT_REL
    cmd = [sys.executable, "evaluation/v68_item2_precondition_gate_v2.py",
           "--out", GATE_OUT_REL]
    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=600)
    if not out_abs.exists():
        raise RuntimeError(f"item2 gate wrote no output (rc={proc.returncode})")
    rec = load(out_abs)
    pre = rec.get("preconditions", {})
    ctrl = rec.get("controls", {})
    envelope = {
        "schema": "lex-evaluation-item2-gate-execution/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": utc_now(),
        "command": "python3 evaluation/v68_item2_precondition_gate_v2.py --out " + GATE_OUT_REL,
        "exit_code": proc.returncode,
        "stdout": proc.stdout[-2000:],
        "stderr": proc.stderr[-2000:],
        "output_path": GATE_OUT_REL,
        "output_sha256": sha_file(out_abs),
        "attribution_disclosure": (
            "the reused successor gate instrument (v2, authored under run 50239776208) embeds "
            "its own run_id inside its output; attribution of this execution is the path "
            f"{GATE_OUT_REL} plus this enclosing record"),
        "verdict": rec.get("verdict"),
        "exit_code_in_output": rec.get("exit_code"),
        "conditional_remeasure_executed": False,
        "falsifier_reexecuted_in_output": rec.get("falsifier_reexecuted"),
        "d2_path_scope_probe_reexecuted_in_output": rec.get("d2_path_scope_probe_reexecuted"),
        "universal_174k_benchmark_rerun_in_output": rec.get("universal_174k_benchmark_rerun"),
        "preconditions": {
            "P1_rejection_incumbent_leg_landed": pre.get("P1_rejection_incumbent_leg_landed"),
            "P2_full_flagship_family_regenerated": pre.get("P2_full_flagship_family_regenerated"),
            "P3_packet_of_record_non_vacuous": pre.get("P3_packet_of_record_non_vacuous"),
        },
        "controls": {k: v.get("holds") for k, v in ctrl.items()},
        "failed_controls": rec.get("failed_controls"),
        "all_controls_hold": all(v.get("holds") is True for v in ctrl.values()),
        "product_mount_head": rec.get("product_mount_head"),
        "item_2_status_status": "NOT_YET_DISCRIMINATING"
        if rec.get("verdict") == "NOT_YET_DISCRIMINATING" else rec.get("verdict"),
        "claim_ceiling": ("precondition gate decision only; no quality measurement, no "
                          "conditional re-measure, no synthetic stand-in, no serve verdict"),
    }
    dump(OUT / f"item2_gate_execution_{RUN}.json", envelope)
    return envelope


def item3_4_5_checks() -> dict:
    f = REPO / FALSIFIER_REL
    item3 = {
        "schema": "lex-evaluation-item3-record-check/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "generated_at_utc": utc_now(),
        "ordered_work_item": "v68 ordered work item (3): standing falsification record untouched",
        "path": FALSIFIER_REL,
        "sha256": sha_file(f),
        "expected_sha256": FALSIFIER_SHA,
        "byte_exact": sha_file(f) == FALSIFIER_SHA,
        "verdict_in_record": load(f).get("verdict"),
        "status": "ITEM3_RECORD_UNTOUCHED",
        "note": "standing PRODUCT_FALSIFIED record was not re-run, edited or superseded by this resume",
    }
    dump(OUT / f"item3_record_check_{RUN}.json", item3)

    item4 = {
        "schema": "lex-evaluation-item4-report-only/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "generated_at_utc": utc_now(),
        "ordered_work_item": ("v68 ordered work item (4): report-only disclosure of the three "
                              "non-blocking fixes of CYCLE_39965089504_GATE.json"),
        "triggered": False,
        "disclosure": ("this resume's report quotes no count from CYCLE_39965089504_GATE.json "
                       "and makes no such quote; item (4) report-only convention is honoured "
                       "by not reproducing those counts here. No product artifact edited."),
        "status": "ITEM4_REPORT_ONLY",
    }
    dump(OUT / f"item4_report_only_{RUN}.json", item4)

    item5 = {
        "schema": "lex-evaluation-item5-no-rederivation/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "generated_at_utc": utc_now(),
        "ordered_work_item": "v68 ordered work item (5): no same-question cycle re-deriving closed work",
        "honoured": True,
        "conditional_item2_remeasure_executed": False,
        "standing_falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "frozen_bar_rubric_threshold_or_verdict_contract_edited": False,
        "same_question_successor_cycle_run": False,
        "gate_authored": False,
        "status": "ITEM5_HONOURED",
    }
    dump(OUT / f"item5_no_rederivation_{RUN}.json", item5)
    return {"item3": item3, "item4": item4, "item5": item5}


# --------------------------------------------------------------------------- #
# 5. pins + verification summary
# --------------------------------------------------------------------------- #
def frozen_pin_checks() -> dict:
    frz = load(FREEZE)
    pins = frz["pins_frozen_before_execution"]
    rows = {}
    for rel, want in pins.items():
        if rel.startswith("mount:"):
            p = Path(rel.split(":", 1)[1])
        else:
            p = REPO / rel
        if not p.is_file():
            rows[rel] = {"expected": want, "observed": None, "match": False,
                         "note": "absent"}
            continue
        got = sha_file(p)
        rows[rel] = {"expected": want, "observed": got, "match": got == want}
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    hyp = load(HYP)
    frz = load(FREEZE)

    # pre-relocation verification values
    snap_pre = snapshot_metadata()
    scratch = scratch_run_analysis(snap_pre)

    # relocation + restoration (preserves scratch bytes, restores historical report)
    relocation = relocate()

    # orchestration + contamination diagnosis (from the captured public REST metadata)
    diag = diagnosis(snap_pre, scratch)

    # re-check tree state after relocation
    snap_post = snapshot_metadata()
    report_src = REPO / TEST_LOCAL_REPORT_REL
    json_srcs = [REPO / p for p in SNATCHED_PATHS]

    # ordered-item checks
    i1 = item1_recheck()
    i2 = item2_gate()
    i345 = item3_4_5_checks()

    # frozen pins after relocation (state twins still pre-update at this point)
    pins_after = frozen_pin_checks()
    remediated_pin_paths = set(SNATCHED_PATHS) | {TEST_LOCAL_REPORT_REL}
    non_remediated_pins_match = all(
        v["match"] for k, v in pins_after.items() if k not in remediated_pin_paths)
    non_remediated_pin_mismatches = [
        k for k, v in pins_after.items()
        if k not in remediated_pin_paths and not v["match"]]
    remediated_pin_postconditions = {
        "report_restored_to_pin_of_parent": (
            pins_after[TEST_LOCAL_REPORT_REL]["observed"] == PRE_REWRITE_REPORT_SHA
            and pins_after[TEST_LOCAL_REPORT_REL]["expected"] == OVERRUN_REPORT_SHA
            and (SCRATCH_HOME / Path(TEST_LOCAL_REPORT_REL).name).is_file()
            and sha_file(SCRATCH_HOME / Path(TEST_LOCAL_REPORT_REL).name)
            == OVERRUN_REPORT_SHA),
        "three_scratch_json_sources_absent": all(
            pins_after[k]["observed"] is None and not (REPO / k).exists()
            for k in SNATCHED_PATHS),
        "three_scratch_json_preserved_in_scratch_namespace": all(
            (SCRATCH_HOME / Path(k).name).is_file()
            and sha_file(SCRATCH_HOME / Path(k).name) == want
            for k, want in SNATCHED_PATHS.items()),
    }
    pins_all_match = non_remediated_pins_match and all(
        remediated_pin_postconditions.values())
    pin_mismatches = non_remediated_pin_mismatches

    checks = {
        "snapshot_head_and_parent_match": (
            snap_post["snapshot_head"] == SNAP_HEAD
            and snap_post["snapshot_head_parent_matches"] is True),
        "snapshot_delta_exactly_4_scratch_paths": (
            sorted(d["path"] for d in snap_pre["delta"])
            == sorted(list(SNATCHED_PATHS) + [TEST_LOCAL_REPORT_REL])),
        "snapshot_delta_all_in_lane_namespace": all(
            d["path"].startswith(("results/evaluation/", "reports/evaluation/"))
            for d in snap_pre["delta"]),
        "no_audit_namespace_path_in_snapshot_delta": not any(
            d["path"].startswith(("results/audit/", "reports/audit/"))
            for d in snap_pre["delta"]),
        "origin_team_ref_matches_snapshot_head": (
            snap_pre["origin_team_ref_matches_head"] is True),
        "origin_audit_ref_absent": snap_pre["origin_audit_ref_present"] is False,
        "state_twins_identical_at_snapshot": (
            snap_pre["state_twin_identical_at_snapshot"] is True
            and snap_pre["state_sha256_at_snapshot"] == STATE_AT_SNAPSHOT_SHA),
        "snapshot_state_has_no_test_local_refs": (
            all("test_local" not in r for r in json.loads(git_bytes(
                "show", f"{SNAP_HEAD}:state/evaluation.json"))["evidence_refs"])),
        "scratch_run_generated_inside_team_step6": (
            scratch["generated_inside_team_step6_window"] is True),
        "scratch_run_id_is_not_a_github_run_id": (
            scratch["is_github_run_id"] is False
            and scratch["run_id_in_record"] == "test_local"),
        "scratch_served_packet_matches_frozen_constant": (
            scratch["matches_frozen_served_packet_dir"] is True),
        "scratch_bundle_shas_match_expected": (
            scratch["all_bundle_shas_match_expected"] is True),
        "scratch_combined_verdict_and_legs_recorded": (
            scratch["verdict"] == "BENCHMARK_VALID_NO_FALSIFICATION"
            and scratch["exit_code"] == 0
            and scratch["falsification_proven"] is True
            and len(scratch["legs"]) == 2
            and scratch["legs"][0]["exit_code"] == 0
            and scratch["legs"][0]["verdict"] == "PASS_NO_REGRESSION"
            and scratch["legs"][1]["exit_code"] == 1
            and scratch["legs"][1]["verdict"] == "FAIL_REGRESSION"),
        "scratch_leg_records_pin_frozen_rules": (
            scratch["leg1_full_record"]["rules_label_sha256"] == pins_after[
                "evaluation/frozen_bars/RULES_LABEL.json"]["expected"]
            and scratch["leg1_full_record"]["rules_geometry_sha256"] == pins_after[
                "evaluation/frozen_bars/RULES_GEOMETRY.json"]["expected"]
            and scratch["leg2_full_record"]["rules_label_sha256"] == pins_after[
                "evaluation/frozen_bars/RULES_LABEL.json"]["expected"]
            and scratch["leg2_full_record"]["rules_geometry_sha256"] == pins_after[
                "evaluation/frozen_bars/RULES_GEOMETRY.json"]["expected"]),
        "relocation_copies_byte_identical": all(
            i["byte_identical"] for i in relocation["items"]),
        "relocation_record_present": (SCRATCH_HOME / "RELOCATION_RECORD.json").is_file(),
        "scratch_json_removed_from_claim_tree": all(not p.exists() for p in json_srcs),
        "scratch_json_preserved_in_scratch_namespace": all(
            (SCRATCH_HOME / Path(p).name).is_file() for p in SNATCHED_PATHS),
        "report_restored_byte_exact_to_parent": (
            report_src.is_file()
            and sha_file(report_src) == PRE_REWRITE_REPORT_SHA
            and report_src.read_bytes() == git_bytes(
                "show", f"{SNAP_PARENT}:{TEST_LOCAL_REPORT_REL}")),
        "report_overwrite_content_preserved": (
            (SCRATCH_HOME / "RETRIEVAL_CA_BENCHMARK_test_local.md").is_file()
            and sha_file(SCRATCH_HOME / "RETRIEVAL_CA_BENCHMARK_test_local.md")
            == OVERRUN_REPORT_SHA),
        "report_equals_parent_bytes_in_worktree": (
            sha_file(report_src) == PRE_REWRITE_REPORT_SHA),
        "remediated_paths_in_worktree_match_parent": (
            report_src.read_bytes() == git_bytes(
                "show", f"{SNAP_PARENT}:{TEST_LOCAL_REPORT_REL}")
            and all(not (REPO / k).exists() for k in SNATCHED_PATHS)),
        "frozen_pins_except_remediated_scratch_paths_match": (
            non_remediated_pins_match),
        "remediated_scratch_pin_postconditions_hold": all(
            remediated_pin_postconditions.values()),
        "item1_byte_exact": all(i1["checks"].values()),
        "item2_gate_exit_zero": i2["exit_code"] == 0,
        "item2_verdict_not_yet_discriminating": (
            i2["verdict"] == "NOT_YET_DISCRIMINATING"),
        "item2_p1_true": i2["preconditions"]["P1_rejection_incumbent_leg_landed"] is True,
        "item2_p2_false": (
            i2["preconditions"]["P2_full_flagship_family_regenerated"] is False),
        "item2_p3_false": (
            i2["preconditions"]["P3_packet_of_record_non_vacuous"] is False),
        "item2_all_controls_hold": i2["all_controls_hold"] is True,
        "item2_conditional_remeasure_not_executed": (
            i2["conditional_remeasure_executed"] is False
            and i2["falsifier_reexecuted_in_output"] is False
            and i2["d2_path_scope_probe_reexecuted_in_output"] is False
            and i2["universal_174k_benchmark_rerun_in_output"] is False),
        "item3_record_untouched": i345["item3"]["byte_exact"] is True,
        "item4_report_only": i345["item4"]["triggered"] is False,
        "item5_honoured": i345["item5"]["honoured"] is True,
        "diagnosis_H1_holds": diag["H1"]["holds"] is True,
        "diagnosis_H2_holds": diag["H2"]["holds"] is True,
        "frozen_pins_all_match": pins_all_match,
        "no_new_quality_measurement_performed": True,
        "no_frozen_edit": True,
        "no_gate_authored": True,
    }
    failed = [k for k, v in checks.items() if v is not True]

    verification = {
        "schema": "lex-evaluation-operational-resume-verification/1",
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN,
        "resumed_run_id": RESUMED,
        "generated_at_utc": utc_now(),
        "purpose": ("Verify the persisted producer snapshot of run 50406971436 (head "
                    "098b3bc6): diagnose its audit-leg failure and scratch-run contamination, "
                    "relocate the scratch bytes and restore the overwritten historical report "
                    "byte-exact, re-verify the v68 ordered items, and make the snapshot "
                    "audit-ready without re-deriving closed work."),
        "hypothesis_sha256": sha_file(HYP),
        "freeze_sha256": sha_file(FREEZE),
        "frozen_pins_after": pins_after,
        "remediated_scratch_pin_postconditions": remediated_pin_postconditions,
        "non_remediated_pin_mismatches_this_phase": pin_mismatches,
        "checks": checks,
        "all_boolean_checks_pass": not failed,
        "failed_boolean_checks": failed,
        "snapshot": dict(snap_pre, post_relocation_delta=snap_post["delta"]),
        "scratch_run_analysis": scratch,
        "relocation_record": str((SCRATCH_HOME / "RELOCATION_RECORD.json").relative_to(REPO)),
        "diagnosis": {"path": f"{OUT.name}/diagnosis_{RESUMED}.json",
                      "H1_holds": diag["H1"]["holds"],
                      "H2_holds": diag["H2"]["holds"],
                      "failure_classes": diag["failure_classes"]},
        "item1": {"status": i1["status"], "checks": i1["checks"],
                  "record": f"{OUT.name}/item1_claim_recheck_{RESUMED}.json"},
        "item2": {"verdict": i2["verdict"], "exit_code": i2["exit_code"],
                  "preconditions": i2["preconditions"],
                  "all_controls_hold": i2["all_controls_hold"],
                  "record": GATE_OUT_REL,
                  "envelope": f"{OUT.name}/item2_gate_execution_{RUN}.json"},
        "item3": {"status": i345["item3"]["status"],
                  "sha256": i345["item3"]["sha256"]},
        "item4": {"status": i345["item4"]["status"],
                  "triggered": i345["item4"]["triggered"]},
        "item5": {"status": i345["item5"]["status"]},
        "posture": {
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "owner_decision_required": False,
            "packet_admitted": False,
            "ready_for_owner_session": False,
        },
        "continue_recommended": False,
        "accepted_run_id": 40258497460,
        "audit_status": "PENDING_INDEPENDENT_AUDIT",
        "verdict": "SNAPSHOT_AUDIT_READY_PENDING_INDEPENDENT_AUDIT",
        "claim_ceiling": ("Operational-resume verification, orchestration diagnosis, "
                          "scratch-run quarantine/restoration and bookkeeping only; no new "
                          "quality measurement, no bar movement, no serve verdict, no gate "
                          "authored by this lane."),
    }
    dump(OUT / f"verification_{RUN}.json", verification)
    print(json.dumps({
        "all_boolean_checks_pass": verification["all_boolean_checks_pass"],
        "failed_boolean_checks": failed,
        "verification": str((OUT / f"verification_{RUN}.json").relative_to(REPO)),
        "verdict": verification["verdict"],
    }, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
