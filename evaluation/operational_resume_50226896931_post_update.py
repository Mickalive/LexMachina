#!/usr/bin/env python3
"""Post-update verification wrapper for evaluation run 50226896931.

WHY THIS IS A SEPARATE, SEPARATELY-PINNED INSTRUMENT (freeze amendment V2)
-----------------------------------------------------------------------
The frozen pre-update instrument ``evaluation/operational_resume_50226896931.py``
records sha256 pins of its inputs in FREEZE_V1 ``pinned_inputs``, including the
two state twins (``state/evaluation.json``, ``evaluation/state/evaluation.json``).
At freeze time they carry the pristine snapshot bytes of run 50223369084; after
the SANCTIONED additive state update they necessarily differ. Re-running the
frozen instrument unchanged would report two by-design pin mismatches and fail
H2. Editing the frozen instrument would break its instrument_sha256 pin; the
lane does not touch it.

Because the frozen v1 pre-update instrument also had a pure Python int/str type
defect in its H1 run-id comparison (preserved raw attempt-1 output at
``verification_50226896931_attempt1_typebug.json`` and pinned in
FREEZE_AMENDMENT_V1), the verification record was produced by the separately
pinned corrected instrument ``evaluation/operational_resume_50226896931_v2.py``.
Both v1 and v2 are preserved byte-identically and re-hashed here.

This wrapper re-derives every post-update invariant from committed bytes,
treats exactly the two state twins as EXPECTED-TO-CHANGE (recording
before/after sha256 rather than a match flag), and requires every OTHER freeze
pin to still match byte-for-byte.

No hypothesis, success rule, threshold, rubric, frozen bar or verdict contract
is changed here. No benchmark, falsifier, D2 probe or 174k benchmark is run.
No network call is made.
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
RUN_ID = "50226896931"
RESUMED = "50223369084"
SNAPSHOT_HEAD = "3876d1670ab7c6e38ec7aa57d54c4cd66850b00f"
RUN_DIR = REPO / f"results/evaluation/operational_resume_{RESUMED}"
FREEZE = REPO / "evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_V1.json"
AMEND1 = REPO / "evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_AMENDMENT_V1.json"
STATE_PATHS = ["state/evaluation.json", "evaluation/state/evaluation.json"]
EXPECTED_TO_CHANGE = set(STATE_PATHS)
BASELINE_UNRESOLVED = 6
BASELINE_TOP_LEVEL_UNRESOLVED = 0
VERDICT_PASS = "SNAPSHOT_50223369084_VERIFIED_AUDIT_READY"
PRED_DIR = REPO / "results/evaluation/operational_resume_50217553813"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    pre = json.loads((RUN_DIR / f"verification_{RUN_ID}.json").read_text(encoding="utf-8"))
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    amend1 = json.loads(AMEND1.read_text(encoding="utf-8"))

    pin_checks = {}
    for rel, pin in sorted((freeze.get("pinned_inputs") or {}).items()):
        if rel in EXPECTED_TO_CHANGE:
            continue
        observed = sha256(REPO / rel)
        pin_checks[rel] = {"expected": pin.get("sha256"), "observed": observed,
                           "match": observed == pin.get("sha256")}
    state_pin_observed = {rel: sha256(REPO / rel) for rel in STATE_PATHS}
    state_pin_frozen = {rel: (freeze.get("pinned_inputs") or {}).get(rel, {}).get("sha256")
                        for rel in STATE_PATHS}

    a = (REPO / STATE_PATHS[0]).read_bytes()
    b = (REPO / STATE_PATHS[1]).read_bytes()
    state = json.loads(a)
    refs = state.get("evidence_refs", [])
    missing = [r for r in refs if not (REPO / r).exists()]
    dupes = len(refs) - len(set(refs))
    added = sorted(state.get(f"evidence_refs_added_by_{RUN_ID}") or [])
    added_missing = [r for r in added if not (REPO / r).exists()]

    si_out = RUN_DIR / f"state_integrity_gate_{RUN_ID}_final.json"
    si_proc = subprocess.run(
        [sys.executable, "evaluation/state_integrity_gate.py", "--run-id", RUN_ID,
         "--out", str(si_out)],
        cwd=str(REPO), capture_output=True, text=True)
    scratch = Path(f"/tmp/opencode/lex{RUN_ID}_guard_postupdate")
    scratch.mkdir(parents=True, exist_ok=True)
    nr_proc = subprocess.run(
        [sys.executable, "evaluation/nested_evidence_refs_guard.py", "--run-id", RUN_ID,
         "--out-dir", str(scratch)],
        cwd=str(REPO), capture_output=True, text=True)
    nr_out = RUN_DIR / f"{RUN_ID}_nested_evidence_refs_post_update.json"
    written = scratch / f"{RUN_ID}_nested_evidence_refs.json"
    if written.is_file():
        nr_out.write_bytes(written.read_bytes())
    si = json.loads(si_out.read_text()) if si_out.is_file() else {"verdict": "MISSING"}
    nr = json.loads(nr_out.read_text()) if nr_out.is_file() else {
        "verdict": "MISSING",
        "error": (nr_proc.stderr or "")[-400:],
        "stdout_tail": (nr_proc.stdout or "")[-400:],
    }

    def _int(v):
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    nr_unresolved = None
    nr_top = None

    def _take(src, *names):
        for n in names:
            iv = _int(src.get(n))
            if iv is not None:
                return iv
        return None

    for src in (nr, nr.get("summary") or {}):
        if not isinstance(src, dict):
            continue
        if nr_unresolved is None:
            nr_unresolved = _take(src, "n_unresolved", "unresolved_count")
            rc = src.get("resolution_counts")
            if nr_unresolved is None and isinstance(rc, dict):
                nr_unresolved = _take(rc, "UNRESOLVED")
        if nr_top is None:
            nr_top = _take(src, "n_top_level_unresolved", "top_level_unresolved_count")

    changed = [l for l in subprocess.run(
        ["git", "diff", "--name-only", SNAPSHOT_HEAD],
        cwd=str(REPO), capture_output=True, text=True).stdout.splitlines() if l.strip()]
    forbidden_changed = [p for p in changed if p not in EXPECTED_TO_CHANGE]
    gate = json.loads((REPO / "results/audit/evaluation/CYCLE_40258497460_GATE.json").read_text())

    pred_summary_path = PRED_DIR / "summary_50223369084.json"
    pred_summary = json.loads(pred_summary_path.read_text(encoding="utf-8"))
    pred_self = {
        ".pre_update.sha256": (pred_summary.get("pre_update") or {}).get("sha256") ==
            sha256(PRED_DIR / "verification_50223369084.json"),
        ".post_update.sha256": (pred_summary.get("post_update") or {}).get("sha256") ==
            sha256(PRED_DIR / "verification_post_update_50223369084.json"),
        ".state.post_update_gate_sha256": (pred_summary.get("state") or {}).get("post_update_gate_sha256") ==
            sha256(PRED_DIR / "state_integrity_gate_50223369084_post_update.json"),
        ".state.final_gate_sha256": (pred_summary.get("state") or {}).get("final_gate_sha256") ==
            sha256(PRED_DIR / "state_integrity_gate_50223369084_final.json"),
        ".state.post_update_nested_refs_sha256": (pred_summary.get("state") or {}).get("post_update_nested_refs_sha256") ==
            sha256(PRED_DIR / "50223369084_nested_evidence_refs_post_update.json"),
        ".state.write_scope_sha256": (pred_summary.get("state") or {}).get("write_scope_sha256") ==
            sha256(PRED_DIR / "write_scope_50223369084.json"),
        ".audit_ready_report_sha256": pred_summary.get("audit_ready_report_sha256") ==
            sha256(REPO / "reports/evaluation/OPERATIONAL_RESUME_50217553813_AUDIT_READY.md"),
    }

    post = {
        "schema": "lex-evaluation-operational-resume/1",
        "run_id": RUN_ID,
        "resumed_run_id": RESUMED,
        "mode": "OPERATIONAL_RESUME",
        "post_update": True,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_head": SNAPSHOT_HEAD,
        "instrument": "evaluation/operational_resume_50226896931_post_update.py",
        "instrument_sha256": sha256(REPO / "evaluation/operational_resume_50226896931_post_update.py"),
        "frozen_v1_instrument_untouched": (
            sha256(REPO / "evaluation/operational_resume_50226896931.py")
            == freeze.get("instrument_sha256")),
        "corrected_v2_instrument_untouched": (
            sha256(REPO / "evaluation/operational_resume_50226896931_v2.py")
            == amend1.get("corrected_instrument_sha256")),
        "state_pins": {
            "rule": ("state twins are EXPECTED-TO-CHANGE: they are the sanctioned additive "
                     "output of state_update_50226896931.py, not preserved inputs. Their "
                     "freeze-time (snapshot) sha256 and post-update sha256 are both recorded; "
                     "no match flag is asserted for them."),
            "frozen_at_freeze": state_pin_frozen,
            "observed_post_update": state_pin_observed,
            "changed_as_designed": all(state_pin_observed[r] != state_pin_frozen[r]
                                       for r in STATE_PATHS),
        },
        "preservation_pin_checks": pin_checks,
        "preservation_pins_all_match": all(v["match"] for v in pin_checks.values()),
        "freeze_amendment_v2_present": (
            REPO / "evaluation/OPERATIONAL_RESUME_50226896931_FREEZE_AMENDMENT_V2.json").is_file(),
        "state": {
            "twins_byte_identical": a == b,
            "evidence_refs_n": state.get("evidence_refs_n"),
            "evidence_refs_len": len(refs),
            "evidence_refs_n_matches": state.get("evidence_refs_n") == len(refs),
            "duplicate_refs": dupes,
            "missing_refs_count": len(missing),
            "missing_refs_sample": missing[:20],
            "refs_added_by_this_run": len(added),
            "added_refs_missing": added_missing,
            "github_run": state.get("github_run"),
            "proposed_run_id": state.get("proposed_run_id"),
            "resumed_run_id": state.get("resumed_run_id"),
            "accepted_run_id": state.get("accepted_run_id"),
            "accepted_as_evidence": state.get("accepted_as_evidence"),
            "audit_status": state.get("audit_status"),
            "posture": {k: state.get(k) for k in (
                "human_gate_ready", "machine_gate_ready", "ready_for_owner_session",
                "owner_decision_required", "packet_admitted")},
            "continue_recommended": state.get("continue_recommended"),
        },
        "tracked_tree": {
            "changed_vs_snapshot": changed,
            "forbidden_changed_vs_snapshot": forbidden_changed,
        },
        "state_integrity_gate": {"verdict": si.get("verdict"), "n_passed": si.get("n_passed"),
                                 "n_failed": si.get("n_failed"), "out": str(si_out.relative_to(REPO)),
                                 "exit_code": si_proc.returncode},
        "nested_refs_guard": {"out": str(nr_out.relative_to(REPO)) if nr_out.is_file() else None,
                              "n_unresolved": nr_unresolved,
                              "n_top_level_unresolved": nr_top,
                              "exit_code": nr_proc.returncode},
        "accepted_gate": {"gate": gate.get("gate"), "safe_to_integrate": gate.get("safe_to_integrate")},
        "predecessor_summary_self_hashes": pred_self,
        "predecessor_summary_self_hashes_all_match": all(pred_self.values()),
        "preupdate_verdict": pre.get("verdict"),
        "preupdate_failed_hypotheses": pre.get("failed_hypotheses"),
        "no_benchmark_rerun": True,
        "no_frozen_bar_edit": True,
        "no_serve_verdict": True,
    }

    nr_ok = (isinstance(nr_unresolved, int) and not isinstance(nr_unresolved, bool)
             and nr_unresolved <= BASELINE_UNRESOLVED
             and isinstance(nr_top, int) and not isinstance(nr_top, bool)
             and nr_top <= BASELINE_TOP_LEVEL_UNRESOLVED)
    checks = {
        "preupdate_passed": pre.get("failed_hypotheses") == [],
        "frozen_v1_instrument_untouched": post["frozen_v1_instrument_untouched"] is True,
        "corrected_v2_instrument_untouched": post["corrected_v2_instrument_untouched"] is True,
        "preservation_pins_all_match": post["preservation_pins_all_match"] is True,
        "state_changed_as_designed": post["state_pins"]["changed_as_designed"] is True,
        "twins_byte_identical": post["state"]["twins_byte_identical"] is True,
        "evidence_refs_n_matches": post["state"]["evidence_refs_n_matches"] is True,
        "no_duplicate_refs": dupes == 0,
        "all_refs_resolve": len(missing) == 0,
        "all_added_refs_exist": len(added_missing) == 0,
        "run_stamps": (post["state"]["github_run"] == int(RUN_ID)
                       and post["state"]["proposed_run_id"] == int(RUN_ID)
                       and post["state"]["resumed_run_id"] == int(RESUMED)),
        "accepted_run_id_unchanged": post["state"]["accepted_run_id"] == 40258497460,
        "posture_all_false": all(v is False for v in post["state"]["posture"].values()),
        "no_scope_violation": len(forbidden_changed) == 0,
        "state_integrity_gate_pass": si.get("verdict") == "ALL_CHECKS_PASS"
                                     and si.get("n_failed") == 0,
        "nested_guard_record_present": nr_out.is_file() and nr.get("verdict") != "MISSING",
        "nested_refs_no_worse_than_baseline": nr_ok,
        "accepted_gate_still_pass": post["accepted_gate"]["gate"] == "PASS"
                                    and post["accepted_gate"]["safe_to_integrate"] is True,
        "predecessor_summary_self_hashes_all_match": post["predecessor_summary_self_hashes_all_match"],
    }
    failed = [k for k, v in checks.items() if not v]
    post["checks"] = checks
    post["failed_checks"] = failed
    post["verdict"] = VERDICT_PASS if not failed else "POST_UPDATE_VERIFICATION_FAILED"
    post["exit_code"] = 0 if not failed else 2
    post["claim_ceiling"] = pre.get("claim_ceiling")
    post["explicit_non_claims"] = pre.get("explicit_non_claims")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(post, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": post["verdict"], "failed_checks": failed,
                      "n_checks": len(checks), "out": str(out_path)}, ensure_ascii=False))
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
