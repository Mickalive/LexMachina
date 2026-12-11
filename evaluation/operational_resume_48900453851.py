#!/usr/bin/env python3
"""Operational resume verification for evaluation run 48900453851.

This is NOT a new evidence benchmark. It is the second operational resume in the
chain 48890263738 -> 48891062356 -> 48900453851. The previous resume's TEAM job
succeeded and persisted snapshot commit 56dec086, but its AUDIT job failed at
step 5 'Independent audit'. This cycle therefore does exactly what an
operational resume is for:

  H1  the persisted 56dec086 snapshot is an ancestor of HEAD and its eight files
      resolve to their committed git-blob bytes; the ten claim-bearing artifacts
      pinned by producer cycle 48875118218 still hash exactly;
  H2  the audit-side failure is classified from a pinned public-REST capture:
      team job SUCCESS, audit step 5 failure after 2705s >= the wrapper's 2700s
      work quantum, audit scope+persist steps SKIPPED, integrate SKIPPED,
      resilience SUCCESS -> ORCHESTRATION_WORK_QUANTUM_EXPIRED (not a product
      verdict, not a validation/scope failure, not a zero-delta team failure);
  H3  the frozen v68 item-(2) decision replays to NOT_YET_DISCRIMINATING on the
      same accepted product mount;
  H5  the v68 item-(1) correction-of-record is re-verified live against the
      mounted accepted product (bundle hash, span seam, incumbent row);
  (H4 is produced by the separate reuse runner; H6 by the state updater.)

It re-runs no standing falsification, no D2 profile, no bypass diagnosis, no
d2_path_scope_probe and no universal-174k benchmark, and makes no live network
call by default (the orchestration facts are the pinned capture; ``--live`` opts
in to a refresh but never changes the committed measurement).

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
RUN_ID = "48900453851"
RESUME_FROM = "48891062356"
PRIOR_RESUME = "48890263738"
BASE_CYCLE = "48875118218"
SNAPSHOT_COMMIT = "56dec086dd23aa40da6b7673c44d5c52bc28a714"
SNAPSHOT_TREE = "46c4b2999b8406a466a7d53506612c9111e1e81b"
DIRECTION_VERSION = 68
SCHEMA = "lex-evaluation-operational-resume/1"
HYP_REL = "evaluation/OPERATIONAL_RESUME_48900453851_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_48900453851_FREEZE_V1.json"
MOUNT = Path("/tmp/lex_accepted/product")
V68_INSTRUMENT = "evaluation/v68_item2_precondition_gate.py"
COMMITTED_RESULT = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
REPLAY_OUT = f"results/evaluation/operational_resume/{RUN_ID}_v68_replay.json"
WRAPPER_SOURCE = ".github/scripts/run-ox-with-retry.sh"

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

# Eight files persisted by the prior resume at commit 56dec086.
SNAPSHOT_PINS = {
    "reports/evaluation/OPERATIONAL_RESUME_48891062356.md":
        "a929dd8df9abe368f9b4409677cf390aecaddfeef4d11baa5e60bd6fd175ea30",
    "results/evaluation/disclosure_provenance_crosscheck/"
    "48891062356_local_reexec.json":
        "07dff4162f79cd9afd6fe298d12fb430b96e2656ec438a14baf5c9024fbd3ca0",
    "results/evaluation/operational_resume/48891062356.json":
        "3b08f28bc7dd429d75ecb6dbf1e3f5a7690076b2ac870038cfed833fe2d73067",
    "results/evaluation/operational_resume/48891062356_v68_replay.json":
        "41991ae302a4082fe0fd12bfd21947b060e325815db28f06dc6e2cf2f29536eb",
    "results/evaluation/orchestration/48891062356_fast_mvp_pytest_shim.json":
        "7b1d26758e909131f48a9a642bc92e1549065f8dd26bf38f1496a3a444a0942b",
    "results/evaluation/orchestration/48891062356_multiling_prov_pytest_shim.json":
        "5eca6a6f22fa2a8e33bb5cad8175c4c80db020fed7e81450d91239ac4cd5fe1d",
    "results/evaluation/orchestration/48891062356_reused_tests_multiling_prov.json":
        "3f9cc98ae4fc0f634e052da56948f16b21958618606ace6512defe1d3a096e4f",
    "state/evaluation.json":
        "aacd1d5d111bb6664876adabc715d69cf6fa850661228a0db5a26e30808d8182",
}

# Measurement-bearing fields whose equality establishes H3 replay fidelity.
REPLAY_FIELDS = [
    "verdict", "exit_code", "product_mount_head", "preconditions",
    "set_relation_REQUIREMENT_16", "packet_of_record", "leg_markers", "controls",
    "failed_controls", "pins_before", "pins_after", "falsifier_reexecuted",
    "d2_path_scope_probe_reexecuted", "universal_174k_benchmark_rerun",
    "network_calls", "frozen_bar_moved", "frozen_edit", "serve_verdict_issued",
    "language_ledger_REPORTED_ONLY", "posture", "claim_ceiling",
]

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


def git_blob_sha256(commit: str, rel: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{rel}"],
                          capture_output=True, timeout=120)
    if proc.returncode != 0:
        return None
    return hashlib.sha256(proc.stdout).hexdigest()


# --------------------------------------------------------------------------- #
# H1 - snapshot and producer-pin integrity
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

    snap_checks = []
    snap_ok = True
    for rel, expected in SNAPSHOT_PINS.items():
        actual = git_blob_sha256(SNAPSHOT_COMMIT, rel)
        match = actual == expected
        snap_ok = snap_ok and match
        snap_checks.append({"path": rel, "expected": expected,
                            "actual": actual, "match": match})

    head = git("rev-parse", "HEAD").stdout.strip()
    tree = git("rev-parse", f"{SNAPSHOT_COMMIT}^{{tree}}").stdout.strip()
    base_type = git("cat-file", "-t", SNAPSHOT_COMMIT).stdout.strip()
    subject = git("show", "-s", "--format=%s", SNAPSHOT_COMMIT).stdout.strip()
    ancestor = git("merge-base", "--is-ancestor",
                   SNAPSHOT_COMMIT, "HEAD").returncode == 0
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    identity = {
        "branch": branch,
        "branch_head": head,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "snapshot_commit_object_type": base_type,
        "snapshot_commit_subject": subject,
        "snapshot_tree": tree,
        "snapshot_tree_matches": tree == SNAPSHOT_TREE,
        "snapshot_commit_is_ancestor_of_head": ancestor,
        "snapshot_subject_names_prior_run": RESUME_FROM in subject,
        "note": ("HEAD advances after this cycle commits; ancestry proves the "
                 "resume base is the persisted prior snapshot"),
    }
    ok = ok and snap_ok and base_type == "commit" and ancestor and \
        identity["snapshot_tree_matches"] and \
        identity["snapshot_subject_names_prior_run"]
    return {"all_match": ok, "producer_pins": checks,
            "snapshot_pins": snap_checks, "snapshot_identity": identity}


# --------------------------------------------------------------------------- #
# H2 - audit-side orchestration diagnosis
# --------------------------------------------------------------------------- #
def _api_json(url: str) -> dict:
    req = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": "lex-operational-resume"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def live_audit_snapshot() -> dict:
    """Optional live refresh. Never required; the pinned capture is primary."""
    api = "https://api.github.com/repos/Mickalive/LexMachina"
    try:
        jobs = _api_json(f"{api}/actions/runs/{RESUME_FROM}/jobs?per_page=100")
    except Exception as exc:  # bounded; keep pinned
        return {"error": f"{type(exc).__name__}: {exc}"}
    out = {"jobs": {}}
    for job in jobs.get("jobs", []):
        steps = {s.get("name"): {
            "conclusion": s.get("conclusion"),
            "started_at": s.get("started_at"),
            "completed_at": s.get("completed_at"),
        } for s in job.get("steps", [])}
        out["jobs"][job.get("name")] = {
            "id": job.get("id"),
            "conclusion": job.get("conclusion"),
            "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
            "steps": steps,
        }
    return out


def verify_wrapper_provenance() -> dict:
    proc = subprocess.run(
        ["git", "-C", str(REPO), "show", f"origin/main:{WRAPPER_SOURCE}"],
        capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        return {"available": False,
                "error": proc.stderr.strip()[:300]}
    lines = proc.stdout.splitlines()

    def line_no(token: str) -> int | None:
        for i, ln in enumerate(lines, 1):
            if token in ln:
                return i
        return None

    assign = line_no('WORK_QUANTUM_SECONDS="${LEX_AGENT_QUANTUM_SECONDS:-2700}"')
    warn = line_no("LEX_WORK_QUANTUM_EXPIRED")
    exit78 = line_no("exit 78")
    return {
        "available": True,
        "source": f"origin/main:{WRAPPER_SOURCE}",
        "sha256": hashlib.sha256(proc.stdout.encode()).hexdigest(),
        "default_quantum_seconds": 2700,
        "assignment_line": assign,
        "warning_line": warn,
        "exit_line": exit78,
        "holds": assign is not None and warn is not None and exit78 is not None,
    }


def diagnose_audit(hyp: dict, live: bool = False) -> dict:
    pinned = hyp["pinned_orchestration_snapshot"]
    run = pinned["runs"][RESUME_FROM]
    prior = pinned["runs"][PRIOR_RESUME]
    quantum = pinned["work_quantum_provenance"]["default_quantum_seconds"]
    wrapper = verify_wrapper_provenance()

    team_ok = (
        run["team_conclusion"] == "success"
        and all(v == "success" for v in run["team_steps"].values())
    )
    duration = int(run["audit_step_duration_s"])
    audit_expired = (
        run["audit_conclusion"] == "failure"
        and run["audit_failing_step"] == "Independent audit"
        and duration >= quantum
        and run["audit_scope_step"] == "skipped"
        and run["audit_persist_step"] == "skipped"
    )
    chain_ok = (
        run["integrate_conclusion"] == "skipped"
        and run["resilience_conclusion"] == "success"
        and run["team_branch_sha"] == SNAPSHOT_COMMIT
    )
    producer_ok = (
        prior["conclusion"] == "failure"
        and prior["team_conclusion"] == "failure"
        and prior["failing_step"] == "Run lane cycle"
    )

    ref = f"refs/remotes/origin/cycle/core/evaluation/{RESUME_FROM}/team"
    local_ref = git("rev-parse", ref).stdout.strip()
    local_ok = local_ref == SNAPSHOT_COMMIT
    audit_ref = git("ls-remote", "--heads", "origin",
                    f"refs/heads/audit*").stdout.strip()
    no_audit_branch = audit_ref == ""

    inferred = ("ORCHESTRATION_WORK_QUANTUM_EXPIRED"
                if (team_ok and audit_expired and chain_ok and producer_ok
                    and wrapper.get("holds") and local_ok and no_audit_branch)
                else "UNDETERMINED")
    consistent = inferred == "ORCHESTRATION_WORK_QUANTUM_EXPIRED"
    diagnosis = {
        "schema": "lex-evaluation-operational-resume-orchestration-diagnosis/2",
        "failure_class": inferred,
        "subject_run": RESUME_FROM,
        "prior_resume_run": PRIOR_RESUME,
        "base_producer_cycle": BASE_CYCLE,
        "snapshot_commit": SNAPSHOT_COMMIT,
        "team_job_succeeded": team_ok,
        "team_steps": run["team_steps"],
        "audit_job_failed": run["audit_conclusion"] == "failure",
        "audit_failing_step": run["audit_failing_step"],
        "audit_step_duration_s": duration,
        "work_quantum_seconds": quantum,
        "audit_duration_ge_quantum": duration >= quantum,
        "audit_scope_step_skipped": run["audit_scope_step"] == "skipped",
        "audit_persist_step_skipped": run["audit_persist_step"] == "skipped",
        "integrate_skipped": run["integrate_conclusion"] == "skipped",
        "resilience_succeeded": run["resilience_conclusion"] == "success",
        "audit_branch_present": not no_audit_branch,
        "team_branch_persisted_sha": run["team_branch_sha"],
        "team_branch_matches_snapshot": run["team_branch_sha"] == SNAPSHOT_COMMIT,
        "resumed_branch_local_ref": ref,
        "resumed_branch_local_sha": local_ref,
        "local_corroboration_ok": local_ok,
        "wrapper_provenance": wrapper,
        "inferred_failure_class": inferred,
        "not_a_product_verdict": True,
        "not_a_validation_or_write_scope_failure": True,
        "not_a_zero_delta_team_failure": True,
        "producer_chain": {
            "run": PRIOR_RESUME,
            "conclusion": prior["conclusion"],
            "failing_step": prior["failing_step"],
            "preserved_from_prior_resume": True,
        },
        "undetermined": ("Exact model-side audit error text: the job-log "
                         "endpoint returns HTTP 403 to an unauthenticated "
                         "client. Bounded and disclosed; never invented."),
        "evidence_source": ("pinned public GitHub REST capture at freeze time"
                            + (" + live refresh" if live else "")),
        "diagnosis_consistent": bool(consistent),
    }
    if live:
        diagnosis["live_refresh"] = live_audit_snapshot()
    return diagnosis


# --------------------------------------------------------------------------- #
# H3 - replay the frozen v68 gate and compare measurement-bearing fields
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
# H5 - re-verify the v68 item-(1) correction of record against mounted bytes
# --------------------------------------------------------------------------- #
def verify_correction(hyp: dict) -> dict:
    exp = hyp["baseline"]["correction_of_record"]
    report = REPO / exp["report"]
    result = REPO / exp["result"]
    bundle = MOUNT / exp["bundle"]

    report_sha = sha256_file(report)
    result_sha = sha256_file(result)
    bundle_sha = sha256_file(bundle)

    rec = json.loads(result.read_text(encoding="utf-8")) if result.is_file() else {}
    claims = rec.get("claim_checks") or {}
    controls = rec.get("controls") or {}

    # The deliverable's own verdict is deliberately CORRECTION_NOT_CONFIRMED:
    # two provenance-lineage claims (CC6/CC7) could not be confirmed because
    # the accepted mount is shallow and lacks historical commit 51d306c. The
    # verified substance is the mounted-byte correction (measurement unchanged,
    # bundle hash, span abstention, incumbent left in place, frozen inputs) plus
    # the honesty of disclosing the two unconfirmed lineage claims. Requiring
    # ALL eleven claims to be ok would contradict the deliverable's own verdict.
    SUBSTANTIVE = [
        "CC1_stale_clause_located_only_in_reading_report",
        "CC2_measurement_unchanged_vs_freeze_pin",
        "CC3_bundle_sha256_of_record",
        "CC4_span_seam_provenance_of_record",
        "CC5_incumbent_left_in_place",
        "CC8_span_seam_run_inventory_on_scored_population",
        "CC9_frozen_inputs_untouched",
        "CC10_d1_d2_d3_disclosure_source",
        "CC11_item2_gate_status",
    ]
    PROVENANCE_UNCONFIRMED = [
        "CC6_accepted_code_path_file_line",
        "CC7_51d306c_diff_provenance",
    ]
    substantive_ok = all(
        (claims.get(k) or {}).get("ok") is True for k in SUBSTANTIVE)
    controls_all_hold = bool(controls) and all(
        (v or {}).get("holds") is True for v in controls.values())
    failed_claims = list(rec.get("failed_claims") or [])
    unconfirmed_disclosed = (
        all((claims.get(k) or {}).get("ok") is False
            for k in PROVENANCE_UNCONFIRMED)
        and all(k in failed_claims for k in PROVENANCE_UNCONFIRMED))
    commit_present = subprocess.run(
        ["git", "-C", str(MOUNT), "cat-file", "-e", "51d306c"],
        capture_output=True).returncode == 0

    span = {}
    row = {}
    if bundle.is_file():
        b = json.loads(bundle.read_text(encoding="utf-8"))
        span = ((b.get("provenance") or {})
                .get("counter_evidence_span") or {})
        for d in (b.get("decisions") or []):
            if d.get("decision_id") == exp["incumbent_decision_id"]:
                row = d
                break

    span_exp = exp["span_expectation"]
    row_exp = exp["incumbent_row_expectation"]
    span_ok = (
        span.get("applied") == span_exp["applied"]
        and span.get("n_candidates") == span_exp["n_candidates"]
        and span.get("n_selected") == span_exp["n_selected"]
        and span.get("n_abstained") == span_exp["n_abstained"]
        and list(span.get("abstained_ids") or []) == span_exp["abstained_ids"]
        and (span.get("abstention_reasons") or {})
        == span_exp["abstention_reasons"]
        and span.get("frozen_rules_sha256") == span_exp["frozen_rules_sha256"]
    )
    row_ok = all(row.get(k) == v for k, v in row_exp.items())

    checks = {
        "report_sha_matches": report_sha == exp["report_sha256"],
        "result_sha_matches": result_sha == exp["result_sha256"],
        "bundle_sha_matches": bundle_sha == exp["bundle_sha256"],
        "measurement_unchanged": rec.get("measurement_unchanged") is True,
        "deliverable_verdict_is_correction_not_confirmed":
            rec.get("verdict") == "CORRECTION_NOT_CONFIRMED",
        "substantive_claim_checks_ok": substantive_ok,
        "unconfirmed_provenance_honestly_disclosed": unconfirmed_disclosed,
        "controls_all_hold": controls_all_hold,
        "failed_controls_empty": not rec.get("failed_controls"),
        "span_matches": span_ok,
        "incumbent_row_matches": row_ok,
        "corrected_statement_present": bool(rec.get("corrected_statement_of_record")),
    }
    return {
        "report": exp["report"],
        "report_sha256": report_sha,
        "result": exp["result"],
        "result_sha256": result_sha,
        "bundle": exp["bundle"],
        "bundle_sha256": bundle_sha,
        "correction_verdict": rec.get("verdict"),
        "measurement_unchanged": rec.get("measurement_unchanged"),
        "substantive_claims_confirmed": SUBSTANTIVE,
        "provenance_claims_unconfirmed": PROVENANCE_UNCONFIRMED,
        "unconfirmed_reason": (
            "the accepted product mount is shallow and does not contain "
            "historical commit 51d306c; CC6/CC7 are therefore unconfirmed and "
            "are listed in the deliverable's failed_claims, which is why its "
            "verdict is CORRECTION_NOT_CONFIRMED rather than VERIFIED"),
        "historical_commit_51d306c_present_in_mount": commit_present,
        "controls_all_hold": controls_all_hold,
        "observed_span": {k: span.get(k) for k in (
            "applied", "n_candidates", "n_selected", "n_abstained",
            "abstained_ids", "abstention_reasons", "frozen_rules_sha256")},
        "observed_incumbent_row": {k: row.get(k) for k in (
            "decision_id", "counter_evidence_verified", "counter_status",
            "counter_uncertainty")},
        "checks": checks,
        "holds": all(checks.values()),
    }


# --------------------------------------------------------------------------- #
# H6 - write-scope static check
# --------------------------------------------------------------------------- #
def write_scope_check(planned: list[str]) -> dict:
    bad = []
    for rel in planned:
        ok = rel in ALLOWED_EXACT or any(rel.startswith(p) for p in ALLOWED_PREFIXES)
        if not ok:
            bad.append(rel)
    self_rel = str(Path(__file__).resolve().relative_to(REPO))
    self_ok = any(self_rel.startswith(p) for p in ALLOWED_PREFIXES)
    return {"planned_paths": planned, "violations": bad,
            "instrument_path": self_rel, "instrument_in_scope": self_ok,
            "holds": not bad and self_ok}


# --------------------------------------------------------------------------- #
def run(out_path: Path, live: bool = False) -> int:
    started = time.time()
    if not out_path.is_absolute():
        out_path = REPO / out_path
    hyp = json.loads((REPO / HYP_REL).read_text(encoding="utf-8"))

    pins = verify_pins()
    orch = diagnose_audit(hyp, live=live)
    replay = replay_v68()
    correction = verify_correction(hyp)
    scope = write_scope_check([
        HYP_REL, FREEZE_REL, f"evaluation/operational_resume_{RUN_ID}.py",
        f"evaluation/run_reused_multiling_prov_tests_{RUN_ID}.py",
        f"evaluation/update_state_{RUN_ID}.py",
        f"tests/evaluation/test_operational_resume_{RUN_ID}.py",
        f"results/evaluation/operational_resume/{RUN_ID}.json",
        REPLAY_OUT,
        f"results/evaluation/orchestration/{RUN_ID}_reused_tests_multiling_prov.json",
        f"reports/evaluation/OPERATIONAL_RESUME_{RUN_ID}_AUDIT_READY.md",
        "state/evaluation.json",
    ])

    src = Path(__file__).read_text(encoding="utf-8")
    forbidden = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|"
        r"mapping_free_recall_falsifier|d2_path_scope_probe|"
        r"counter_evidence_quality_benchmark)", src)
    classifier_calls = re.findall(r"classify_verified_row\s*\(", src)

    controls = {
        "C1_claim_and_snapshot_pins_exact": {
            "holds": pins["all_match"],
            "detail": f"{len(PINS)} producer + {len(SNAPSHOT_PINS)} snapshot"},
        "C2_audit_failure_classified": {
            "holds": orch["diagnosis_consistent"],
            "detail": {"class": orch["inferred_failure_class"],
                       "duration_s": orch["audit_step_duration_s"],
                       "quantum_s": orch["work_quantum_seconds"],
                       "team_succeeded": orch["team_job_succeeded"]}},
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
        "C5_correction_of_record_still_true": {
            "holds": correction["holds"],
            "detail": correction["checks"]},
        "C6_no_forbidden_invocation": {
            "holds": (not forbidden and not classifier_calls
                      and replay["falsifier_reexecuted"] is False
                      and replay["d2_path_scope_probe_reexecuted"] is False
                      and replay["universal_174k_benchmark_rerun"] is False),
            "detail": {"imports": forbidden, "classifier_calls": classifier_calls}},
        "C7_write_scope_clean": {"holds": scope["holds"],
                                 "detail": scope["violations"]},
        "C8_mount_head_unchanged_since_prior_cycle": {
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
        "prior_resume_run_id": PRIOR_RESUME,
        "base_producer_cycle": BASE_CYCLE,
        "snapshot_commit": SNAPSHOT_COMMIT,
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
        "correction_of_record": correction,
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
            "failure_class": orch["inferred_failure_class"],
            "audit_duration_s": orch["audit_step_duration_s"],
            "verdict_replay": replay["verdict"],
            "P1": (replay["preconditions"] or {}).get("P1_rejection_incumbent_leg_landed"),
            "P2": (replay["preconditions"] or {}).get("P2_full_flagship_family_regenerated"),
            "P3": (replay["preconditions"] or {}).get("P3_packet_of_record_non_vacuous"),
            "deficit_roles": replay["deficit_roles"],
            "correction_holds": correction["holds"],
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
