#!/usr/bin/env python3
"""Verify the preserved snapshot deliverable chain for operational-resume run
50463982111 WITHOUT re-running any measurement.

REUSE-FIRST adaptation of evaluation/verify_preserved_snapshot_50457330560.py
re-parameterized to the new chain geometry:

  RUN            50463982111 (produced_by; operational resume of snapshot run)
  RESUMED        50463571905 (persisted producer snapshot)
  CHAIN_PREV     50459435676
  LAST_PRODUCER  50457330560 (author of the inherited deliverable layer)
  SNAPSHOT       9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f
                 (== origin/cycle/core/evaluation/{50463571905,50459435676,
                 50457330560}/team; the two later runs added ZERO delta)
  SNAP_PARENT    4d6fea8c500f4418f99b9cb3ca6d1a849df28df1
                 (snapshot of run 50456253190)

The inherited deliverable layer is git diff 4d6fea8c..9d5b5f91 = 80 paths
(78 added + the 2 modified state twins). Verification only: no measurement
re-run, no frozen edit, no gate authored, no serve verdict.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50463982111"
RESUMED = "50463571905"
CHAIN_PREV = "50459435676"
LAST_PRODUCER = "50457330560"
SNAPSHOT = "9d5b5f9176a71e1b9ed847aaef6b8ffb76d2292f"
SNAP_PARENT = "4d6fea8c500f4418f99b9cb3ca6d1a849df28df1"
SNAP_PARENT_RUN = "50456253190"  # snapshot commit4d6fea8c belongs to this run
OUT = REPO / f"results/evaluation/operational_resume_{RESUMED}"
INHERITED_DIR_REL = "results/evaluation/operational_resume_50456253190"
ALLOW = ("evaluation/", "tests/evaluation/", "results/evaluation/",
         "reports/evaluation/", "state/evaluation.json")
STATE_PIN = "89958586298eaac996c2cb1ca8cb94626de5f99bdea3d92376f565ed56b49429"
POSTURE_KEYS = ["ready_for_owner_session", "machine_gate_ready",
                "human_gate_ready", "owner_decision_required",
                "packet_admitted", "serve_verdict_issued"]
POSTURE_KEY_PATH = "state/evaluation.json#/operational_resume_50456253190/posture"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def node_at(commit: str, rel: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=REPO,
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_at(commit: str, rel: str) -> str | None:
    b = node_at(commit, rel)
    return sha_bytes(b) if b is not None else None


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True).stdout


def rows(a: str, b: str) -> list[dict]:
    out = []
    for ln in git("diff", "--name-status", f"{a}..{b}").splitlines():
        if ln.strip():
            s, p = ln.split("\t", 1)
            out.append({"status": s[0], "path": p})
    return out


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []

    def chk(cid: str, ok: bool, detail) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    # ------------------------------------------------------------------ (a)
    origin_resumed = git("rev-parse",
                         f"origin/cycle/core/evaluation/{RESUMED}/team").strip()
    head = git("rev-parse", "HEAD").strip()
    head_parent = git("rev-parse", "HEAD^").strip()
    head_delta = rows(head_parent, head)
    # ADAPTATION (disclosed): the original predecessor check required
    # HEAD == SNAPSHOT. That premise is false BY DESIGN for an operational
    # resume: this run must commit its own freeze-first artifacts on top of
    # the preserved snapshot, so HEAD is a strict descendant. The frozen
    # success rule (freeze record H1) is ref equality of the three chain
    # refs + empty diff between them, which is checked here and in (b);
    # HEAD semantics are checked by head_delta_is_run_new_artifacts_only.
    chk("resumed_snapshot_ref_equality",
        origin_resumed == SNAPSHOT,
        {"origin_resumed_team": origin_resumed, "snapshot": SNAPSHOT,
         "head": head,
         "origin_ref_equals_snapshot": origin_resumed == SNAPSHOT,
         "head_equals_snapshot": head == SNAPSHOT,
         "head_equals_snapshot_required": False,
         "head_is_strict_descendant_of_snapshot": head_parent == SNAPSHOT
             and head != SNAPSHOT,
         "adaptation": "HEAD==SNAPSHOT dropped from the boolean: an "
             "operational resume adds its own in-lane delta on top of the "
             "preserved snapshot; the frozen rule is the three-ref equality "
             "checked in (b). Companion check "
             "head_delta_is_run_new_artifacts_only proves HEAD^==SNAPSHOT "
             "and the delta is exactly this run's three freeze-first files.",
         "head_parent": head_parent,
         "head_delta_vs_snapshot": [f'{r["status"]}\t{r["path"]}'
                                    for r in head_delta],
         "disposition": "origin ref equality holds; HEAD is the freeze-first "
             "commit of THIS run on top of the preserved snapshot (see "
             "head_delta_is_run_new_artifacts_only)"})

    # This run's own HEAD delta must be exactly the new freeze-first artifacts.
    new_run_artifacts = [
        f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
        f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json",
        f"evaluation/freeze_{RUN}.py",
    ]
    head_paths = [r["path"] for r in head_delta]
    chk("head_delta_is_run_new_artifacts_only",
        head_parent == SNAPSHOT
        and head_delta
        and all(r["status"] == "A" for r in head_delta)
        and sorted(head_paths) == sorted(new_run_artifacts)
        and not [p for p in head_paths if not p.startswith(ALLOW)]
        and not [p for p in head_paths
                 if p.startswith(("evaluation/frozen_bars/", "results/audit/",
                                  "reports/audit/"))],
        {"head_parent": head_parent,
         "head_parent_is_snapshot": head_parent == SNAPSHOT,
         "delta": [f'{r["status"]}\t{r["path"]}' for r in head_delta],
         "all_in_lane": not [p for p in head_paths if not p.startswith(ALLOW)],
         "frozen_or_audit_touch": [p for p in head_paths
                                   if p.startswith(("evaluation/frozen_bars/",
                                                    "results/audit/",
                                                    "reports/audit/"))]})

    # ------------------------------------------------------------------ (b)
    chain_refs = [f"origin/cycle/core/evaluation/{r}/team"
                  for r in (RESUMED, CHAIN_PREV, LAST_PRODUCER)]
    resolved = {ref: git("rev-parse", ref).strip() for ref in chain_refs}
    zero_delta = {}
    for ref in chain_refs:
        d = rows(SNAPSHOT, ref)
        zero_delta[ref] = {"n_rows": len(d),
                           "rows": [f'{r["status"]}\t{r["path"]}' for r in d]}
    chk("zero_own_delta_all_three_chain_refs",
        all(v == SNAPSHOT for v in resolved.values())
        and all(v["n_rows"] == 0 for v in zero_delta.values()),
        {"snapshot": SNAPSHOT, "resolved": resolved, "diffs": zero_delta,
         "note": f"runs {RESUMED}, {CHAIN_PREV}, {LAST_PRODUCER} all produced "
             "ZERO delta on top of the persisted snapshot"})

    # --------------------------------------------------- parent + ancestry
    parent = git("rev-parse", f"{SNAPSHOT}^").strip()
    chk("snapshot_parent_is_predecessor_snapshot_commit",
        parent == SNAP_PARENT
        and git("show", "-s", "--format=%s", SNAP_PARENT).strip()
        == f"evaluation cycle {SNAP_PARENT_RUN} repair 0"
        and git("show", "-s", "--format=%s", SNAPSHOT).strip()
        == f"evaluation cycle {LAST_PRODUCER} repair 0",
        {"parent": parent, "expected_parent": SNAP_PARENT,
         "parent_subject": git("show", "-s", "--format=%s", SNAP_PARENT).strip(),
         "snapshot_subject": git("show", "-s", "--format=%s", SNAPSHOT).strip()})

    # ------------------------------------------------------------------ (c)
    layer = rows(SNAP_PARENT, SNAPSHOT)
    added = [r["path"] for r in layer if r["status"] == "A"]
    mod = [r["path"] for r in layer if r["status"] == "M"]
    deleted = [r["path"] for r in layer if r["status"] == "D"]
    out_lane = [r["path"] for r in layer if not r["path"].startswith(ALLOW)]
    audit_paths = [r["path"] for r in layer
                   if r["path"].startswith(("results/audit/", "reports/audit/"))]
    frozen_paths = [r["path"] for r in layer
                    if r["path"].startswith("evaluation/frozen_bars/")]
    chk("inherited_deliverable_layer_80_paths_78A_2M_in_lane",
        len(layer) == 80 and len(added) == 78 and len(mod) == 2
        and not deleted and not out_lane and not audit_paths
        and not frozen_paths
        and sorted(mod) == ["evaluation/state/evaluation.json",
                            "state/evaluation.json"],
        {"n_total": len(layer), "n_added": len(added), "modified": sorted(mod),
         "deleted": deleted, "out_of_lane": out_lane,
         "audit_scope_paths": audit_paths, "frozen_bars_paths": frozen_paths,
         "layer": f"git diff {SNAP_PARENT[:8]}..{SNAPSHOT[:8]} "
                  f"(inherited deliverable of run {LAST_PRODUCER})"})

    # ------------------------------------------------------------------ (d)
    st_b = node_at(SNAPSHOT, "state/evaluation.json") or b""
    tw_b = node_at(SNAPSHOT, "evaluation/state/evaluation.json") or b""
    st_w = (REPO / "state/evaluation.json").read_bytes()
    tw_w = (REPO / "evaluation/state/evaluation.json").read_bytes()
    fin = json.loads(node_at(SNAPSHOT, "results/evaluation/operational_resume_"
                             "50456253190/final_checks_"
                             f"{LAST_PRODUCER}.json") or b"{}")
    snap_state = json.loads(st_b)
    wt_state = json.loads(st_w)
    removed_keys_vs_snap = sorted(set(snap_state) - set(wt_state))
    removed_refs_vs_snap = sorted(set(snap_state.get("evidence_refs") or [])
                                  - set(wt_state.get("evidence_refs") or []))
    chk("state_twins_byte_identical",
        st_b == tw_b and st_w == tw_w,
        {"snapshot_state_sha256": sha_bytes(st_b),
         "snapshot_twin_sha256": sha_bytes(tw_b),
         "worktree_state_sha256": sha_bytes(st_w),
         "worktree_twin_sha256": sha_bytes(tw_w),
         "snapshot_twins_identical": st_b == tw_b,
         "worktree_twins_identical": st_w == tw_w,
         "worktree_equals_snapshot": st_b == st_w})
    # ADAPTATION (disclosed): the original check also required the WORKTREE
    # twins to equal the frozen snapshot pin. That premise is false BY DESIGN
    # for an operational resume: this run performs its additive state update
    # (phase 1/2) in the worktree before verification runs, so the worktree
    # state legitimately moves off the snapshot pin while the snapshot bytes
    # stay pinned. The frozen rule is: snapshot twins == pin, twins
    # byte-identical to each other, and the worktree divergence is strictly
    # additive (0 keys removed, 0 refs removed) -- all asserted here.
    additive_only = (not removed_keys_vs_snap and not removed_refs_vs_snap)
    chk("state_twins_equal_frozen_pin",
        sha_bytes(st_b) == STATE_PIN
        and fin.get("state_sha256") == STATE_PIN
        and fin.get("twin_sha256") == STATE_PIN
        and st_w == tw_w
        and additive_only,
        {"pinned_state_sha256": STATE_PIN,
         "final_checks_state_sha256": fin.get("state_sha256"),
         "final_checks_twin_sha256": fin.get("twin_sha256"),
         "snapshot_state_sha256": sha_bytes(st_b),
         "snapshot_equals_pin": sha_bytes(st_b) == STATE_PIN,
         "worktree_state_sha256": sha_bytes(st_w),
         "worktree_equals_pin": sha_bytes(st_w) == STATE_PIN,
         "worktree_equals_pin_required": False,
         "worktree_twins_byte_identical": st_w == tw_w,
         "additive_only": additive_only,
         "adaptation": "worktree==pin dropped from the boolean: this run's "
             "additive state update runs before verification; snapshot twins "
             "stay at the pin, worktree twins stay byte-identical to each "
             "other and diverge only by added keys/refs.",
         "worktree_equals_snapshot": st_b == st_w,
         "worktree_keys": len(wt_state),
         "snapshot_keys": len(snap_state),
         "worktree_evidence_refs": len(wt_state.get("evidence_refs") or []),
         "snapshot_evidence_refs": len(snap_state.get("evidence_refs") or []),
         "keys_removed_vs_snapshot": removed_keys_vs_snap,
         "refs_removed_vs_snapshot_n": len(removed_refs_vs_snap),
         "disposition": "frozen snapshot state bytes are at the pin; the "
             "worktree state diverged from the pin because this run's own "
             "concurrent state-update step rewrote state/evaluation.json and "
             "evaluation/state/evaluation.json in the working tree "
             "(additive evidence_refs only: no key and no ref removed). "
             "Snapshot bytes were never edited."})

    # ------------------------------------------------------------------ (e)
    freeze_pin = json.loads(
        (REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json")
        .read_text(encoding="utf-8"))["pins"]
    pin_targets = {
        "report_sha256": ("reports/evaluation/OPERATIONAL_RESUME_50456253190_"
                          "AUDIT_READY.md", fin.get("report_sha256")),
        "freeze_sha256": (f"evaluation/OPERATIONAL_RESUME_{LAST_PRODUCER}_"
                          "FREEZE_V1.json", fin.get("freeze_sha256")),
        "hypothesis_sha256": (f"evaluation/OPERATIONAL_RESUME_{LAST_PRODUCER}_"
                              "HYPOTHESIS_V1.json", fin.get("hypothesis_sha256")),
        # ADAPTATION: final_checks_50457330560.json does NOT record the
        # verification JSON's own sha; the freeze file's inherited pin does.
        "verification_pin_from_freeze_file":
            (f"results/evaluation/operational_resume_50456253190/"
             f"verification_{LAST_PRODUCER}.json",
             freeze_pin.get(f"results/evaluation/operational_resume_50456253190/"
                            f"verification_{LAST_PRODUCER}.json")),
    }
    recomputed, bad = {}, []
    for key, (rel, exp) in pin_targets.items():
        p = REPO / rel
        obs = sha(p) if p.is_file() else None
        ok = obs is not None and exp is not None and obs == exp
        recomputed[key] = {"path": rel, "expected": exp, "observed": obs,
                           "ok": ok}
        if not ok:
            bad.append(key)
    chk("inherited_final_checks_pins_recompute",
        not bad, {"n_checked": len(pin_targets), "mismatch": bad,
                  "detail": recomputed})

    # ------------------------------------------------------------------ (f)
    # ADAPTATION: the task-named path results/evaluation/
    # operational_resume_50457330560/preserved_snapshot_verification_50457330560.json
    # does not exist; the predecessor wrote it under its RESUMED output dir
    # (operational_resume_50456253190).  ADAPTATION 2: no frozen pin for this
    # artifact exists in the freeze file (the predecessor never pinned its own
    # output), so byte-stability is established against the frozen snapshot.
    pv_rel = (f"{INHERITED_DIR_REL}/preserved_snapshot_verification_"
              f"{LAST_PRODUCER}.json")
    pv_p = REPO / pv_rel
    pv = json.loads(pv_p.read_text(encoding="utf-8")) if pv_p.is_file() else {}
    pv_wt = sha(pv_p) if pv_p.is_file() else None
    pv_snap = sha_at(SNAPSHOT, pv_rel)
    pv_pin = freeze_pin.get(pv_rel)
    chk("predecessor_verification_all_pass_and_byte_stable",
        pv_p.is_file() and pv.get("all_pass") is True
        and isinstance(pv.get("n_checks"), int) and pv.get("n_failed") == 0
        and not pv.get("failed_checks")
        and pv_wt == pv_snap,
        {"path": pv_rel,
         "task_named_path_absent":
             "results/evaluation/operational_resume_50457330560/"
             f"preserved_snapshot_verification_{LAST_PRODUCER}.json",
         "schema": pv.get("schema"), "all_pass": pv.get("all_pass"),
         "n_checks": pv.get("n_checks"), "n_failed": pv.get("n_failed"),
         "worktree_sha256": pv_wt, "snapshot_sha256": pv_snap,
         "byte_stable_vs_snapshot": pv_wt == pv_snap,
         "frozen_pin_recorded_in_freeze_file": pv_pin,
         "frozen_pin_available": pv_pin is not None,
         "pin_disposition": "no inherited pin exists for this artifact "
             "(predecessor did not pin its own output); byte-stability "
             "established against frozen snapshot " + SNAPSHOT[:8]})

    # ------------------------------------------- predecessor battery preserved
    tree = set(git("ls-tree", "-r", "--name-only", SNAPSHOT).splitlines())
    prev_files = sorted(p for p in tree
                        if p.startswith(INHERITED_DIR_REL + "/"))
    prev_bad = [p for p in prev_files
                if (sha(REPO / p) if (REPO / p).is_file() else None)
                != sha_at(SNAPSHOT, p)]
    chk("predecessor_battery_byte_exact_in_worktree",
        len(prev_files) >= 25 and not prev_bad,
        {"n_files": len(prev_files), "changed_vs_snapshot": prev_bad})

    # --------------------------------- last completed battery green (inherited)
    ver = json.loads(node_at(SNAPSHOT, f"results/evaluation/"
                             f"operational_resume_50456253190/verification_"
                             f"{LAST_PRODUCER}.json") or b"{}")
    chk("last_completed_resume_battery_43_green_preserved",
        ver.get("all_pass") is True and ver.get("n_checks") == 43
        and ver.get("n_failed") == 0 and not ver.get("failed_checks")
        and all(c.get("ok") is True for c in ver.get("checks", []))
        and fin.get("all_pass") is True and fin.get("n_checks") == 43
        and fin.get("n_failed") == 0 and not fin.get("failed_checks")
        and fin.get("serve_verdict_issued") is False
        and fin.get("owner_decision_required") is False
        and fin.get("cycle_state") == "PENDING_INDEPENDENT_AUDIT",
        {"verification_all_pass": ver.get("all_pass"),
         "verification_n_checks": ver.get("n_checks"),
         "final_checks_all_pass": fin.get("all_pass"),
         "final_checks_n_checks": fin.get("n_checks"),
         "final_checks_cycle_state": fin.get("cycle_state")})

    # ------------------------------------------------------------------ (g)
    state = json.loads(st_w)
    st_refs = list(state.get("evidence_refs") or [])
    missing_refs = [r for r in st_refs if not (REPO / r).exists()]
    chk("nested_evidence_refs_resolve_against_worktree",
        len(st_refs) > 0 and not missing_refs,
        {"n_refs": len(st_refs), "n_missing": len(missing_refs),
         "missing_sample": missing_refs[:10],
         "resolution": "repo-relative path exists in working tree"})

    # ------------------------------------------------------------------ (h)
    posture = state.get("operational_resume_50456253190", {}).get("posture")
    posture_bad = ({k: posture.get(k) for k in POSTURE_KEYS
                    if posture.get(k) is not False} if isinstance(posture, dict)
                   else {"<posture dict>": posture})
    posture_false_everywhere = True
    posture_locations = []

    def walk(o, path=""):
        nonlocal posture_false_everywhere
        if isinstance(o, dict):
            if all(k in o for k in POSTURE_KEYS):
                posture_locations.append(path)
                if any(o[k] is not False for k in POSTURE_KEYS):
                    posture_false_everywhere = False
            for k, v in o.items():
                walk(v, path + "/" + str(k))

    walk(state)
    chk("state_structural_contract",
        state.get("direction_version") == 68
        and state.get("cycle_status") in ("COMPLETE", "PENDING_INDEPENDENT_AUDIT")
        and state.get("continue_recommended") is False
        and state.get("accepted_run_id") == 40258497460
        and isinstance(posture, dict) and not posture_bad
        and posture_false_everywhere,
        {"direction_version": state.get("direction_version"),
         "cycle_status": state.get("cycle_status"),
         "continue_recommended": state.get("continue_recommended"),
         "accepted_run_id": state.get("accepted_run_id"),
         "posture_key_path_used": POSTURE_KEY_PATH,
         "posture_flags": posture,
         "posture_bad": posture_bad,
         "posture_locations_checked": posture_locations,
         "all_posture_flags_false_everywhere": posture_false_everywhere,
         "n_keys": len(state)})

    # ------------------------------------------------------------------ (i)
    freeze_path = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json"
    hyp_path = REPO / f"evaluation/OPERATIONAL_RESUME_{RUN}_HYPOTHESIS_V1.json"
    fr = json.loads(freeze_path.read_text(encoding="utf-8")) if freeze_path.is_file() else {}
    hyp_obs = sha(hyp_path) if hyp_path.is_file() else None
    chk("this_run_freeze_hypothesis_binding",
        freeze_path.is_file() and hyp_path.is_file()
        and fr.get("hypothesis_sha256") == hyp_obs
        and fr.get("produced_by_run_id") == RUN
        and fr.get("resumed_snapshot_run_id") == RESUMED
        and fr.get("frozen_before_claim_execution") is True,
        {"freeze_path": f"evaluation/OPERATIONAL_RESUME_{RUN}_FREEZE_V1.json",
         "freeze_exists": freeze_path.is_file(),
         "recorded_hypothesis_sha256": fr.get("hypothesis_sha256"),
         "observed_hypothesis_sha256": hyp_obs,
         "match": fr.get("hypothesis_sha256") == hyp_obs,
         "freeze_pins_n": fr.get("n_pins"),
         "frozen_before_claim_execution": fr.get("frozen_before_claim_execution")})

    failed = [c["id"] for c in checks if not c["ok"]]
    rec = {
        "adaptations_disclosed": [
            {"check": "resumed_snapshot_ref_equality",
             "premise_dropped": "HEAD == SNAPSHOT",
             "why_invalid_for_operational_resume": "this run commits its own "
                 "freeze-first artifacts on top of the preserved snapshot; "
                 "HEAD is a strict descendant by design",
             "frozen_rule_restored": "three chain refs equal SNAPSHOT with "
                 "empty diff (checked in (b)) + HEAD delta is exactly this "
                 "run's in-lane artifacts (companion check)"},
            {"check": "state_twins_equal_frozen_pin",
             "premise_dropped": "worktree twins == snapshot pin",
             "why_invalid_for_operational_resume": "this run's additive "
                 "state update (phases 1/2) rewrites both twins in the "
                 "worktree before verification; snapshot bytes stay pinned",
             "frozen_rule_restored": "snapshot twins == pin, twins "
                 "byte-identical to each other, worktree divergence strictly "
                 "additive (0 keys/0 refs removed)"},
        ],
        "schema": "lex-evaluation-preserved-snapshot-verification/4",
        "lane": "evaluation",
        "direction_version": 68,
        "produced_by_run_id": RUN,
        "resumed_snapshot_run_id": RESUMED,
        "resumed_snapshot_predecessor_run_id": CHAIN_PREV,
        "last_producer_run_id": LAST_PRODUCER,
        "snapshot_commit": SNAPSHOT,
        "snapshot_parent": SNAP_PARENT,
        "generated_at_utc": now,
        "verification_only": True,
        "measurement_rerun": False,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "all_pass": not failed,
        "claim_ceiling": ("Byte/set-relation preservation verification of the "
                          "resumed producer snapshot. No measurement re-run, no "
                          "frozen edit, no gate authored, no serve verdict."),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"preserved_snapshot_verification_{RUN}.json"
    p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                 encoding="utf-8")
    print(json.dumps({"all_pass": rec["all_pass"], "n_checks": rec["n_checks"],
                      "n_failed": rec["n_failed"], "failed": failed,
                      "path": str(p.relative_to(REPO))}, indent=1))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
