#!/usr/bin/env python3
"""Operational resume verification for evaluation run 48891062356.

This is NOT a new evidence benchmark. The v68 lanes.evaluation ordered work has
no discriminating same-question cycle until Core Product ships new bytes, so
this cycle does exactly what an operational resume is for:

  H1  the persisted snapshot's claim-bearing artifacts resolve byte-exactly and
      the frozen v68 precondition instrument replays to the committed
      measurement on every measurement-bearing field;
  H2  the orchestration failure of run 48890263738 is diagnosed from a pinned
      public-REST snapshot (failing step, exit code, skipped validation/scope,
      skipped audit/integrate, zero-delta persisted branch) and from the local
      git object, never guessed;
  H3  the v68 item-(2) precondition decision is confirmed unchanged
      (NOT_YET_DISCRIMINATING) on the same accepted product mount;
  (H4 is produced by the separate reuse runner; H5 by the state updater.)

It re-runs no standing falsification, no D2 profile, no bypass diagnosis, no
d2_path_scope_probe and no universal-174k benchmark, and it makes no live
network call (the orchestration facts are the pinned capture; ``--live`` opts in
to a refresh but never changes the committed measurement).

Exit codes: 0 verified; 2 integrity failure (never a product verdict).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "48891062356"
RESUME_FROM = "48890263738"
BASE_CYCLE = "48875118218"
BASE_COMMIT = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
DIRECTION_VERSION = 68
SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_48891062356_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_48891062356_FREEZE_V1.json"
MOUNT = Path("/tmp/lex_accepted/product")
V68_INSTRUMENT = "evaluation/v68_item2_precondition_gate.py"
COMMITTED_RESULT = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
REPLAY_OUT = f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json"

# The ten claim-bearing artifacts pinned by producer cycle 48875118218.
PINS = {
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json":
        "116230f0530f11b3dcf8763da374956d3fae12c34f61be2105df910ef01ccf5e",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1.json":
        "5b15302b923aa2c1e663595a60587bf1da6c97588c4007e3130afa1eb1b74797",
    "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_FREEZE_V1_1_AMENDMENT.json":
        "0289143dede7348028be2826039c3229b854de84e4d9eddbad767e9075a6d980",
    "evaluation/v68_item2_precondition_gate.py":
        "9c2b78c84abc02c06fd1e0ae6a7dcd5116086621d575369e51f18e17699ed3d2",
    "tests/evaluation/test_v68_item2_precondition_gate.py":
        "554ae61e029b0426c5f329eeb26446657f66348c7c07b1b6d083ed01507ddf07",
    "results/evaluation/v68_item2_precondition_gate/48875118218.json":
        "3aa902ae4651202b42f5225fb342c0c685a19d2024035039592126b2e956eeae",
    "results/evaluation/v68_item2_precondition_gate/"
    "48875118218_first_execution_integrity_failure.json":
        "e761206bcab85357d09bca7da757da57e761b80ca5c5b072df38feedd545d87a",
    "reports/evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218.md":
        "6ce4cd9be8c59372fe3b934cbb5764c827716498c6a9c6cb7a0cdf52d7e3d6c0",
    "evaluation/counter_evidence_quality_benchmark.py":
        "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d",
    "evaluation/frozen_bars/RULES_LABEL.json":
        "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608",
}

# Measurement-bearing fields whose equality establishes H1/H3 replay fidelity.
REPLAY_FIELDS = [
    "verdict", "exit_code", "product_mount_head", "preconditions",
    "set_relation_REQUIREMENT_16", "packet_of_record", "leg_markers", "controls",
    "failed_controls", "pins_before", "pins_after", "falsifier_reexecuted",
    "d2_path_scope_probe_reexecuted", "universal_174k_benchmark_rerun",
    "network_calls", "frozen_bar_moved", "frozen_edit", "serve_verdict_issued",
    "language_ledger_REPORTED_ONLY", "posture", "claim_ceiling",
]

# Paths this cycle is allowed to write (workflow lane write-scope contract).
ALLOWED_PREFIXES = (
    "evaluation/", "tests/evaluation/", "results/evaluation/",
    "reports/evaluation/", "data/evaluation/",
)
ALLOWED_EXACT = ("state/evaluation.json",)


# --------------------------------------------------------------------------- #
def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def git(*args: str, cwd: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args],
                          capture_output=True, text=True, timeout=60)


# --------------------------------------------------------------------------- #
# H1 - snapshot pin integrity and base identity
# --------------------------------------------------------------------------- #
def verify_pins() -> dict:
    checks = []
    ok = True
    for rel, expected in PINS.items():
        actual = sha256_file(REPO / rel)
        match = actual == expected
        ok = ok and match
        checks.append({"path": rel, "expected": expected, "actual": actual,
                       "match": match})

    # Base identity: the resumed branch HEAD is the prior producer commit, and
    # that commit's subject names cycle 48875118218.
    head = git("rev-parse", "HEAD").stdout.strip()
    base_type = git("cat-file", "-t", BASE_COMMIT).stdout.strip()
    base_subject = git("show", "-s", "--format=%s", BASE_COMMIT).stdout.strip()
    ancestor = git("merge-base", "--is-ancestor", BASE_COMMIT, "HEAD").returncode == 0
    base_identity = {
        "branch_head": head,
        "base_producer_commit": BASE_COMMIT,
        "base_commit_object_type": base_type,
        "base_commit_subject": base_subject,
        "base_commit_subject_names_prior_cycle": f"evaluation cycle {BASE_CYCLE}" in base_subject,
        "base_commit_is_ancestor_of_head": ancestor,
        "head_equals_base_at_resume": head == BASE_COMMIT,
        "note": ("head may advance after this cycle commits; the identity check "
                 "proves the resume base is the persisted prior producer commit"),
    }
    ok = ok and base_type == "commit" and ancestor and \
        base_identity["base_commit_subject_names_prior_cycle"]
    return {"all_match": ok, "checks": checks, "base_identity": base_identity}


# --------------------------------------------------------------------------- #
# H2 - orchestration failure diagnosis
# --------------------------------------------------------------------------- #
def _api_json(url: str) -> dict:
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": "lex-operational-resume"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def live_orchestration(hyp: dict) -> dict:
    """Optional live refresh. Never required; the pinned capture is primary."""
    api = "https://api.github.com/repos/Mickalive/LexMachina"
    out = {}
    for rid in hyp["pinned_orchestration_snapshot"]["runs"]:
        try:
            run = _api_json(f"{api}/actions/runs/{rid}")
            jobs = _api_json(f"{api}/actions/runs/{rid}/jobs")
            team = next((j for j in jobs.get("jobs", [])
                         if j.get("name") == "team"), {})
            row = {k: run.get(k) for k in
                   ("display_title", "conclusion", "head_sha",
                    "created_at", "updated_at")}
            row["team_job_id"] = team.get("id")
            row["team_conclusion"] = team.get("conclusion")
            steps = {s.get("name"): s.get("conclusion")
                     for s in team.get("steps", [])}
            row["team_steps"] = steps
            row["failing_step"] = next(
                (n for n, c in steps.items() if c == "failure"), None)
            out[rid] = row
        except Exception as exc:  # bounded; keep pinned
            out[rid] = {"error": f"{type(exc).__name__}: {exc}"}
    return out


def diagnose_orchestration(hyp: dict, live: bool = False) -> dict:
    pinned = hyp["pinned_orchestration_snapshot"]["runs"]
    runs = {}
    consistent = True
    zero_delta = True
    for rid, row in pinned.items():
        failing_step = row["failing_step"]
        annotations = row.get("team_annotations", [])
        exit1 = any("exit code 1" in a for a in annotations)
        run_ok = (
            row["conclusion"] == "failure"
            and row["team_conclusion"] == "failure"
            and failing_step == "Run lane cycle"
            and exit1
            and row["validation_step"] == "skipped"
            and row["write_scope_step"] == "skipped"
            and row["audit_conclusion"] == "skipped"
            and row["integrate_conclusion"] == "skipped"
        )
        consistent = consistent and run_ok
        # Zero-delta: every persisted team branch equals the base producer
        # commit; a run whose persist failed has no branch (also zero durable
        # delta, but flagged separately).
        branch_sha = row.get("team_branch_sha")
        persisted = row.get("persist_step") == "success"
        if persisted:
            if branch_sha != BASE_COMMIT:
                zero_delta = False
        runs[rid] = {
            "conclusion": row["conclusion"],
            "failing_step": failing_step,
            "exit_code_1_annotation": exit1,
            "validation_step": row["validation_step"],
            "write_scope_step": row["write_scope_step"],
            "audit_conclusion": row["audit_conclusion"],
            "integrate_conclusion": row["integrate_conclusion"],
            "persist_step": row["persist_step"],
            "team_branch": row.get("team_branch"),
            "team_branch_sha": branch_sha,
            "zero_delta": (branch_sha == BASE_COMMIT) if persisted else None,
            "run_diagnosis_consistent": run_ok,
        }

    # Local corroboration for the resumed run's persisted branch.
    ref = f"refs/remotes/origin/cycle/core/evaluation/{RESUME_FROM}/team"
    local_ref = git("rev-parse", ref).stdout.strip()
    local_ok = local_ref == BASE_COMMIT
    zero_delta = zero_delta and local_ok

    diagnosis = {
        "schema": "lex-evaluation-operational-resume-orchestration-diagnosis/1",
        "failure_class": "AGENT_STEP_EXIT_1_ZERO_DELTA_LOOP",
        "subject_run": RESUME_FROM,
        "base_producer_cycle": BASE_CYCLE,
        "base_producer_commit": BASE_COMMIT,
        "failing_step": "Run lane cycle",
        "exit_code": 1,
        "transient_network_retry": False,
        "validation_step_skipped": True,
        "write_scope_step_skipped": True,
        "audit_integrate_skipped": True,
        "persist_snapshot_zero_delta": zero_delta,
        "resumed_branch_local_ref": ref,
        "resumed_branch_local_sha": local_ref,
        "consecutive_failing_dispatches": 6,
        "runs": runs,
        "candidate_cause": {
            "preferred_model": hyp["pinned_orchestration_snapshot"]
            ["preferred_model_in_core_lane"],
            "preferred_model_catalog_present_at_capture": False,
            "resolved_fallback_model": hyp["pinned_orchestration_snapshot"]
            ["model_health_at_capture"]["resolved_model"],
            "statement": ("The preferred model was absent from the catalog and "
                          "the wrapper resolved a fallback; the agent step then "
                          "exited 1 without a transient-network signature. This "
                          "is a CANDIDATE cause, not an asserted root cause."),
        },
        "undetermined": ("Exact model-side error text: the job-log endpoint "
                         "returns HTTP 403 to an unauthenticated client. Bounded "
                         "and disclosed; never invented."),
        "local_corroboration_ok": local_ok,
        "evidence_source": ("pinned public GitHub REST capture at freeze time"
                            + (" + live refresh" if live else "")),
        "diagnosis_consistent": bool(consistent and zero_delta),
    }
    if live:
        diagnosis["live_refresh"] = live_orchestration(hyp)
    return diagnosis


# --------------------------------------------------------------------------- #
# H1/H3 - replay the frozen v68 gate and compare measurement-bearing fields
# --------------------------------------------------------------------------- #
def replay_v68() -> dict:
    scratch = REPO / REPLAY_OUT
    scratch.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, "-m", "evaluation.v68_item2_precondition_gate",
         "--out", str(scratch)],
        cwd=REPO, capture_output=True, text=True, timeout=300,
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "PYTHONPATH": str(REPO)},
    )
    fresh = json.loads(scratch.read_text(encoding="utf-8")) \
        if scratch.is_file() else {}
    committed = json.loads((REPO / COMMITTED_RESULT).read_text(encoding="utf-8"))
    diffs = []
    for f in REPLAY_FIELDS:
        if canon(committed.get(f)) != canon(fresh.get(f)):
            diffs.append(f)
    pre = fresh.get("preconditions") or {}
    expected = (fresh.get("verdict") == "NOT_YET_DISCRIMINATING"
                and pre.get("P1_rejection_incumbent_leg_landed") is True
                and pre.get("P2_full_flagship_family_regenerated") is False
                and pre.get("P3_packet_of_record_non_vacuous") is False
                and (fresh.get("set_relation_REQUIREMENT_16") or {})
                .get("deficit_roles") == {"server/served": 1}
                and (fresh.get("packet_of_record") or {})
                .get("n_scored_counter_candidates_total") == 0
                and not fresh.get("failed_controls"))
    return {
        "returncode": proc.returncode,
        "replay_path": REPLAY_OUT,
        "replay_sha256": sha256_file(scratch),
        "verdict": fresh.get("verdict"),
        "exit_code": fresh.get("exit_code"),
        "product_mount_head": fresh.get("product_mount_head"),
        "failed_controls": fresh.get("failed_controls"),
        "preconditions": pre,
        "deficit_roles": (fresh.get("set_relation_REQUIREMENT_16") or {})
        .get("deficit_roles"),
        "packet_candidates": (fresh.get("packet_of_record") or {})
        .get("n_scored_counter_candidates_total"),
        "measurement_fields_compared": len(REPLAY_FIELDS),
        "mismatched_fields": diffs,
        "equality": (proc.returncode == 0 and not diffs),
        "not_yet_discriminating_discipline_holds": expected,
        "falsifier_reexecuted": fresh.get("falsifier_reexecuted"),
        "d2_path_scope_probe_reexecuted": fresh.get("d2_path_scope_probe_reexecuted"),
        "universal_174k_benchmark_rerun": fresh.get("universal_174k_benchmark_rerun"),
        "network_calls": fresh.get("network_calls"),
        "no_product_quality_claim": True,
    }


# --------------------------------------------------------------------------- #
# H5 - write-scope static check
# --------------------------------------------------------------------------- #
def write_scope_check(planned: list[str]) -> dict:
    bad = []
    for rel in planned:
        ok = rel in ALLOWED_EXACT or any(rel.startswith(p) for p in ALLOWED_PREFIXES)
        if not ok:
            bad.append(rel)
    # Structural: this instrument itself must live under evaluation/.
    self_rel = str(Path(__file__).resolve().relative_to(REPO))
    self_ok = any(self_rel.startswith(p) for p in ALLOWED_PREFIXES)
    return {"planned_paths": planned, "violations": bad,
            "instrument_path": self_rel, "instrument_in_scope": self_ok,
            "holds": not bad and self_ok}


# --------------------------------------------------------------------------- #
def run(out_path: Path, live: bool = False) -> int:
    started = time.time()
    hyp = json.loads((REPO / HYP_REL).read_text(encoding="utf-8"))

    pins = verify_pins()
    orch = diagnose_orchestration(hyp, live=live)
    replay = replay_v68()
    scope = write_scope_check([
        HYP_REL, FREEZE_REL, f"evaluation/operational_resume_{RUN_ID}.py",
        f"evaluation/run_reused_multiling_prov_tests_{RUN_ID}.py",
        f"evaluation/update_state_{RUN_ID}.py",
        f"tests/evaluation/test_operational_resume_{RUN_ID}.py",
        f"results/evaluation/operational_resume/{RUN_ID}.json",
        REPLAY_OUT,
        f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}.md",
        "state/evaluation.json",
    ])

    # No forbidden invocation in this instrument's own source.
    src = Path(__file__).read_text(encoding="utf-8")
    forbidden = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|"
        r"mapping_free_recall_falsifier|d2_path_scope_probe|"
        r"counter_evidence_quality_benchmark)", src)
    classifier_calls = re.findall(r"classify_verified_row\s*\(", src)

    controls = {
        "C1_claim_artifacts_pin_exact": {"holds": pins["all_match"],
                                         "detail": f"{len(PINS)} artifacts re-hashed"},
        "C2_orchestration_facts_consistent": {
            "holds": orch["diagnosis_consistent"],
            "detail": "all 6 runs fail at 'Run lane cycle' exit 1; "
                      "validation/scope/audit/integrate skipped; persisted "
                      "branches zero-delta on the base commit"},
        "C3_replay_equality": {
            "holds": replay["equality"],
            "detail": {"fields": len(REPLAY_FIELDS),
                       "mismatched": replay["mismatched_fields"]}},
        "C4_not_yet_discriminating_discipline": {
            "holds": replay["not_yet_discriminating_discipline_holds"],
            "detail": {"P1": (replay["preconditions"] or {}).get(
                           "P1_rejection_incumbent_leg_landed"),
                       "P2": (replay["preconditions"] or {}).get(
                           "P2_full_flagship_family_regenerated"),
                       "P3": (replay["preconditions"] or {}).get(
                           "P3_packet_of_record_non_vacuous"),
                       "deficit_roles": replay["deficit_roles"],
                       "packet_candidates": replay["packet_candidates"]}},
        "C5_no_forbidden_invocation": {
            "holds": (not forbidden and not classifier_calls
                      and replay["falsifier_reexecuted"] is False
                      and replay["d2_path_scope_probe_reexecuted"] is False
                      and replay["universal_174k_benchmark_rerun"] is False),
            "detail": {"imports": forbidden, "classifier_calls": classifier_calls}},
        "C6_write_scope_clean": {"holds": scope["holds"],
                                 "detail": scope["violations"]},
        "C7_mount_head_unchanged_since_prior_cycle": {
            "holds": replay["product_mount_head"] ==
            hyp["baseline"]["accepted_product_mount_head_at_freeze"],
            "detail": replay["product_mount_head"]},
    }
    failed = [k for k, v in controls.items() if v.get("holds") is not True]
    verified = not failed

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": DIRECTION_VERSION,
        "run_id": RUN_ID,
        "resumed_run_id": RESUME_FROM,
        "base_producer_cycle": BASE_CYCLE,
        "base_producer_commit": BASE_COMMIT,
        "generated_at_utc": utc_now(),
        "elapsed_s": round(time.time() - started, 3),
        "cycle_class": "OPERATIONAL_RESUME",
        "new_evidence": False,
        "operational_only": True,
        "verdict": ("OPERATIONAL_RESUME_VERIFIED" if verified
                    else "OPERATIONAL_RESUME_INTEGRITY_FAILURE"),
        "exit_code": 0 if verified else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha256_file(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_file(REPO / FREEZE_REL)},
        "product_mount": str(MOUNT),
        "product_mount_head": replay["product_mount_head"],
        "snapshot_pins": pins,
        "orchestration_diagnosis": orch,
        "replay": replay,
        "write_scope": scope,
        "controls": controls,
        "failed_controls": failed,
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "bypass_diagnosis_rerun": False,
        "d2_profile_rerun": False,
        "universal_174k_benchmark_rerun": False,
        "frozen_bar_moved": False,
        "frozen_edit": False,
        "serve_verdict_issued": False,
        "network_calls": ("public GitHub REST read-only orchestration diagnosis"
                          if live else "0 (pinned orchestration capture)"),
        "posture": hyp["posture"],
        "claim_ceiling": hyp["claim_ceiling"],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False,
                                   sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out_path.relative_to(REPO)),
        "verdict": record["verdict"],
        "exit_code": record["exit_code"],
        "failed_controls": failed,
        "mini": {
            "verdict_replay": replay["verdict"],
            "P1": (replay["preconditions"] or {}).get("P1_rejection_incumbent_leg_landed"),
            "P2": (replay["preconditions"] or {}).get("P2_full_flagship_family_regenerated"),
            "P3": (replay["preconditions"] or {}).get("P3_packet_of_record_non_vacuous"),
            "deficit_roles": replay["deficit_roles"],
        },
    }, indent=2))
    return record["exit_code"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    return run(Path(a.out), live=a.live)


if __name__ == "__main__":
    raise SystemExit(main())
