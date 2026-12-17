#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50174415589.

Resumes the persisted producer snapshot of run 50165849789 (team ref
0550f8e8, cycle 50165849789 deliverable / operational resume of 50162312530)
WITHOUT restarting or overwriting it.  Under the hypothesis frozen before
execution in evaluation/OPERATIONAL_RESUME_50174415589_HYPOTHESIS_V1.json:

  H1  snapshot git facts for 50165849789: durable delta WAS persisted
      (team ref == 0550f8e8, subject names the run, committed snapshot state
      stamps proposed_run_id/github_run 50165849789), origin/lab/evaluation
      unmoved at 84ad0cee, no audit ref.  The snapshot state is read from the
      committed tree of SNAPSHOT_HEAD, never from the working tree, so the
      check stays valid after this run's own state update.

  H2  50165849789 pack integrity (verdict/controls, replication identity,
      freeze pins, all 13 prior_pack_pins one hop back, every sha256 prefix
      cited by the AUDIT_READY report resolving to committed bytes - by file
      sha256 or by git blob id where the report cites a blob - the preserved
      attempt-1 failure with a byte-identical success rule, reused/shim
      totals, post-update recheck and state integrity), recomputed from
      bytes - never taken from the prior report.

  H3  state integrity of both state files (mandatory fields, direction 68,
      evidence refs resolving, no duplicates, posture flags false).

  H4  v68 item-(2) precondition triple recomputed on the CURRENT accepted
      product mount with the frozen definitions of cycle 48875118218.  Never
      verdict-bearing; a missing mount is recorded NOT_MEASURED_MOUNT_ABSENT
      and is never counted as a pass.

  O5  orchestration evidence for run 50165849789 from pinned public-API
      captures (reported only, never verdict-bearing): team step-6 quantum
      death at 2706s, snapshot persisted by the always() step, audit and
      integrate skipped, four check-run annotations, job logs HTTP 403.

  O6  quantum-death classification of 50165849789 by re-applying the frozen
      ledger rule (disclosed: outside the frozen population), the pinned
      wrapper's LEX_ZERO_DELTA_REPAIR reachability record (14/14), the
      annotation-provenance facts, and the re-counted historical failure
      modes (reported only).

No network calls are made by this instrument (git ls-remote is a recorded
diagnostic, not a control).  No frozen bar, rubric, threshold or verdict
contract is read, edited or moved; no serve verdict is issued; no posture
flag changes; no falsifier, d2 probe or universal-174k benchmark is run.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation import v68_item2_precondition_gate as G  # noqa: E402

RUN_ID = "50174415589"
RESUMED = "50165849789"
SNAPSHOT_HEAD = "0550f8e8c1cf0b35773f881fc5368259d6d62dfc"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50174415589_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50174415589_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50174415589.py"

# 50165849789 pack under verification (immutable, never overwritten)
P_VERIF_REL = "results/evaluation/operational_resume_50165849789/verification.json"
P_REPL_REL = "results/evaluation/operational_resume_50165849789/verification_replication.json"
P_POSTCHECK_REL = ("results/evaluation/operational_resume_50165849789/"
                   "verification_post_update_recheck.json")
P_STATEINT_REL = ("results/evaluation/operational_resume_50165849789/"
                  "state_integrity_post_update.json")
P_ATTEMPT1_REL = ("results/evaluation/operational_resume_50165849789/"
                  "verification_attempt1_prefix_table_defect.json")
P_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_V1.json"
P_FREEZE_ATTEMPT1_REL = "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_V1_ATTEMPT1.json"
P_AMENDMENT_REL = "evaluation/OPERATIONAL_RESUME_50165849789_FREEZE_AMENDMENT_V1.json"
P_HYP_REL = "evaluation/OPERATIONAL_RESUME_50165849789_HYPOTHESIS_V1.json"
P_INSTRUMENT_REL = "evaluation/operational_resume_50165849789.py"
P_TEST_REL = "tests/evaluation/test_operational_resume_50165849789.py"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50165849789_AUDIT_READY.md"
P_REUSED_REL = "results/evaluation/orchestration/50162312530_reused_tests_multiling_prov.json"
P_CONTRACT_SHIM_REL = ("results/evaluation/orchestration/"
                       "50165849789_resume_contract_pytest_shim.json")
P_STATE_SHIM_REL = "results/evaluation/orchestration/50165849789_state_integrity_gate_shim.json"
P_MANIFEST_REL = "results/evaluation/orchestration/50165849789_github_api/MANIFEST.json"
REPRO_DIR_REL = "results/evaluation/operational_resume_50165849789/local_audit_leg_repro"

# 50162312530 chain pack: the pack the 50165849789 freeze pins under
# prior_pack_pins_FROZEN (one hop further back in the resume chain).
CHAIN_VERIF_REL = "results/evaluation/operational_resume_50162312530/verification.json"
CHAIN_REPL_REL = "results/evaluation/operational_resume_50162312530/verification_replication.json"
CHAIN_POSTCHECK_REL = ("results/evaluation/operational_resume_50162312530/"
                       "verification_post_update_recheck.json")
CHAIN_STATEINT_REL = ("results/evaluation/operational_resume_50162312530/"
                      "state_integrity_post_update.json")
CHAIN_HYP_REL = "evaluation/OPERATIONAL_RESUME_50162312530_HYPOTHESIS_V1.json"
CHAIN_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50162312530_FREEZE_V1.json"
CHAIN_INSTRUMENT_REL = "evaluation/operational_resume_50162312530.py"
CHAIN_TEST_REL = "tests/evaluation/test_operational_resume_50162312530.py"
CHAIN_RUNNER_REL = "evaluation/run_reused_multiling_prov_tests_50162312530.py"
CHAIN_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50162312530_AUDIT_READY.md"
CHAIN_REUSED_REL = P_REUSED_REL
CHAIN_MANIFEST_REL = "results/evaluation/orchestration/50162312530_github_api/MANIFEST.json"
CHAIN_SHIM_REL = "results/evaluation/orchestration/50162312530_state_integrity_gate_shim.json"

API_DIR_REL = "results/evaluation/orchestration/50174415589_github_api"
PRIOR_API_DIR_REL = "results/evaluation/orchestration/50165849789_github_api"
REACH_REL = "results/evaluation/operational_resume_50174415589/wrapper_reachability/reachability.json"
REACH_INSTRUMENT_REL = "evaluation/wrapper_annotation_reachability_50174415589.py"
LEDGER_HYP_REL = "evaluation/QUANTUM_DEATH_LEDGER_HYPOTHESIS.json"
P_488_RESULT_REL = "results/evaluation/v68_item2_precondition_gate/48875118218.json"
HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
MOUNT = G.MOUNT

QUANTUM_SECONDS = 2700
ZERO_DELTA_TOKEN = "LEX_ZERO_DELTA_REPAIR"

# sha256 prefixes cited by the 50165849789 report, with the files they are
# asserted to describe and how the prefix is expected to resolve.  Verified
# against committed bytes, never trusted.  kind "blob" means the report cites
# a git blob id (embedded in the reference-wrapper file name), resolved via
# `git ls-tree`, not a file sha256.
REPORT_SHA_CLAIMS = {
    "own_verification": ("2ff23624", P_VERIF_REL, "sha256"),
    "own_replication": ("b35e67ed", P_REPL_REL, "sha256"),
    "own_freeze": ("ee59a185", P_FREEZE_REL, "sha256"),
    "own_instrument": ("d83707dc", P_INSTRUMENT_REL, "sha256"),
    "own_hypothesis": ("e995dbe8", P_HYP_REL, "sha256"),
    "own_contract_test": ("f4d4e37d", P_TEST_REL, "sha256"),
    "own_api_manifest": ("fbeb9d1f", P_MANIFEST_REL, "sha256"),
    "own_repro_manifest": ("d63fce9a", f"{REPRO_DIR_REL}/REPRO_MANIFEST.json", "sha256"),
    "own_resume_contract_shim": ("d3be9902", P_CONTRACT_SHIM_REL, "sha256"),
    "own_state_integrity_shim": ("a9a7c4ea", P_STATE_SHIM_REL, "sha256"),
    "own_attempt1_freeze": ("5c9500dd", P_FREEZE_ATTEMPT1_REL, "sha256"),
    "own_attempt1_output": ("dfb0eb24", P_ATTEMPT1_REL, "sha256"),
    "own_post_update_recheck": ("1c2a58d4", P_POSTCHECK_REL, "sha256"),
    "prior_verification": ("43f2ca66", CHAIN_VERIF_REL, "sha256"),
    "prior_freeze": ("ed4964fe", CHAIN_FREEZE_REL, "sha256"),
    "prior_instrument": ("2d014d2d", CHAIN_INSTRUMENT_REL, "sha256"),
    "prior_hypothesis": ("8f713b50", CHAIN_HYP_REL, "sha256"),
    "prior_contract_test": ("f3d0d208", CHAIN_TEST_REL, "sha256"),
    "prior_runner": ("8d000dc9", CHAIN_RUNNER_REL, "sha256"),
    "prior_reused_artifact": ("f2c334d5", CHAIN_REUSED_REL, "sha256"),
    "prior_post_update_recheck": ("fa35584e", CHAIN_POSTCHECK_REL, "sha256"),
    "prior_api_manifest": ("9d11830e", CHAIN_MANIFEST_REL, "sha256"),
    "chain_verification": ("77e47db6", "results/evaluation/operational_resume_50158548544/verification.json", "sha256"),
    "chain_replication": ("1ca1d017", "results/evaluation/operational_resume_50158548544/verification_replication.json", "sha256"),
    "chain_hypothesis": ("d91b5e1e", "evaluation/OPERATIONAL_RESUME_50158548544_HYPOTHESIS_V1.json", "sha256"),
    "chain_freeze": ("31a26509", "evaluation/OPERATIONAL_RESUME_50158548544_FREEZE_V1.json", "sha256"),
    "chain_instrument": ("1dda184e", "evaluation/operational_resume_50158548544.py", "sha256"),
    "chain_contract_test": ("36ee249b", "tests/evaluation/test_operational_resume_50158548544.py", "sha256"),
    "chain_runner": ("9a596dad", "evaluation/run_reused_multiling_prov_tests_50158548544.py", "sha256"),
    "disclosure_restore": ("07dff416", "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json", "sha256"),
    "rules_label": ("4457e971", G.RULES_REL, "sha256"),
    "accepted_instrument": ("aac86527", G.ACCEPTED_INSTRUMENT_REL, "sha256"),
    "wrapper_reference_blob": ("c8b4e9e9",
                               f"{REPRO_DIR_REL}/reference_wrapper_origin_main_c8b4e9e9.sh",
                               "blob"),
}

MODE_A_ANNOTATION = "LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass before agent work is dispatched."
MODE_B_ANNOTATION_PREFIX = "LEX_WORK_QUANTUM_EXPIRED"
AUDIT_STEP_EXIT_1 = "Process completed with exit code 1."


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p: Path) -> str | None:
    return G.sha256_file(p)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=60)
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None


def git_show_json(rev: str, rel: str) -> dict | None:
    try:
        p = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, text=True, timeout=30)
        return json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else None
    except Exception:
        return None


def ls_remote_diagnostic() -> dict:
    """Diagnostic only (excluded from controls): remote refs for the resumed run."""
    refs = [f"refs/heads/cycle/core/evaluation/{RESUMED}/team",
            f"refs/heads/cycle/core/evaluation/{RESUMED}/audit",
            "refs/heads/lab/evaluation"]
    out: dict = {"attempted": True, "refs": {}}
    try:
        p = subprocess.run(["git", "-C", str(REPO), "ls-remote", "origin", *refs],
                           capture_output=True, text=True, timeout=60)
        out["returncode"] = p.returncode
        for line in (p.stdout or "").splitlines():
            parts = line.split()
            if len(parts) == 2:
                out["refs"][parts[1]] = parts[0]
    except Exception as exc:  # recorded, never a control failure
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


# --------------------------------------------------------------------------- #
# H1
# --------------------------------------------------------------------------- #
def h1_snapshot_facts() -> dict:
    subject = git("show", "-s", "--format=%s", SNAPSHOT_HEAD)
    lab_eval = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    ref_sources = {"lab_evaluation": "local" if lab_eval else "ls-remote",
                   "team": "local" if team_ref else "ls-remote",
                   "audit": "local" if audit_ref else "ls-remote"}
    remote = {}
    if lab_eval is None or team_ref is None or audit_ref is None:
        remote = ls_remote_diagnostic()["refs"]
        if lab_eval is None:
            lab_eval = remote.get("refs/heads/lab/evaluation")
        if team_ref is None:
            team_ref = remote.get(f"refs/heads/cycle/core/evaluation/{RESUMED}/team")
        if audit_ref is None:
            audit_ref = remote.get(f"refs/heads/cycle/core/evaluation/{RESUMED}/audit")
    remote_audit_present = (audit_ref is not None
                            or f"refs/heads/cycle/core/evaluation/{RESUMED}/audit" in remote)
    state = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json") or {}
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head": team_ref == SNAPSHOT_HEAD,
        "snapshot_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab_eval == PREDECESSOR_HEAD,
        "no_local_audit_ref": audit_ref is None,
        "no_remote_audit_ref": remote_audit_present is False,
        "snapshot_state_stamps_resumed_run": state.get("proposed_run_id") == int(RESUMED)
        and state.get("github_run") == int(RESUMED),
        "snapshot_state_direction_68": state.get("direction_version") == 68,
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "snapshot_head": SNAPSHOT_HEAD, "snapshot_subject": subject,
        "origin_lab_evaluation_ref": lab_eval,
        "origin_team_snapshot_ref": team_ref,
        "origin_audit_ref_local": audit_ref,
        "remote_audit_ref_present": remote_audit_present,
        "ref_sources": ref_sources,
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "state_direction_version_in_snapshot": state.get("direction_version"),
        "durable_delta_persisted": bool(team_ref == SNAPSHOT_HEAD and RESUMED in (subject or "")),
        "promotion_landed": bool(lab_eval == SNAPSHOT_HEAD),
    }


# --------------------------------------------------------------------------- #
# H2 - report sha-prefix resolution over committed bytes (sha256 AND git blob)
# --------------------------------------------------------------------------- #
def cited_prefixes(report_text: str) -> list[str]:
    return sorted(set(re.findall(r"`([0-9a-f]{8})…`", report_text)))


def resolve_prefixes(prefixes: list[str]) -> dict:
    """Hash candidate committed files once; also index git blob ids, because
    one cited prefix (the reference wrapper's) is a blob id, not a sha256."""
    listed = git("ls-files", "results", "evaluation", "tests", "reports", "state") or ""
    files = [p for p in listed.splitlines() if p]
    by_pre: dict[str, list[str]] = {}
    hashed = 0
    for rel in files:
        p = REPO / rel
        try:
            if p.is_file() and p.stat().st_size <= 20_000_000:
                h = sha(p)
                if h:
                    by_pre.setdefault(h[:8], []).append(rel)
                    hashed += 1
        except Exception:
            continue
    blobs: dict[str, list[str]] = {}
    tree = git("ls-tree", "-r", "HEAD") or ""
    for line in tree.splitlines():
        parts = line.split("\t")
        if len(parts) != 2:
            continue
        meta = parts[0].split()          # <mode> <type> <sha>
        if len(meta) >= 3 and meta[1] == "blob":
            blobs.setdefault(meta[2][:8], []).append(parts[1])
    resolution, kinds = {}, {}
    for pre in prefixes:
        if pre in by_pre:
            resolution[pre] = by_pre[pre]
            kinds[pre] = "sha256"
        elif pre in blobs:
            resolution[pre] = blobs[pre]
            kinds[pre] = "git_blob_sha1"
        else:
            resolution[pre] = []
            kinds[pre] = "unresolved"
    return {"resolution": resolution, "resolution_kind": kinds,
            "n_files_hashed": hashed, "n_prefixes": len(prefixes),
            "n_blob_indexed": sum(len(v) for v in blobs.values())}


def h2_pack_integrity() -> dict:
    ver_path = REPO / P_VERIF_REL
    ver = load_json(ver_path) if ver_path.is_file() else {}
    repl = load_json(REPO / P_REPL_REL) if (REPO / P_REPL_REL).is_file() else {}
    postcheck = load_json(REPO / P_POSTCHECK_REL) if (REPO / P_POSTCHECK_REL).is_file() else {}
    attempt1 = load_json(REPO / P_ATTEMPT1_REL) if (REPO / P_ATTEMPT1_REL).is_file() else {}
    freeze = load_json(REPO / P_FREEZE_REL) if (REPO / P_FREEZE_REL).is_file() else {}
    freeze_a1 = (load_json(REPO / P_FREEZE_ATTEMPT1_REL)
                 if (REPO / P_FREEZE_ATTEMPT1_REL).is_file() else {})
    report_text = ((REPO / P_REPORT_REL).read_text(encoding="utf-8")
                   if (REPO / P_REPORT_REL).is_file() else "")
    m = re.search(r"verification\.json`?\s*\(sha256 `([0-9a-f]{8})…`", report_text)
    claimed_prefix = m.group(1) if m else None
    controls = ver.get("controls") or {}
    v2 = {k: v for k, v in ver.items() if k not in ("generated_at_utc", "elapsed_s")}
    r2 = {k: v for k, v in repl.items() if k not in ("generated_at_utc", "elapsed_s")}
    reused = load_json(REPO / P_REUSED_REL) if (REPO / P_REUSED_REL).is_file() else {}
    contract = load_json(REPO / P_CONTRACT_SHIM_REL) if (REPO / P_CONTRACT_SHIM_REL).is_file() else {}
    stateshim = load_json(REPO / P_STATE_SHIM_REL) if (REPO / P_STATE_SHIM_REL).is_file() else {}
    totals = reused.get("totals") or {}
    ml_totals = reused.get("multilingual_provenance_totals") or {}
    rc_totals = reused.get("resume_contract_totals") or {}
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    manifest = load_json(REPO / P_MANIFEST_REL) if (REPO / P_MANIFEST_REL).is_file() else {}
    hist_path = REPO / "results/evaluation/disclosure_provenance_crosscheck/test_local_reexec.json"

    # every sha256 prefix the report cites must resolve to committed bytes
    cited = cited_prefixes(report_text)
    resolved = resolve_prefixes(cited)
    unresolved = [p for p, hits in resolved["resolution"].items() if not hits]

    sha_claim_checks, sha_claim_kinds = {}, {}
    for name, (prefix, rel, kind) in REPORT_SHA_CLAIMS.items():
        p = REPO / rel
        if kind == "blob":
            blob = git("hash-object", rel)
            ok = bool(prefix in report_text and p.is_file() and blob
                      and blob.startswith(prefix))
        else:
            ok = bool(prefix in report_text and p.is_file()
                      and (sha(p) or "").startswith(prefix))
        sha_claim_checks[name] = ok
        sha_claim_kinds[name] = kind

    prior_pins = freeze.get("prior_pack_pins_FROZEN") or {}
    prior_pin_targets = {
        "verification": (prior_pins.get("verification_sha256"), CHAIN_VERIF_REL),
        "replication": (prior_pins.get("replication_sha256"), CHAIN_REPL_REL),
        "post_update_recheck": (prior_pins.get("post_update_recheck_sha256"), CHAIN_POSTCHECK_REL),
        "state_integrity_post_update": (prior_pins.get("state_integrity_post_update_sha256"), CHAIN_STATEINT_REL),
        "hypothesis": (prior_pins.get("hypothesis_sha256"), CHAIN_HYP_REL),
        "freeze": (prior_pins.get("freeze_sha256"), CHAIN_FREEZE_REL),
        "instrument": (prior_pins.get("instrument_sha256"), CHAIN_INSTRUMENT_REL),
        "test": (prior_pins.get("test_sha256"), CHAIN_TEST_REL),
        "runner": (prior_pins.get("runner_sha256"), CHAIN_RUNNER_REL),
        "report": (prior_pins.get("report_sha256"), CHAIN_REPORT_REL),
        "reused_tests_artifact": (prior_pins.get("reused_tests_artifact_sha256"), CHAIN_REUSED_REL),
        "api_manifest": (prior_pins.get("api_manifest_sha256"), CHAIN_MANIFEST_REL),
        "state_integrity_gate_shim": (prior_pins.get("state_integrity_gate_shim_sha256"), CHAIN_SHIM_REL),
    }
    prior_pin_checks = {name: bool(expected) and sha(REPO / rel) == expected
                        for name, (expected, rel) in prior_pin_targets.items()}

    manifest_files = manifest.get("files") or {}
    manifest_pins = {n: sha(REPO / "results/evaluation/orchestration/50165849789_github_api" / n)
                     == meta.get("sha256") for n, meta in manifest_files.items()}

    prior_h4 = (ver.get("H4_precondition_on_current_mount") or {})
    prior_o5 = ver.get("O5_orchestration_evidence_reported_only") or {}
    prior_o6 = ver.get("O6_failure_mode_taxonomy_reported_only") or {}
    prior_h2 = ver.get("H2_pack_integrity") or {}
    repro_dir = REPO / REPRO_DIR_REL
    repro = (load_json(repro_dir / "REPRO_MANIFEST.json")
             if (repro_dir / "REPRO_MANIFEST.json").is_file() else {})
    repro_pins = {}
    for s in repro.get("steps") or []:
        p = repro_dir / (s.get("output_file") or "")
        repro_pins[s.get("id")] = bool(s.get("output_file") and p.is_file()
                                       and sha(p) == s.get("output_sha256"))

    checks = {
        "verdict_snapshot_50162312530_verified_audit_ready":
            ver.get("verdict") == "SNAPSHOT_50162312530_VERIFIED_AUDIT_READY",
        "exit_code_0": ver.get("exit_code") == 0,
        "controls_all_true": bool(controls) and all(v.get("holds") is True for v in controls.values()),
        "failed_controls_empty": ver.get("failed_controls") == [],
        "replication_identical_excl_ts_elapsed": bool(ver) and v2 == r2,
        "freeze_hypothesis_pin_matches": (freeze.get("hypothesis") or {}).get("sha256")
            == sha(REPO / P_HYP_REL),
        "freeze_instrument_pin_matches": (freeze.get("instrument") or {}).get("sha256")
            == sha(REPO / P_INSTRUMENT_REL),
        "freeze_test_pin_matches": (freeze.get("test") or {}).get("sha256")
            == sha(REPO / P_TEST_REL),
        "freeze_manifest_pin_matches": freeze.get("orchestration_evidence_manifest_sha256")
            == sha(REPO / P_MANIFEST_REL),
        "freeze_local_repro_manifest_pin_matches": freeze.get("local_repro_manifest_sha256")
            == sha(repro_dir / "REPRO_MANIFEST.json"),
        "repro_steps_all_pinned": bool(repro_pins) and all(repro_pins.values()),
        "report_verification_sha_prefix_matches": bool(
            claimed_prefix and ver_path.is_file() and (sha(ver_path) or "").startswith(claimed_prefix)),
        "report_sha_claims_all_match_committed_bytes": bool(sha_claim_checks)
            and all(sha_claim_checks.values()),
        "report_cited_prefixes_all_resolve": bool(cited) and not unresolved,
        "report_cites_at_least_20_sha_prefixes": len(cited) >= 20,
        "report_claims_35_captures_and_manifest_has_35":
            "35 captures" in report_text and len(manifest_files) == 35,
        "api_manifest_pins_all_match": bool(manifest_pins) and all(manifest_pins.values())
            and len(manifest_files) >= 14,
        "reused_totals_match_report_claim": (
            totals.get("n_passed") == 66 and totals.get("n_failed") == 2
            and totals.get("n_unsupported") == 4
            and ml_totals.get("n_passed") == 43 and ml_totals.get("n_failed") == 1
            and ml_totals.get("n_unsupported") == 4
            and rc_totals.get("n_passed") == 23 and rc_totals.get("n_failed") == 1
            and "66/2/4" in report_text and "43/1/4" in report_text
            and "23/1" in report_text),
        "own_resume_contract_shim_totals_match_report_claim": (
            contract.get("n_passed") == 33 and contract.get("n_failed") == 1
            and contract.get("verdict") == "SHIM_FAIL"
            and "33 passed / 1 failed" in report_text),
        "own_state_integrity_shim_pass": (
            stateshim.get("verdict") == "SHIM_PASS" and stateshim.get("n_passed") == 2
            and stateshim.get("n_failed") == 0 and stateshim.get("n_unsupported") == 10
            and "SHIM_PASS" in report_text),
        "disclosure_restore_to_committed_bytes": bool(
            hist_path.is_file() and (sha(hist_path) or "").startswith("07dff416")),
        "attempt1_preserved_as_integrity_failure": (
            attempt1.get("exit_code") == 2
            and attempt1.get("verdict") == "INTEGRITY_FAILURE"
            and set(attempt1.get("failed_controls") or [])
            == {"C10_prior_50162312530_pack_unmodified", "C11_report_sha_claims_resolve"}
            and (REPO / P_ATTEMPT1_REL).is_file()),
        "attempt1_success_rule_byte_identical_in_live_freeze": bool(
            freeze.get("decision_rules_FROZEN")
            and freeze.get("decision_rules_FROZEN") == freeze_a1.get("decision_rules_FROZEN")),
        "amendment_file_present": (REPO / P_AMENDMENT_REL).is_file(),
        "post_update_recheck_passes": bool(
            postcheck.get("verdict") == ver.get("verdict")
            and postcheck.get("exit_code") == 0
            and (postcheck.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (postcheck.get("H2_pack_integrity") or {}).get("all_pass") is True
            and (postcheck.get("H3_state_integrity") or {}).get("all_pass") is True),
        "post_update_state_integrity_all_pass": stateint.get("all_pass") is True,
        "prior_50162312530_chain_pack_pins_all_match": all(prior_pin_checks.values()),
        "prior_pack_recorded_h4_not_yet_discriminating":
            prior_h4.get("item2_disposition") == "NOT_YET_DISCRIMINATING"
            and prior_h4.get("preconditions") == {
                "P1_rejection_incumbent_leg_landed": True,
                "P2_full_flagship_family_regenerated": False,
                "P3_packet_of_record_non_vacuous": False},
        "prior_recorded_h1_h2_all_pass": bool(
            (ver.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and prior_h2.get("all_pass") is True
            and (ver.get("H3_state_integrity") or {}).get("all_pass") is True),
        "prior_recorded_o5_o6_all_true": bool(
            prior_o5.get("n_checks_true") == prior_o5.get("n_checks") == 14
            and prior_o6.get("n_checks_true") == prior_o6.get("n_checks") == 10),
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "verification_sha256": sha(ver_path),
        "report_claimed_sha256_prefix": claimed_prefix,
        "replication_sha256": sha(REPO / P_REPL_REL),
        "post_update_recheck_sha256": sha(REPO / P_POSTCHECK_REL),
        "replication_identical_excl_ts_elapsed": v2 == r2,
        "reused_totals_recorded": totals,
        "reused_group_totals_recorded": {"multiling_prov": ml_totals,
                                         "resume_contract": rc_totals},
        "own_shims_recorded": {
            "resume_contract": {k: contract.get(k) for k in
                                ("verdict", "n_passed", "n_failed", "n_unsupported")},
            "state_integrity_gate": {k: stateshim.get(k) for k in
                                     ("verdict", "n_passed", "n_failed", "n_unsupported")}},
        "report_sha_claims": sha_claim_checks,
        "report_sha_claim_kinds": sha_claim_kinds,
        "report_cited_prefixes": cited,
        "report_cited_prefixes_unresolved": unresolved,
        "report_prefix_resolution": resolved["resolution"],
        "report_prefix_resolution_kind": resolved["resolution_kind"],
        "report_prefix_files_hashed": resolved["n_files_hashed"],
        "api_manifest_file_count": len(manifest_files),
        "api_manifest_pins": manifest_pins,
        "repro_output_pins": repro_pins,
        "prior_chain_pack_pins": prior_pin_checks,
        "prior_verdict": ver.get("verdict"),
        "prior_H4_preconditions": prior_h4.get("preconditions"),
        "prior_H4_mount_head": prior_h4.get("mount_head"),
        "prior_H4_item2_disposition": prior_h4.get("item2_disposition"),
        "prior_H2_all_pass_recorded": prior_h2.get("all_pass"),
        "prior_O5_recorded": {"true": prior_o5.get("n_checks_true"),
                              "n": prior_o5.get("n_checks")},
        "prior_O6_recorded": {"true": prior_o6.get("n_checks_true"),
                              "n": prior_o6.get("n_checks")},
    }


# --------------------------------------------------------------------------- #
# H3
# --------------------------------------------------------------------------- #
def h3_state_integrity() -> dict:
    mandatory = ["lane", "direction_version", "evidence_tier", "cycle_status",
                 "continue_recommended", "accepted_run_id", "evidence_refs",
                 "next_recommendation"]
    posture_keys = ["packet_admitted", "machine_gate_ready", "human_gate_ready",
                    "owner_decision_required", "ready_for_owner_session"]
    out, all_pass = {}, True
    for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"):
        d = load_json(REPO / rel)
        refs = d.get("evidence_refs") or []
        missing = [r for r in refs if not (REPO / r).is_file()]
        checks = {
            "parses_and_mandatory_fields_present": all(k in d for k in mandatory),
            "direction_version_68": d.get("direction_version") == 68,
            "lane_evaluation": d.get("lane") == "evaluation",
            "cycle_status_not_initialized": d.get("cycle_status") not in (None, "INITIALIZED"),
            "evidence_refs_n_matches_len": d.get("evidence_refs_n") == len(refs),
            "all_evidence_refs_resolve_to_files": missing == [],
            "no_duplicate_evidence_refs": len(refs) == len(set(refs)),
            "posture_flags_false": all(d.get(k) is False for k in posture_keys if k in d),
        }
        ok = all(checks.values())
        all_pass = all_pass and ok
        out[rel] = {
            "checks": checks, "all_pass": ok, "n_evidence_refs": len(refs),
            "missing_refs": missing[:20], "evidence_tier": d.get("evidence_tier"),
            "cycle_status": d.get("cycle_status"),
            "continue_recommended": d.get("continue_recommended"),
            "accepted_run_id": d.get("accepted_run_id"),
            "proposed_run_id": d.get("proposed_run_id"),
            "posture": {k: d.get(k) for k in posture_keys if k in d},
        }
    # reported-only: the 50165849789 report claims pre-update 503/410 and
    # post-update 562/469 refs; observed here pre-THIS-update (562/469 must
    # match their post-update claim; their pre-update claim is historical).
    observed = {k: v["n_evidence_refs"] for k, v in out.items() if isinstance(v, dict)}
    their_post = {"state/evaluation.json": 562, "evaluation/state/evaluation.json": 469}
    out["_report_claim_ref_counts"] = {
        "claimed_pre_update_by_50165849789": {"state/evaluation.json": 503,
                                               "evaluation/state/evaluation.json": 410},
        "claimed_post_update_by_50165849789": their_post,
        "observed_pre_this_update": observed,
        "observed_matches_their_post_update_claim": observed == their_post,
        "note": "reported-only point-in-time claims; never a control (this run's "
                "own state update moves the counts)"}
    return {"files": out, "all_pass": all_pass}


# --------------------------------------------------------------------------- #
# H4 - v68 item-(2) precondition on the current accepted mount
# --------------------------------------------------------------------------- #
def h4_precondition_now(hyp488: dict, h2: dict) -> dict:
    if not MOUNT.is_dir():
        return {"skipped": True, "reason": f"product mount absent: {MOUNT}",
                "mount": str(MOUNT), "preconditions": None,
                "item2_disposition": "NOT_MEASURED_MOUNT_ABSENT",
                "agrees_with_50165849789_H4": None}
    family, family_source = G.load_accepted_family()
    frozen_roles: dict[str, int] = {}
    for role in family.values():
        frozen_roles[role] = frozen_roles.get(role, 0) + 1
    member_checks, members_ok = [], True
    for rel, expected in hyp488["frozen_family_FROZEN"]["members_sha256_FROZEN"].items():
        actual = G.sha256_file(MOUNT / rel)
        ok = actual == expected
        members_ok = members_ok and ok
        member_checks.append({"input": rel, "expected": expected, "actual": actual, "match": ok})
    inventory = G.post_repair_inventory()
    post_roles: dict[str, int] = {}
    for row in inventory:
        post_roles[row["role"]] = post_roles.get(row["role"], 0) + 1
    relation = G.multiset_relation(frozen_roles, post_roles)
    leg = G.leg_markers(hyp488)
    packet = G.packet_leg(hyp488)
    lang = G.language_ledger(family)
    product_state = load_json(MOUNT / "state/product.json")
    p1, p2, p3 = leg["landed"], relation["superset"], packet["non_vacuous"]
    preconditions = {"P1_rejection_incumbent_leg_landed": p1,
                     "P2_full_flagship_family_regenerated": p2,
                     "P3_packet_of_record_non_vacuous": p3}
    mount_head = G.git_head(MOUNT)
    return {
        "skipped": False,
        "frozen_family_member_pins_all_match_on_mount": members_ok,
        "mount_head": mount_head,
        "mount_head_matches_recorded_50165849789": mount_head == h2.get("prior_H4_mount_head"),
        "mount_accepted_cycle_pointer": product_state.get("accepted_run_id"),
        "mount_accepted_commit_pointer": product_state.get("accepted_commit"),
        "mount_state_sha256": G.sha256_file(MOUNT / "state/product.json"),
        "family_source": {"instrument": G.ACCEPTED_INSTRUMENT_REL,
                          "sha256": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL),
                          **family_source, "roles": frozen_roles},
        "post_repair_inventory": {"n_bundles": len(inventory), "roles": post_roles},
        "set_relation": relation, "leg_markers": leg, "packet_of_record": packet,
        "language_ledger_reported_only": lang,
        "preconditions": preconditions,
        "item2_disposition": "EXECUTE_ITEM2" if (p1 and p2 and p3) else "NOT_YET_DISCRIMINATING",
        "agrees_with_50165849789_H4": preconditions == h2.get("prior_H4_preconditions"),
        "mount_head_agrees_with_50165849789_H4": mount_head == h2.get("prior_H4_mount_head"),
    }


# --------------------------------------------------------------------------- #
# helpers over the pinned API captures
# --------------------------------------------------------------------------- #
def _api(name: str, directory: str = API_DIR_REL) -> dict | None:
    p = REPO / directory / name
    return load_json(p) if p.is_file() else None


def _job(jobs: dict, name: str) -> dict:
    for j in (jobs or {}).get("jobs", []):
        if j.get("name") == name:
            return j
    return {}


def _step(job: dict, name: str) -> dict:
    for s in job.get("steps", []):
        if s.get("name") == name:
            return s
    return {}


def _step_names(job: dict, conclusion: str) -> list[str]:
    return [s.get("name") for s in job.get("steps", []) if s.get("conclusion") == conclusion]


def _duration_s(start: str | None, end: str | None) -> float | None:
    if not start or not end:
        return None
    try:
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        return (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).total_seconds()
    except Exception:
        return None


def _annotations(pattern: str, directory: str = API_DIR_REL) -> list[dict]:
    out: list[dict] = []
    base = REPO / directory
    for p in sorted(base.glob(pattern)) if base.is_dir() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                out += [{"file": p.name, **a} for a in data]
        except Exception:
            continue
    return out


def _http_status(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    if not p.is_file():
        return None
    first = p.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
    m = re.search(r"\s(\d{3})\s*$", first[0]) if first else None
    return m.group(1) if m else None


# --------------------------------------------------------------------------- #
# O5 - orchestration evidence for the RESUMED run (reported, never verdict-bearing)
# --------------------------------------------------------------------------- #
def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {}
    for name, meta in (manifest.get("files") or {}).items():
        pin_checks[name] = sha(REPO / API_DIR_REL / name) == meta.get("sha256")
    run = _api(f"run_{RESUMED}.json") or {}
    jobs = _api(f"jobs_{RESUMED}.json") or {}
    team, audit = _job(jobs, "team"), _job(jobs, "audit")
    step6 = _step(team, "Run lane cycle")
    step6_duration = _duration_s(step6.get("started_at"), step6.get("completed_at"))
    checkrun = _api("checkrun_154700758029.json") or {}
    team_ann = _annotations(f"annotations_team_*_run_{RESUMED}.json")
    messages = [a.get("message") for a in team_ann]
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "run_concluded_failure": run.get("conclusion") == "failure",
        "team_job_failed": team.get("conclusion") == "failure",
        "team_failed_at_run_lane_cycle_only":
            _step_names(team, "failure") == ["Run lane cycle"],
        "producer_step_duration_at_or_above_quantum":
            step6_duration is not None and step6_duration >= QUANTUM_SECONDS,
        "state_validate_and_write_scope_skipped":
            "Validate active MVP producer state" in _step_names(team, "skipped")
            and "Enforce lane write scope" in _step_names(team, "skipped"),
        "persist_snapshot_step_succeeded":
            "Persist team snapshot" in _step_names(team, "success"),
        "audit_job_skipped": audit.get("conclusion") == "skipped",
        "integrate_skipped": _job(jobs, "integrate").get("conclusion") == "skipped",
        "resilience_succeeded": _job(jobs, "resilience").get("conclusion") == "success",
        "team_annotation_count_is_four": len(team_ann) == 4,
        "annotation_exit_78_present":
            "Process completed with exit code 78." in messages,
        "annotation_quantum_expired_present": any(
            str(m or "").startswith(MODE_B_ANNOTATION_PREFIX) for m in messages),
        "annotation_quantum_clean_exit_warning_present":
            "Agent quantum ended cleanly; workflow must snapshot and resume rather than hang."
            in messages,
        "annotation_zero_delta_exact_message_present":
            ZERO_DELTA_TOKEN in messages,
        "checkrun_captured_with_four_annotations":
            checkrun.get("annotations_count") == 4
            and checkrun.get("id") == team.get("id"),
        "job_logs_http_403": _http_status(
            f"job_logs_{RESUMED}_team_http_headers.txt") == "403",
        "snapshot_has_no_audit_ref": h1["origin_audit_ref_local"] is None
            and h1["remote_audit_ref_present"] is False,
        "lab_evaluation_unmoved": h1["origin_lab_evaluation_ref"] == PREDECESSOR_HEAD,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "evidence_manifest_captured_at": manifest.get("captured_at_utc"),
        "evidence_file_pins": pin_checks,
        "run": {k: run.get(k) for k in ("id", "conclusion", "status", "display_title")},
        "jobs": {n: {"id": _job(jobs, n).get("id"), "conclusion": _job(jobs, n).get("conclusion"),
                     "failed_steps": _step_names(_job(jobs, n), "failure"),
                     "skipped_steps": _step_names(_job(jobs, n), "skipped")}
                 for n in ("team", "audit", "resilience", "integrate")},
        "producer_step": {"name": step6.get("name"), "conclusion": step6.get("conclusion"),
                          "started_at": step6.get("started_at"),
                          "completed_at": step6.get("completed_at"),
                          "duration_s": step6_duration,
                          "quantum_s": QUANTUM_SECONDS},
        "team_annotations": team_ann,
        "checkrun": {k: checkrun.get(k) for k in ("id", "annotations_count", "conclusion")},
        "job_logs_http_status": _http_status(f"job_logs_{RESUMED}_team_http_headers.txt"),
        "job_logs_retrievable_unauthenticated": _http_status(
            f"job_logs_{RESUMED}_team_http_headers.txt") == "200",
        "statement": (
            f"The {RESUMED} TEAM job failed at its 'Run lane cycle' step after "
            f"{step6_duration:.0f}s (>= the {QUANTUM_SECONDS}s work quantum; check-run "
            "annotations LEX_WORK_QUANTUM_EXPIRED seconds=2700 and 'Agent quantum ended "
            "cleanly...', runner annotation 'Process completed with exit code 78.'). The "
            "always()-guarded 'Persist team snapshot' step then SUCCEEDED, so the full "
            "deliverable (team ref 0550f8e8) was persisted; 'Validate active MVP producer "
            "state' and 'Enforce lane write scope' were skipped with the failed step. The "
            "AUDIT job never ran (skipped), integrate was skipped, and the resilience job "
            "dispatched this resume run. The team check-run also carries a fourth "
            "annotation whose message is byte-exactly 'LEX_ZERO_DELTA_REPAIR'; its "
            "production origin is diagnosed in O6 and is NOT established (job logs HTTP "
            "403). This is POST-DELIVERY quantum death of the producer, not a content "
            "failure of the pack."),
    }


# --------------------------------------------------------------------------- #
# O6 - quantum-death classification, wrapper reachability, taxonomy (reported only)
# --------------------------------------------------------------------------- #
def o6_failure_mode_and_reachability(h1: dict, o5: dict) -> dict:
    reach_path = REPO / REACH_REL
    reach = load_json(reach_path) if reach_path.is_file() else {}
    reach_checks = reach.get("checks") or {}
    reach_summary = (reach.get("dynamic") or {}).get("summary") or {}

    # frozen ledger rule re-applied to a run outside the frozen population
    ledger_hyp = load_json(REPO / LEDGER_HYP_REL)
    population = list((ledger_hyp.get("population_frozen") or {}).get("run_ids") or [])
    step = o5.get("producer_step") or {}
    quantum = (step.get("conclusion") == "failure"
               and (step.get("duration_s") or 0) >= QUANTUM_SECONDS)
    producer_commit_present = h1["checks"]["team_ref_equals_snapshot_head"]
    if quantum and producer_commit_present:
        classification = "POST_DELIVERY_QUANTUM_DEATH"
    elif quantum and not producer_commit_present:
        classification = "ZERO_DELTA_QUANTUM_DEATH"
    elif step.get("conclusion") == "failure":
        classification = "OTHER_FAILURE"
    else:
        classification = "PRODUCER_SUCCESS"

    # historical failure modes re-counted from the PRIOR cycle's pinned captures
    mode_a = [a for a in _annotations("annotations_team_*_run_*.json", PRIOR_API_DIR_REL)
              if a.get("message") == MODE_A_ANNOTATION]
    mode_b = [a for a in _annotations("annotations_team_*_run_*.json", PRIOR_API_DIR_REL)
              if str(a.get("message", "")).startswith(MODE_B_ANNOTATION_PREFIX)]
    audit_msgs = {}
    for p in sorted((REPO / PRIOR_API_DIR_REL).glob("annotations_audit_*_run_*.json")):
        try:
            audit_msgs[p.name] = [a.get("message")
                                  for a in json.loads(p.read_text(encoding="utf-8"))]
        except Exception:
            audit_msgs[p.name] = []
    audit_leg_all_exit_1_only = bool(audit_msgs) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in audit_msgs.values())

    # annotation-provenance facts (reported only; production origin unobserved)
    team_ann = o5.get("team_annotations") or []
    zero_ann = [a for a in team_ann if a.get("message") == ZERO_DELTA_TOKEN]
    quantum_ann = [a for a in team_ann
                   if str(a.get("message", "")).startswith(MODE_B_ANNOTATION_PREFIX)]

    checks = {
        "reachability_record_present": reach_path.is_file(),
        "reachability_all_checks_true": reach.get("all_checks_true") is True
        and reach.get("n_checks_true") == reach.get("n_checks") == 14,
        "reachability_wrapper_blob_and_sha_match_pins": bool(
            (reach.get("wrapper") or {}).get("blob_matches_expected") is True
            and (reach.get("wrapper") or {}).get("sha256_matches_expected") is True
            and (reach.get("wrapper") or {}).get("byte_identical_to_committed_reference_copy")
            is True),
        "reachability_single_emitter_and_guard_branch": bool(
            (reach.get("static") or {}).get("n_occurrences_in_wrapper") == 1
            and (reach.get("static") or {}).get("single_emitter_in_control_plane") is True
            and (reach.get("static") or {}).get("guard_inside_rc0_branch") is True
            and (reach.get("static") or {}).get("guard_before_rc78_branch") is True),
        "reachability_dynamic_summary_all_true": bool(reach_summary)
        and all(reach_summary.values()),
        "reachability_makes_no_network_call": reach.get("network_calls") == 0,
        "reachability_is_reported_only": reach.get("reported_only") is True
        and reach.get("verdict_bearing") is False,
        "population_does_not_include_resumed_run": str(RESUMED) not in [str(x) for x in population],
        "quantum_death_classification_post_delivery": classification
        == "POST_DELIVERY_QUANTUM_DEATH",
        "audit_ran_false_for_resumed_run": _job(
            _api(f"jobs_{RESUMED}.json") or {}, "audit").get("conclusion") == "skipped",
        "zero_delta_annotation_message_byte_exact": len(zero_ann) == 1
        and zero_ann[0].get("message") == ZERO_DELTA_TOKEN,
        "quantum_annotation_precedes_zero_delta_in_log": bool(
            zero_ann and quantum_ann
            and (zero_ann[0].get("start_line") or 0) < (quantum_ann[0].get("start_line") or 0)),
        "mode_a_recount_is_eight": len(mode_a) == 8,
        "mode_b_recount_is_one": len(mode_b) == 1,
        "audit_leg_samples_all_exit_1_without_wrapper_error": audit_leg_all_exit_1_only,
        "production_logs_not_retrievable_unauthenticated": _http_status(
            f"job_logs_{RESUMED}_team_http_headers.txt") == "403",
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "quantum_death_reapplication": {
            "rule_source": LEDGER_HYP_REL,
            "rule_source_hypothesis_sha256": sha(REPO / LEDGER_HYP_REL),
            "frozen_population_n": len(population),
            "resumed_run_in_frozen_population": str(RESUMED) in [str(x) for x in population],
            "producer_step_duration_s": step.get("duration_s"),
            "quantum_seconds": QUANTUM_SECONDS,
            "producer_commit_present": producer_commit_present,
            "classification": classification,
            "disclosure": ("the ledger's frozen population is the original 14-run "
                           "day-of population and does NOT include 50165849789; this is "
                           "that frozen rule re-applied to a new run from measured facts, "
                           "not a ledger execution and not a change to the ledger"),
        },
        "reachability_record": {
            "path": REACH_REL, "sha256": sha(reach_path) if reach_path.is_file() else None,
            "instrument": REACH_INSTRUMENT_REL,
            "n_checks_true": reach.get("n_checks_true"), "n_checks": reach.get("n_checks"),
            "wrapper_blob": (reach.get("wrapper") or {}).get("blob_sha1"),
            "wrapper_sha256": (reach.get("wrapper") or {}).get("sha256"),
            "static": {k: (reach.get("static") or {}).get(k) for k in
                       ("n_occurrences_in_wrapper", "occurrences_in_wrapper",
                        "single_emitter_in_control_plane", "rc0_branch_at",
                        "rc78_branch_at", "guard_inside_rc0_branch",
                        "guard_before_rc78_branch")},
            "dynamic_summary": reach_summary,
            "claim_ceiling": reach.get("claim_ceiling"),
        },
        "annotation_provenance_reported_only": {
            "zero_delta_annotation": zero_ann,
            "quantum_annotations": quantum_ann,
            "measured": ("the observed LEX_ZERO_DELTA_REPAIR message is byte-exact and its "
                         "recorded start_line precedes the quantum warnings; the pinned "
                         "wrapper cannot emit it and exit 78 from one invocation "
                         "(reachability 14/14), so it did not originate from the "
                         "production invocation that ended in exit 78"),
            "leading_candidate": ("agent stdout echoing the exact workflow-command string "
                                  "earlier in the session (message must end exactly at the "
                                  "token) - NOT ESTABLISHED"),
            "not_established_because": "job logs are HTTP 403 unauthenticated; never read",
        },
        "mode_A_exit76_model_health": {"n_annotations": len(mode_a),
                                       "runs": sorted({a.get("file") for a in mode_a})},
        "mode_B_exit78_quantum_prior_captures": {"n_annotations": len(mode_b),
                                                 "runs": sorted({a.get("file") for a in mode_b})},
        "mode_C_audit_exit1": {"n_annotation_files": len(audit_msgs), "messages": audit_msgs},
        "statement": (
            "POST-DELIVERY QUANTUM DEATH: the producer step of 50165849789 ran 2706s "
            "(>= 2700s quantum) and failed with exit 78 while the producer commit WAS "
            "persisted (team ref 0550f8e8), audit/integrate skipped - classified by the "
            "frozen ledger rule re-applied outside its 14-run population (disclosed). "
            "WRAPPER REACHABILITY: on the pinned wrapper bytes the LEX_ZERO_DELTA_REPAIR "
            "annotation is emitted only by the rc==0 zero-delta guard (line 216, exits 67) "
            "and never by the rc==78 branch (exits 78); verbatim block executions confirm "
            "mutual exclusivity within one invocation (14/14), so the annotation observed "
            "on the exit-78 check-run did NOT come from that invocation. The production "
            "origin is not established (job logs HTTP 403); the leading candidate is agent "
            "stdout echoing the exact string earlier in the session. HISTORICAL MODES "
            f"re-counted from the prior pinned captures: A exit-76 {len(mode_a)} "
            f"annotations/8 runs, B exit-78 {len(mode_b)} run, C audit exit-1 "
            f"{len(audit_msgs)} files with only the bare exit-code annotation. "
            "None of this is verdict-bearing."),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(h1: dict, h2: dict, h3: dict, h4: dict, o5: dict, o6: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    mount_present = MOUNT.is_dir()
    repro_dir = REPO / REPRO_DIR_REL
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1} and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token", f"TOKEN_ABSENT_{RUN_ID}") == [],
            "detail": "absent token -> []"},
        "C3_rules_and_accepted_instrument_sha": {
            "holds": (G.sha256_file(REPO / G.RULES_REL) == G.RULES_SHA
                      and G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)
                      == G.ACCEPTED_INSTRUMENT_SHA),
            "detail": {"rules": G.sha256_file(REPO / G.RULES_REL),
                       "instrument": G.sha256_file(REPO / G.ACCEPTED_INSTRUMENT_REL)}},
        "C4_frozen_family_member_pins_on_mount": {
            "holds": (h4.get("frozen_family_member_pins_all_match_on_mount")
                      if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": ("all frozen family members re-hash on the current mount"
                       if mount_present else "mount absent - NOT a pass")},
        "C5_prior_pack_controls_recorded_true": {
            "holds": h2["checks"]["controls_all_true"]
            and h2["checks"]["replication_identical_excl_ts_elapsed"],
            "detail": "50165849789 recorded controls + replication identity, recomputed in H2"},
        "C6_this_run_freeze_pins": {
            "holds": (sha(REPO / HYP_REL) == (freeze.get("hypothesis") or {}).get("sha256")
                      and sha(Path(__file__)) == (freeze.get("instrument") or {}).get("sha256")
                      and sha(REPO / TEST_REL) == (freeze.get("test") or {}).get("sha256")
                      and sha(REPO / API_DIR_REL / "MANIFEST.json")
                      == freeze.get("orchestration_evidence_manifest_sha256")
                      and sha(REPO / REACH_REL)
                      == freeze.get("reachability_record_sha256")),
            "detail": {"hypothesis_sha256": sha(REPO / HYP_REL),
                       "frozen_hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
                       "instrument_sha256_actual": sha(Path(__file__)),
                       "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
                       "test_sha256_actual": sha(REPO / TEST_REL),
                       "frozen_test_sha256": (freeze.get("test") or {}).get("sha256"),
                       "manifest_sha256_actual": sha(REPO / API_DIR_REL / "MANIFEST.json"),
                       "frozen_manifest_sha256": freeze.get(
                           "orchestration_evidence_manifest_sha256"),
                       "reachability_sha256_actual": sha(REPO / REACH_REL),
                       "frozen_reachability_sha256": freeze.get("reachability_record_sha256")}},
        "C7_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)",
                src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe in this instrument"},
        "C8_mount_head_git_resolved": {
            "holds": (h4.get("mount_head") is not None if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": h4.get("mount_head")},
        "C9_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == 0550f8e8, lab unmoved at 84ad0cee, no audit ref, "
                      "snapshot state stamps 50165849789"},
        "C10_prior_50165849789_pack_unmodified": {
            "holds": all((h2.get("own_pack_pins") or {}).values())
            if h2.get("own_pack_pins") else False,
            "detail": h2.get("own_pack_pins")},
        "C11_report_sha_claims_resolve": {
            "holds": h2["checks"]["report_cited_prefixes_all_resolve"]
            and h2["checks"]["report_sha_claims_all_match_committed_bytes"],
            "detail": {"unresolved": h2["report_cited_prefixes_unresolved"],
                       "n_cited": len(h2["report_cited_prefixes"]),
                       "n_files_hashed": h2["report_prefix_files_hashed"],
                       "kinds": h2["report_prefix_resolution_kind"]}},
        "C12_local_repro_artifacts_pinned": {
            "holds": h2["checks"]["repro_steps_all_pinned"]
            and h2["checks"]["freeze_local_repro_manifest_pin_matches"],
            "detail": {"repro_dir": REPRO_DIR_REL, "pins": h2["repro_output_pins"],
                       "manifest_sha256": sha(repro_dir / "REPRO_MANIFEST.json")
                       if (repro_dir / "REPRO_MANIFEST.json").is_file() else None,
                       "frozen_manifest_sha256": (load_json(REPO / P_FREEZE_REL)
                                                  if (REPO / P_FREEZE_REL).is_file()
                                                  else {}).get("local_repro_manifest_sha256")}},
        "C13_state_integrity": {
            "holds": h3["all_pass"], "detail": "both state files, mandatory fields, refs, posture"},
        "C14_reachability_record_pinned": {
            "holds": o6["checks"]["reachability_record_present"]
            and o6["checks"]["reachability_all_checks_true"]
            and sha(REPO / REACH_REL)
            == (load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file()
                else {}).get("reachability_record_sha256"),
            "detail": {"path": REACH_REL, "sha256": sha(REPO / REACH_REL),
                       "n_checks_true": o6["reachability_record"]["n_checks_true"]}},
        "C15_o5_orchestration_recorded": {
            "holds": o5["n_checks_true"] == o5["n_checks"],
            "detail": f"{o5['n_checks_true']}/{o5['n_checks']} reported-only checks true"},
    }


def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_pack_integrity()
    h3 = h3_state_integrity()
    h4 = h4_precondition_now(hyp488, h2)
    o5 = o5_orchestration_evidence(h1)
    o6 = o6_failure_mode_and_reachability(h1, o5)
    ctrl = controls(h1, h2, h3, h4, o5, o6)
    failed = [k for k, v in ctrl.items() if v.get("holds") is False]
    not_applicable = [k for k, v in ctrl.items() if v.get("holds") is None]
    integrity_ok = (not failed and h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    if not integrity_ok:
        verdict = "INTEGRITY_FAILURE"
    elif h4.get("item2_disposition") == "EXECUTE_ITEM2":
        verdict = f"SNAPSHOT_{RESUMED}_VERIFIED__ITEM2_NOW_EXECUTABLE"
    else:
        verdict = f"SNAPSHOT_{RESUMED}_VERIFIED_AUDIT_READY"
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha(REPO / FREEZE_REL)},
        "instrument": {"path": "evaluation/operational_resume_50174415589.py",
                       "sha256": sha(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "H2_pack_integrity": h2,
        "H3_state_integrity": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "O6_failure_mode_and_reachability_reported_only": o6,
        "controls": ctrl, "failed_controls": failed,
        "not_applicable_controls": not_applicable,
        "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "reused_suites_reexecuted": False,
        "reused_suites_note": ("the reused multilingual/provenance suites are verified from "
                               "their pinned artifact (H2), not re-executed, because the "
                               "committed runner writes a fixed output path and re-running it "
                               "would overwrite a prior claim-bearing result (forbidden)"),
        "network_calls_by_instrument": 0,
        "ls_remote_calls_diagnostic": 1 if h1["ref_sources"]["lab_evaluation"] == "ls-remote" else 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(), "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            f"Snapshot {RESUMED} verified audit-ready (or integrity failure recorded), the "
            "current v68 item-(2) precondition disposition, and the public-API orchestration "
            "diagnosis with the wrapper reachability experiment. No product-quality, serve, "
            "label-soundness or human-gate claim; no claim about the production origin of the "
            "LEX_ZERO_DELTA_REPAIR annotation or any exact production error (job logs 403)."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict, "H1_all_pass": h1["all_pass"],
        "H1_durable_delta_persisted": h1["durable_delta_persisted"],
        "H1_promotion_landed": h1["promotion_landed"],
        "H2_all_pass": h2["all_pass"], "H3_all_pass": h3["all_pass"],
        "H2_failed_checks": [k for k, v in h2["checks"].items() if v is not True],
        "H4_preconditions": h4.get("preconditions"),
        "H4_item2_disposition": h4.get("item2_disposition"),
        "H4_agrees_with_prior": h4.get("agrees_with_50165849789_H4"),
        "O5_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "O5_failed_checks": [k for k, v in o5["checks"].items() if v is not True],
        "O6_checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
        "O6_failed_checks": [k for k, v in o6["checks"].items() if v is not True],
        "failed_controls": failed, "not_applicable_controls": not_applicable,
        "out": str(out_path),
    }, indent=1))
    return record["exit_code"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    return run(Path(ap.parse_args(argv).out))


if __name__ == "__main__":
    raise SystemExit(main())
