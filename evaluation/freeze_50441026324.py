#!/usr/bin/env python3
"""Freeze-first hypothesis/freeze for evaluation operational-resume run 50441026324.

Resumes the persisted producer snapshot of run 50439579123 (branch head
52673305e4725dfd748a32954ff7a6e61947912c; its commits 21590cff, c08185d8,
52673305 sit on top of the resumed base cf934155 from run 50438642752).

Writes evaluation/OPERATIONAL_RESUME_50441026324_HYPOTHESIS_V1.json and
evaluation/OPERATIONAL_RESUME_50441026324_FREEZE_V1.json BEFORE any
claim-bearing execution of this run. No frozen artifact is edited; nothing is
measured except hashes and git metadata.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50441026324"
RESUMED = "50439579123"
SNAPSHOT = "52673305e4725dfd748a32954ff7a6e61947912c"
SNAP_PARENT = "c08185d8"
SNAP_BASE = "cf93415551312c927df78bd5406d1b12cad70fba"
PRIOR_RUN = "50438642752"

PINS = {
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
    "evaluation/frozen_bars/RULES_GEOMETRY.json":
        "a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633",
    "evaluation/frozen_bars/VERDICT_CONTRACT.json":
        "b9cdb89438a8d16ee165fe2a5d73060524154d8e7ba8e0cab867e8ca17ff414c",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/v68_item2_precondition_gate_v2.py":
        "57e052d5bdacdac0611625bd8ad704144cb7a18d958cee73b80e2061a838f2ca",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json":
        "2df1311679196709c44fa9421af6480bce032e7692c8b446f53e816ae65362fb",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json":
        "775e7623bdbd54ea64dea79d16e96378d85830ba5fe915f5ade84dbd322431b6",
    "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md":
        "b10eeb3a720cd6352fbc7eabbf8d3430989b52d90193d0f948e69908ef5dc48d",
    "results/evaluation/counter_authority_falsify_v68/68.json":
        "4056768160acbbe7d113568b4e31f696a33d82bc0b16084279bfa5e3e3953f8e",
    "results/evaluation/operational_resume_50438642752/final_checks_50439579123.json":
        "4016e2225191945918086e83fa7debf0b503817cf23ac25f0040bc088d5912f6",
    "reports/evaluation/OPERATIONAL_RESUME_50438642752_AUDIT_READY.md":
        "2b68e433fe41973a2b2813657112e464a487ca8f3f3e3ffd5258bb78d8aeb010",
}

ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json", "data/evaluation/")


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pins = {rel: {"sha256": sha_file(REPO / rel), "present": (REPO / rel).is_file(),
                  "expected": exp, "match": sha_file(REPO / rel) == exp
                  if (REPO / rel).is_file() else False}
            for rel, exp in PINS.items()}
    delta = git("diff", "--name-status", f"{SNAP_BASE}..{SNAPSHOT}").splitlines()
    delta_rows = [{"status": ln.split("\t")[0], "path": ln.split("\t")[1]}
                  for ln in delta if ln.strip()]
    out_of_lane = [r["path"] for r in delta_rows
                   if not any(r["path"].startswith(a) for a in ALLOW)]

    hyp = {
        "schema": "lex-evaluation-operational-resume-hypothesis/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "frozen_at_utc": now,
        "hypothesis": (
            "The persisted producer snapshot of run 50439579123 (branch head "
            "52673305, sitting on cf934155 via 21590cff and c08185d8) is a valid, "
            "wholly lane-scoped snapshot: its delta vs cf934155 is 62 paths "
            "(60 added + 2 modified state twins) with zero out-of-lane paths, "
            "zero frozen-bar edits and no rewrite of prior claim-bearing "
            "artifacts; the state change is additive (343 -> 347 keys, "
            "1997 -> 2057 evidence_refs, no key or ref removed), twins "
            "byte-identical. Run 50439579123 failed at audit job step 5 "
            "'Independent audit' (annotation 'Process completed with exit code "
            "1.') after the team job completed every step successfully; audit "
            "steps 6/7 were skipped, integrate was skipped and resilience "
            "succeeded, with no audit branch and no gate authored. That is the "
            "recurring audit-step-5 control-plane fast-fail pattern, not a "
            "producer, write-scope or measurement defect. The snapshot's lane "
            "deliverable is intact: v68 ordered item (1) correction-of-record "
            "report is byte-stable and its factual claims (bundle sha256, "
            "provenance counter_evidence_span applied=true / n_selected=0 / "
            "pivot_absent for gr_gerichte_ERZ 2010 25, incumbent row still "
            "verified) reproduce from the accepted product mount head "
            "fe3e1030; v68 item (2) stays NOT_YET_DISCRIMINATING (P1 true, "
            "P2 false, P3 false) under the unmodified v2 gate. This resume "
            "will re-verify all preserved work, re-execute the unmodified "
            "item-(2) gate to a NEW run-scoped output path, independently "
            "re-verify the item-(1) claims against the accepted product "
            "mount/commit API, record a bounded root-cause analysis of the "
            "audit step-5 failure from committed control-plane files, and make "
            "the snapshot audit-ready with an additive twin state update."),
        "baseline": (
            "The accepted operational-resume full-battery pattern of runs "
            "50433486525 (commit 8ec7ff44) and 50439579123 (commit 52673305): "
            "public-REST orchestration diagnosis, preserve all valid work "
            "byte-exact, frozen-pin verification, unmodified item-(2) gate "
            "re-execution to a new path, additive twin state update, no "
            "falsifier/benchmark rerun, no gate authored, posture flags false."),
        "success_rule": (
            "DELIVERABLE SATISFIED IF: (a) run 50439579123's orchestration "
            "failure is recomputed from committed public-REST captures (team "
            "all-steps success, audit step 5 failure exit 1, audit steps 6/7 "
            "skipped, integrate skipped, resilience success, no audit branch, "
            "no gate authored); (b) the 52673305 snapshot delta vs cf934155 is "
            "documented (62 lane-scoped paths, 0 out-of-lane, 0 frozen touch, "
            "additive state 343->347 keys and 1997->2057 refs, twins identical, "
            "prior claim-bearing artifacts byte-stable); (c) frozen pins all "
            "match expected sha256 with zero mismatches; (d) v68 item (1) "
            "claims independently re-verified against the accepted product "
            "mount (bundle sha256 and provenance fields) and the public GitHub "
            "commit API for 51d306c; (e) v68 item (2) unmodified v2 gate "
            "re-executed to results/evaluation/v68_item2_precondition_gate/"
            "50441026324_recheck.json returning NOT_YET_DISCRIMINATING "
            "(P1 true/P2 false/P3 false) with failed_controls empty; (f) "
            "workflow state predicate, lane write-scope predicate, state-"
            "integrity gate and FULL nested evidence_refs all PASS; (g) state "
            "updated additively in both byte-identical twins, posture flags "
            "false, accepted_run_id unchanged 40258497460, no serve verdict, "
            "no human gate; (h) report + final_checks pin the final state sha."),
        "out_of_scope": [
            "no frozen bar, rubric, threshold or verdict contract edited",
            "no serve verdict issued or re-run",
            "no universal-174k benchmark rerun",
            "no re-run of the standing counter-authority falsification or any "
            "retrieval/counter-authority benchmark",
            "no re-derivation of closed v68 ordered items",
            ".github/** recorded, never edited",
            "posture flags stay FALSE; owner_decision_required stays false",
            "results/audit/** not written (no audit gate authored)",
        ],
        "pre_freeze_diagnostic_observations_disclosed": [
            "public GitHub REST (unauthenticated) run/jobs metadata for run "
            "50439579123: team success (steps 1-10 incl. Run lane cycle, "
            "Validate active MVP producer state, Clean generated junk, Enforce "
            "lane write scope, Persist team snapshot), audit failure at step 5 "
            "'Independent audit' with check-run annotation 'Process completed "
            "with exit code 1.', audit steps 6/7 skipped, integrate skipped, "
            "resilience success; job logs are HTTP 403 and were NOT read",
            "git metadata: snapshot head 52673305 == origin/cycle/core/"
            "evaluation/50439579123/team; delta vs cf934155 = 62 lane-scoped "
            "paths (60 A + 2 M state twins); state additive 343->347 keys, "
            "1997->2057 refs, no removals",
            "read-only inspection of the accepted product mount head fe3e1030: "
            "results/product/offline_slice/20261024T142517Z/rent-default."
            "bundle.json sha256 6eee1149..., provenance.counter_evidence_span "
            "applied=true, n_candidates=1, n_selected=0, abstained_ids "
            "[gr_gerichte_ERZ 2010 25], abstention_reasons {pivot_absent:1}; "
            "row gr_gerichte_ERZ 2010 25 counter_evidence_verified=true with "
            "the trilingual Graubunden letterhead; product/query/pipeline.py "
            "lines 1401-1405 call apply_verified_span_selection inside 'if "
            "adversarial_retrieval:' with no fixture_generation guard",
            "public GitHub commit API lookup of 51d306c -> full sha "
            "51d306ca4b52c6d8ea1200c306cfb33e44e487ac 'product cycle "
            "40093776552 repair 0', patch removes the 'not fixture_generation' "
            "guard on product/query/pipeline.py",
            "independent recount of content_filter-bearing bundles on the "
            "product mount: 52 (offline/rent-default 21, business-judgment-"
            "rule 10, petty-theft-dismissal 9, corporate-criminal-liability 9, "
            "server/served 3) - consistent with the accepted recheck's 52",
            "current operational-resume run 50441026324 metadata at freeze: "
            "head_sha b62e4c322d98948780b6a57571f9af4b6733ad70, created "
            "2026-12-19T04:03:07Z, status in_progress (public REST)",
        ],
    }
    frz = {
        "schema": "lex-evaluation-operational-resume-freeze/1",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "frozen_at_utc": now,
        "frozen_before_claim_bearing_execution": True,
        "snapshot_commit": SNAPSHOT,
        "snapshot_commit_short_parent": SNAP_PARENT,
        "snapshot_resumed_base_commit": SNAP_BASE,
        "snapshot_origin_ref_head_equals_local": (
            git("rev-parse", f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
            == SNAPSHOT),
        "snapshot_delta_base": SNAP_BASE,
        "snapshot_delta_path_count": len(delta_rows),
        "snapshot_delta_paths": [f'{r["status"]}\t{r["path"]}' for r in delta_rows],
        "snapshot_delta_out_of_lane_paths": out_of_lane,
        "pins": pins,
        "pins_all_match": all(v["match"] for v in pins.values()),
        "frozen_artifact_edit": False,
    }
    hpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    fpath = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    hpath.write_text(json.dumps(hyp, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    # freeze records the hypothesis sha like the prior convention
    frz["hypothesis_sha256"] = sha_file(hpath)
    fpath.write_text(json.dumps(frz, indent=1, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    print(json.dumps({
        "hypothesis": str(hpath.relative_to(REPO)),
        "hypothesis_sha256": sha_file(hpath),
        "freeze": str(fpath.relative_to(REPO)),
        "freeze_sha256": sha_file(fpath),
        "pins_all_match": frz["pins_all_match"],
        "snapshot_delta_path_count": len(delta_rows),
        "out_of_lane": out_of_lane,
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
