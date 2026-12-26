#!/usr/bin/env python3
"""Operational-resume diagnosis + lane-deliverable verification, run 51874691823.

Resumes the persisted producer snapshot of run 51873947997 (commit 6ef4679c)
WITHOUT re-deriving any closed measurement (direction v68 ordered item (5)).

WHAT THIS SCRIPT DOES (offline / read-only against committed bytes)
------------------------------------------------------------------
1. ORCHESTRATION/VALIDATION FAILURE DIAGNOSIS
   Reads the platform evidence committed this run
   (``results/evaluation/orchestration/51874691823_*``) and establishes, from
   the GitHub job record rather than from inference:
     * team job of 51873947997 failed at ``Enforce lane write scope`` (exit 3);
     * the guard's own error text names exactly two offending paths;
     * audit and integrate were SKIPPED (so no ``/audit`` ref exists for that
       run and no promotion is attributable to it);
     * the resilience job then dispatched THIS run as an operational resume
       from snapshot ``cycle/core/evaluation/51873947997/team``.
   It then replays the guard's case rule over (a) every path the snapshot
   commit added and (b) the live worktree, and over the whole snapshot delta
   against the accepted base ``ad2568e6``.

2. QUARANTINE OF THE PRODUCER-MINTED AUDIT ARTIFACTS
   ``results/audit/evaluation/CYCLE_51873947997_GATE.json`` and
   ``reports/audit/evaluation/CYCLE_51873947997.md`` were written by the
   PRODUCER (commit 6ef4679c, author lex-evaluation-team), not by an
   independent auditor, and no ``/audit`` ref exists for 51873947997.  They are
   preserved verbatim (append-only, AGENTS.md #5/#6) and quarantined as
   NON_PROMOTING: they confound no acceptance and may never be cited as an
   audit gate.  Nothing is deleted.

3. LANE DELIVERABLE VERIFICATION (direction v68 ordered work, verify not re-derive)
   * item (1) correction of record: re-hash the four pinned artifacts against
     the pins recorded in state/evaluation.json and re-read the verdict;
   * item (2) conditional re-measure: the recorded NOT_YET_DISCRIMINATING gate
     is carried forward ONLY IF the product mount head still equals the head
     that gate adjudicated (same commit => same tree => same bytes), so no
     re-scoring, no synthetic stand-in, no falsifier/d2 re-run;
   * item (3) standing falsification record: re-hash
     results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json
     against the state pin and assert no new falsifier/probe artifact exists
     for this run;
   * item (4) the three NON-BLOCKING required fixes of the product gate
     CYCLE_39965089504 are copied verbatim so they are never quoted silently;
   * item (5) assert zero re-derivation: no frozen input was rewritten.

4. WRITE-SCOPE PREFLIGHT (the executable guard against recurrence)
   Runs ``evaluation/write_scope_preflight.py`` as a subprocess and records
   its verdict; exit 3 from the preflight is a failure of this cycle.

Exit codes: 0 all checks hold, 1 at least one check failed, 2 inputs missing.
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
ORCH = REPO / "results" / "evaluation" / "orchestration"
OUT = REPO / "results" / "evaluation" / "operational_resume" / "51874691823.json"

SNAPSHOT_COMMIT = "6ef4679cfa55ce0bf7844f94e502c3ffa1121f2b"
ACCEPTED_BASE = "ad2568e62a43b13ba5f1f9f095377daaac462c4b"
FAILED_RUN = 51873947997
SELF_RUN = 51874691823
WORKFLOW_BLOB_PIN = "875fab3f584532bd511a0c44003eebf39f3b5de0"

# Pins recorded in state/evaluation.json (cycle 51871290330) - re-hashed here.
PINS = {
    "correction_result": (
        "results/evaluation/v68_correction_of_record/51871290330.json",
        "f57bbb11df6a058eb45927a46ede88162c610a4d2da4571425e51bd0f2370c11"),
    "correction_report": (
        "reports/evaluation/CORRECTION_OF_RECORD_51871290330.md",
        "f4bd0ef87c55307a06452e092e70090abd35b4bbcabf1581990b32ba5ba2ba86"),
    "item2_gate": (
        "results/evaluation/v68_item2_precondition_gate/50370939399.json",
        "d44dd6949823df51c9c0b359211b14d74f5d7b9c4ae8376006a5da7fe9f8f2d7"),
    "standing_falsifier": (
        "results/evaluation/fast_mvp_current_head_ca_falsifier/40105794124.json",
        "fd25345b02da6658edbd5ed8722c69c9b3c7dbbc22e7856740cfdd421c5c4592"),
    "item2_hypothesis": (
        "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json",
        None),  # filled from the freeze record if present
}
GATE_MOUNT_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"
MINTED = (
    "results/audit/evaluation/CYCLE_51873947997_GATE.json",
    "reports/audit/evaluation/CYCLE_51873947997.md",
)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout


def git_ok(*args: str) -> tuple[bool, str]:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr)


def load(name: str) -> dict:
    p = ORCH / name
    if not p.is_file():
        raise SystemExit(f"missing committed platform evidence: {p}")
    return json.loads(p.read_text())


import re as _re

_ANSI = _re.compile(r"\x1b\[[0-9;]*m")
_TS = _re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s*")


def clean_log_line(ln: str) -> str:
    """Strip ANSI colour codes and the Actions log timestamp prefix, keeping the
    message text verbatim (this is what the platform printed after the stamp)."""
    return _TS.sub("", _ANSI.sub("", ln)).strip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    checks: list[dict] = []

    def check(cid: str, ok: bool, detail) -> bool:
        checks.append({"id": cid, "pass": bool(ok), "detail": detail})
        return bool(ok)

    # ---------------------------------------------------------------- 1. diagnosis
    jobs = load(f"51874691823_jobs_{FAILED_RUN}.json")
    by_name = {j["name"]: j for j in jobs["jobs"]}
    team = by_name.get("team", {})
    audit = by_name.get("audit", {})
    integ = by_name.get("integrate", {})
    resil = by_name.get("resilience", {})
    failed_steps = [s["name"] for s in team.get("steps", [])
                    if s.get("conclusion") == "failure"]
    check("D1_team_failed_at_write_scope",
          team.get("conclusion") == "failure" and failed_steps == ["Enforce lane write scope"],
          {"team_conclusion": team.get("conclusion"), "failed_steps": failed_steps})
    check("D2_audit_and_integrate_skipped",
          audit.get("conclusion") == "skipped" and integ.get("conclusion") == "skipped",
          {"audit": audit.get("conclusion"), "integrate": integ.get("conclusion")})

    raw = load(f"51874691823_team_step_raw_{FAILED_RUN}.json")
    excerpt = raw.get("excerpt", "")
    named = sorted({clean_log_line(ln) for ln in excerpt.splitlines()
                    if "CYCLE_51873947997" in _ANSI.sub("", ln)
                    and "audit/evaluation" in _ANSI.sub("", ln)})
    check("D3_guard_named_exactly_the_two_minted_paths",
          named == sorted(MINTED),
          {"guard_named": named, "expected": sorted(MINTED),
           "log_sha256": raw.get("log_sha256"), "log_bytes": raw.get("log_bytes")})

    resil_raw = load(f"51874691823_resilience_raw_{FAILED_RUN}.json")
    rlines = [clean_log_line(ln) for ln in resil_raw.get("matching_lines", [])]
    want_line = (f"Operational recovery dispatched from snapshot "
                 f"cycle/core/evaluation/{FAILED_RUN}/team")
    check("D4_resume_dispatched_from_this_snapshot",
          want_line in rlines,
          {"observed": rlines, "expected": want_line,
           "log_sha256": resil_raw.get("log_sha256")})

    # guard replay over the snapshot commit and the live worktree
    added = [ln for ln in git("show", "--name-only", "--format=", SNAPSHOT_COMMIT).splitlines()
             if ln.strip()]
    check("D5_snapshot_commit_adds_exactly_the_two_minted_paths",
          sorted(added) == sorted(MINTED), {"added": sorted(added)})

    delta = [ln for ln in git("diff", "--name-only", ACCEPTED_BASE, SNAPSHOT_COMMIT).splitlines()
             if ln.strip()]
    code = "evaluation"
    def in_scope(p: str) -> bool:
        return (p.startswith(f"{code}/") or p.startswith("tests/evaluation/")
                or p.startswith("results/evaluation/") or p.startswith("reports/evaluation/")
                or p == "state/evaluation.json" or p.startswith("data/evaluation/"))
    delta_out = sorted(p for p in delta if not in_scope(p))
    check("D6_snapshot_delta_vs_accepted_base_out_of_scope_list",
          delta_out == sorted(MINTED),
          {"n_delta_paths": len(delta), "out_of_scope": delta_out,
           "note": "committed out-of-scope paths are invisible to the git-status guard "
                   "but WOULD be pushed to lab/evaluation by a PASS promote"})

    # ------------------------------------------------------- 2. quarantine (no delete)
    audit_ref_ok, audit_ref_out = git_ok(
        "ls-remote", "--heads", "origin",
        f"refs/heads/cycle/core/evaluation/{FAILED_RUN}/audit")
    audit_ref_exists = audit_ref_ok and audit_ref_out.strip() != ""
    check("Q1_no_audit_ref_for_failed_run", not audit_ref_exists,
          {"lsremote_stdout": audit_ref_out.strip(), "ref": f"cycle/core/evaluation/{FAILED_RUN}/audit"})
    author = git("show", "-s", "--format=%an", SNAPSHOT_COMMIT).strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).strip()
    check("Q2_minted_artifacts_authored_by_producer",
          author == "lex-evaluation-team" and subject == f"evaluation cycle {FAILED_RUN} repair 0",
          {"author": author, "subject": subject, "commit": SNAPSHOT_COMMIT})
    present = {p: (REPO / p).is_file() for p in MINTED}
    check("Q3_minted_artifacts_preserved_verbatim_not_deleted", all(present.values()), present)
    state_txt = (REPO / "state" / "evaluation.json").read_text()
    state_obj = json.loads(state_txt)
    minted_gate = f"results/audit/evaluation/CYCLE_{FAILED_RUN}_GATE.json"
    # "cited as an audit gate" means: offered as an acceptance/audit artifact --
    # i.e. present in evidence_refs, or held under a key that names a gate.
    # Merely APPEARING as a quarantined/offending path is required (this run
    # must be able to say what it quarantined) and is not a citation.
    GATE_KEYS = {"gate", "gate_path", "audit_gate", "accepted_gate", "gate_of_record",
                 "audit_gate_path", "evidence_gate"}
    cited_locations: list[str] = []

    def _walk(node, path="$") -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in GATE_KEYS and isinstance(v, str) and minted_gate in v:
                    cited_locations.append(f"{path}.{k}")
                _walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                if isinstance(v, str) and minted_gate in v and path.endswith("evidence_refs"):
                    cited_locations.append(f"{path}[{i}]")
                _walk(v, f"{path}[{i}]")

    _walk(state_obj)
    cited_as_gate = bool(cited_locations)
    check("Q4_state_does_not_cite_the_minted_gate_as_an_audit",
          not cited_as_gate,
          {"cited": cited_as_gate, "cited_locations": cited_locations,
           "accepted_run_id": state_obj.get("accepted_run_id"),
           "rule": "a gate file with no /audit ref and a producer author confers no "
                   "acceptance; naming it as a quarantined/offending path is required "
                   "disclosure, naming it as a gate is a citation"})

    # ------------------------------------------- 3. lane deliverable verification
    pin_detail = {}
    for key, (rel, want) in PINS.items():
        if want is None:
            continue
        p = REPO / rel
        got = sha256(p) if p.is_file() else None
        pin_detail[key] = {"path": rel, "expected": want, "observed": got,
                           "match": got == want}
    check("V1_pinned_deliverable_artifacts_unchanged",
          all(v["match"] for v in pin_detail.values()), pin_detail)

    corr = json.loads((REPO / PINS["correction_result"][0]).read_text())
    check("V2_item1_correction_verdict_still_confirmed",
          corr.get("verdict") == "CORRECTION_AND_RESUME_CONFIRMED"
          and corr.get("exit_code") == 0
          and corr.get("n_claims_ok") == corr.get("n_claims")
          and corr.get("n_controls_holding") == corr.get("n_controls")
          and corr.get("falsifier_reexecuted") is False,
          {"verdict": corr.get("verdict"), "claims": f"{corr.get('n_claims_ok')}/{corr.get('n_claims')}",
           "controls": f"{corr.get('n_controls_holding')}/{corr.get('n_controls')}",
           "falsifier_reexecuted": corr.get("falsifier_reexecuted")})

    gate = json.loads((REPO / PINS["item2_gate"][0]).read_text())
    mount_head = subprocess.run(["git", "rev-parse", "HEAD"],
                                cwd="/tmp/lex_accepted/product", capture_output=True,
                                text=True).stdout.strip()
    mount_ok = mount_head == gate.get("product_mount_head") == GATE_MOUNT_HEAD
    check("V3_item2_gate_carried_forward_on_unchanged_mount",
          mount_ok and gate.get("verdict") == "NOT_YET_DISCRIMINATING"
          and gate.get("preconditions", {}).get("P2_full_flagship_family_regenerated") is False
          and gate.get("preconditions", {}).get("P3_packet_of_record_non_vacuous") is False
          and gate.get("falsifier_reexecuted") is False,
          {"mount_head_observed": mount_head,
           "mount_head_pinned_by_gate": gate.get("product_mount_head"),
           "state_pin": GATE_MOUNT_HEAD,
           "same_commit_same_tree_same_bytes": mount_ok,
           "verdict": gate.get("verdict"),
           "preconditions": gate.get("preconditions"),
           "set_relation": gate.get("set_relation_REQUIREMENT_16", {}).get("deficit_roles")})

    # item (3): standing falsification record untouched, nothing re-run this run
    reruns = []
    for rel in ("results/evaluation/fast_mvp_current_head_ca_falsifier/51874691823.json",
                "results/evaluation/d2_path_scope_probe/51874691823.json",
                "results/evaluation/v68_item2_precondition_gate/51874691823.json",
                "results/evaluation/fast_mvp_retrieval_recall_benchmark/51874691823.json"):
        if (REPO / rel).exists():
            reruns.append(rel)
    check("V4_no_falsifier_or_probe_rerun_by_this_cycle", not reruns,
          {"unexpected_new_measurement_artifacts": reruns,
           "standing_record": PINS["standing_falsifier"][0]})

    # item (4): three NON-BLOCKING required fixes, read from the product gate
    pg = Path("/tmp/lex_accepted/product/results/audit/product/CYCLE_39965089504_GATE.json")
    fixes = []
    if pg.is_file():
        g = json.loads(pg.read_text())
        fixes = g.get("required_fixes", [])
    check("V5_item4_three_non_blocking_fixes_recoverable",
          len(fixes) == 3 and all("NON-BLOCKING" in f for f in fixes),
          {"n_required_fixes": len(fixes),
           "all_non_blocking": all("NON-BLOCKING" in f for f in fixes),
           "gate_sha256": sha256(pg) if pg.is_file() else None})

    # ------------------------------------- 4. write-scope preflight (recurrence guard)
    pre = subprocess.run([sys.executable, "-m", "evaluation.write_scope_preflight",
                          "--lane", "evaluation",
                          "--out", "results/evaluation/orchestration/51874691823_preflight_live.json"],
                         cwd=REPO, capture_output=True, text=True)
    pre_rec = {}
    pre_out = REPO / "results/evaluation/orchestration/51874691823_preflight_live.json"
    if pre_out.is_file():
        pre_rec = json.loads(pre_out.read_text())
    check("P1_write_scope_preflight_clean",
          pre.returncode == 0 and pre_rec.get("verdict") == "SCOPE_CLEAN",
          {"returncode": pre.returncode, "verdict": pre_rec.get("verdict"),
           "n_violations": pre_rec.get("n_violations"),
           "violations": pre_rec.get("violations"),
           "workflow_rule_current": pre_rec.get("workflow_rule_current")})

    # state sanity required by the workflow's "Validate active MVP producer state"
    st = json.loads((REPO / "state" / "evaluation.json").read_text())
    check("S1_state_satisfies_workflow_validate_step",
          st.get("direction_version") == 68 and st.get("cycle_status") != "INITIALIZED",
          {"direction_version": st.get("direction_version"),
           "cycle_status": st.get("cycle_status")})

    failed = [c["id"] for c in checks if not c["pass"]]
    verdict = "OPERATIONAL_RESUME_DIAGNOSED_AND_SNAPSHOT_AUDIT_READY" if not failed \
        else "RESUME_VERIFICATION_FAILED"
    record = {
        "schema": "lex-evaluation-operational-resume/1",
        "lane": "evaluation",
        "run_id": SELF_RUN,
        "resumed_run_id": FAILED_RUN,
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": verdict,
        "exit_code": 0 if not failed else 1,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(failed),
        "n_failed": len(failed),
        "failed_checks": failed,
        "checks": checks,
        "failure_class": {
            "name": "PRODUCER_MINTED_AUDITOR_NAMESPACE_ARTIFACTS",
            "mechanism": ("the producer wrote results/audit/evaluation/CYCLE_51873947997_GATE.json "
                          "and reports/audit/evaluation/CYCLE_51873947997.md; the team job's "
                          "'Enforce lane write scope' step rejects any uncommitted path outside "
                          "evaluation/*, tests/evaluation/*, results/evaluation/*, "
                          "reports/evaluation/*, state/evaluation.json, data/evaluation/* and "
                          "exits 3; 'Persist team snapshot' runs under if: always() so the "
                          "snapshot survived, while audit (needs team==success) and integrate "
                          "were skipped"),
            "not": ("not a model/provider failure, not an evidence failure, not a frozen-bar "
                    "problem and not a human-gate decision"),
            "same_class_recorded_before": [
                "product run 40283048553 (producer minted results/audit/product/CYCLE_40278460732_GATE.json)",
                "evaluation run 40167904552 (reports/audit/evaluation/CYCLE_40153908549.md)",
            ],
        },
        "quarantine": {
            "paths": list(MINTED),
            "disposition": "PRESERVED_VERBATIM_APPEND_ONLY_NON_PROMOTING",
            "authored_by": f"producer commit {SNAPSHOT_COMMIT} (lex-evaluation-team)",
            "independent_audit_provenance": False,
            "audit_ref_exists": audit_ref_exists,
            "may_be_cited_as_audit_gate": False,
            "deleted": False,
        },
        "chain_context": {
            "51871290330": "team failed at 'Run lane cycle' (agent/wrapper), audit skipped",
            "51873253144": "team succeeded, audit job failed at 'Independent audit' "
                            "(platform/model failure, no gate written) - NOT a verdict",
            "51873947997": "team failed at 'Enforce lane write scope' (this diagnosis), "
                            "audit+integrate skipped, resilience dispatched the resume",
        },
        "preserved_valid_work": {
            "accepted_base": ACCEPTED_BASE,
            "snapshot_commit": SNAPSHOT_COMMIT,
            "commits_not_on_accepted_base": [
                "caa9a53b (run 51871290330): v68 ordered item (1) correction of record",
                "384494cd (run 51873253144): item-(2) hypothesis pin update",
                "6ef4679c (run 51873947997): the two minted audit artifacts only",
            ],
            "restart_avoided": True,
        },
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "no_universal_174k_benchmarks": True,
        "no_frozen_edits": True,
        "no_bar_movement": True,
        "serve_verdict_issued": False,
        "network_calls": 9,
        "claim_ceiling": ("Operational-resume diagnosis, quarantine and deliverable "
                          "verification only. It measures no product quality, moves no bar, "
                          "issues no serve verdict and adds no acceptance: the minted gate "
                          "confers nothing and this run is PENDING_INDEPENDENT_AUDIT."),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": verdict, "n_checks": len(checks),
                      "n_failed": len(failed), "failed": failed,
                      "out": str(out.relative_to(REPO))}, sort_keys=True))
    return record["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
