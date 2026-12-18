#!/usr/bin/env python3
"""Operational resume verification for evaluation run 50189253107.

Resumes the persisted producer snapshot of run 50185398798 (team ref
f934923c65fcf3f298aa8529c613981f2a66d8bf) WITHOUT restarting or overwriting it.
Under the hypothesis frozen before this instrument's execution
(evaluation/OPERATIONAL_RESUME_50189253107_HYPOTHESIS_V1.json):

  H1  snapshot git facts of 50185398798: durable COMPLETE pack persisted (team
      ref == SNAPSHOT_HEAD, subject names the run), origin/lab/evaluation unmoved
      at 84ad0cee, no audit ref, committed snapshot state stamps run 50185398798
      (direction 68, cycle COMPLETE) in both state files, and all nine expected
      pack files are present in the snapshot tree.

  H2  prior 50185398798 verification pack integrity, recomputed from committed
      bytes and by replaying the frozen 50185398798 verifier from a clean
      detached snapshot worktree into this run's own namespace (comparison
      allows only timestamp, runner-platform, ref-source and post-update-state
      differences).

  H3  the valid artifacts persisted by run 50185398798: hypothesis, verifier,
      freeze + amendment + attempt-1 freeze, contract test, verification,
      replication, prior replay, post-update recheck, post-update state
      integrity, state update script, 14-file API manifest pins, remote-refs
      diagnostic, attempt-1 outputs, both shims and attempt-1 shim, report;
      both state files pass integrity; no prior pack artifact is modified.

  H4  v68 item-(2) precondition triple on the CURRENT accepted product mount
      under the frozen definitions of cycle 48875118218 (never verdict-bearing).

  O5  orchestration evidence for resumed run 50185398798 from pinned public-API
      captures taken by this run (reported only): team success with validation
      step passing, audit failure at 'Independent audit' only with bare exit-1
      annotation, gate/persist skipped, integrate skipped, resilience success,
      logs HTTP 403.

  O6  failure-mode taxonomy re-count, local audit-wrapper diagnostic (candidate
      mechanism only) and reachability/quantum-ledger preserved-diagnostic
      facts (reported only).

No network calls are made by this instrument.  It re-runs no benchmark, no
falsifier, no d2 probe, no 174k benchmark; it modifies no prior artifact and no
frozen bar/rubric/threshold/verdict contract.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from evaluation import v68_item2_precondition_gate as G  # noqa: E402

RUN_ID = "50189253107"
RESUMED = "50185398798"
SNAPSHOT_HEAD = "f934923c65fcf3f298aa8529c613981f2a66d8bf"
PREDECESSOR_HEAD = "84ad0cee2119a6f8f287efd4e1f76849000eead6"
SCHEMA = "lex-evaluation-operational-resume/1"
VERDICT_PASS = "SNAPSHOT_50185398798_VERIFIED_AUDIT_READY"

HYP_REL = "evaluation/OPERATIONAL_RESUME_50189253107_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50189253107_FREEZE_V1.json"
TEST_REL = "tests/evaluation/test_operational_resume_50189253107.py"
INSTRUMENT_REL = "evaluation/operational_resume_50189253107.py"

RUN_DIR_REL = "results/evaluation/operational_resume_50189253107"
API_DIR_REL = "results/evaluation/orchestration/50189253107_github_api"
REFS_REL = f"{RUN_DIR_REL}/remote_refs_diagnostic.txt"
REPLAY_REL = f"{RUN_DIR_REL}/replay_50185398798_verification.json"
DIAG_LOCAL_REL = f"{RUN_DIR_REL}/diagnostic_audit_wrapper_local_repro.json"

HYP488_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_48875118218_HYPOTHESIS_V1.json"
LEDGER_HYP_REL = "evaluation/QUANTUM_DEATH_LEDGER_HYPOTHESIS.json"
REACH_REL = "results/evaluation/operational_resume_50174415589/wrapper_reachability/reachability.json"
MOUNT = G.MOUNT

# prior run 50185398798 pack
P_HYP_REL = "evaluation/OPERATIONAL_RESUME_50185398798_HYPOTHESIS_V1.json"
P_INSTRUMENT_REL = "evaluation/operational_resume_50185398798.py"
P_FREEZE_REL = "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_V1.json"
P_FREEZE_ATTEMPT1_REL = "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_V1_ATTEMPT1.json"
P_AMENDMENT_REL = "evaluation/OPERATIONAL_RESUME_50185398798_FREEZE_AMENDMENT_V1.json"
P_TEST_REL = "tests/evaluation/test_operational_resume_50185398798.py"
P_STATE_UPDATE_REL = "evaluation/state_update_50185398798.py"
P_VERIF_REL = "results/evaluation/operational_resume_50185398798/verification.json"
P_REPL_REL = "results/evaluation/operational_resume_50185398798/verification_replication.json"
P_REPLAY_REL = "results/evaluation/operational_resume_50185398798/replay_50181267821_verification.json"
P_POSTCHECK_REL = "results/evaluation/operational_resume_50185398798/verification_post_update_recheck.json"
P_STATEINT_REL = "results/evaluation/operational_resume_50185398798/state_integrity_post_update.json"
P_ATTEMPT1_VERIF_REL = "results/evaluation/operational_resume_50185398798/verification_attempt1_contract_test_pin_defect.json"
P_ATTEMPT1_REPL_REL = "results/evaluation/operational_resume_50185398798/verification_replication_attempt1_contract_test_pin_defect.json"
P_REFS_REL = "results/evaluation/operational_resume_50185398798/remote_refs_diagnostic.txt"
P_API_DIR_REL = "results/evaluation/orchestration/50185398798_github_api"
P_CONTRACT_SHIM_REL = "results/evaluation/orchestration/50185398798_resume_contract_pytest_shim.json"
P_CONTRACT_SHIM_ATTEMPT1_REL = "results/evaluation/orchestration/50185398798_resume_contract_pytest_shim_attempt1.json"
P_STATE_SHIM_REL = "results/evaluation/orchestration/50185398798_state_integrity_gate_shim.json"
P_REPORT_REL = "reports/evaluation/OPERATIONAL_RESUME_50185398798_AUDIT_READY.md"

# prior capture dirs used by the historical failure-mode recount
HIST_API_DIR_REL = "results/evaluation/orchestration/50165849789_github_api"
MID_API_DIR_REL = "results/evaluation/orchestration/50174415589_github_api"
MID2_API_DIR_REL = "results/evaluation/orchestration/50181267821_github_api"

# full sha256 pins of the resumed run's persisted pack (verified from bytes)
PRIOR_PINS = {
    "hypothesis": ("9e2d1a37de1acb7cec4671de31d94ed1d825d92824f0891fe6c9eda4378d5ecc", P_HYP_REL),
    "instrument": ("a3bf136ee33a1637d4f5df3c38e826133ee5da376c4d38c8444b4db03015f8dc", P_INSTRUMENT_REL),
    "freeze": ("4d564ccd4ce030d929b70f4d330b33f1ab8ab337db96316b5ec91d9f22ef4a27", P_FREEZE_REL),
    "freeze_attempt1": ("44794eb1a200d5798c06916047a18993f4baaceae15379a7ae22ff3880e3559d", P_FREEZE_ATTEMPT1_REL),
    "freeze_amendment": ("ad2ad668bfb292b507359dc93ecc74c5c0d0ebb2417ca4afa80c60fe9f2d5f05", P_AMENDMENT_REL),
    "contract_test": ("bc62ab9a50ac0ba0e16050b0a3b4647461fcd2abfc4ab4318894776d607ae471", P_TEST_REL),
    "state_update": ("fd0fec099da2f37fe39c4ce402d536e981a6509aa50c3c69efdde59d7171944f", P_STATE_UPDATE_REL),
    "verification": ("2458d2e037b5d243b9986942c24a38a0ff1f5dced6ddbc75cf80b148590a08c8", P_VERIF_REL),
    "replication": ("9a2b6c3d9428d3df3e458b3d0aa78e3d7d5e71d6bc157bcfec7ab582119d4262", P_REPL_REL),
    "replay_prior_verification": ("9a7c5bde96118c33a94753f71400ef6b4824ff26515084e03d7615db06318e0c", P_REPLAY_REL),
    "attempt1_verification": ("f2a33d5fe9daae675ca13471010216d3b27e36470230bc5d07887ed513c42158", P_ATTEMPT1_VERIF_REL),
    "attempt1_replication": ("ad612b10e1a03408be01113c725aa1531cf5bf8b2213aec3fcca28e7ff9d8c9b", P_ATTEMPT1_REPL_REL),
    "post_update_recheck": ("69abf8c572ebefe7446e98fe61a9a27c5355600ae93805161c1af3f78b1ea955", P_POSTCHECK_REL),
    "state_integrity_post_update": ("5a349b5681ea688ab5f29ac3ee6a69a2efe5e942f763dfbcccd9163f40af1ae1", P_STATEINT_REL),
    "remote_refs_diagnostic": ("556429b3c69c4ab06f9e68161dd97999180021d61f3eb69c3519c007ad6fd18c", P_REFS_REL),
    "api_manifest": ("8c107fdb545abe6a65ad90266ccc4248db40826c7a77da266fbb76fb6e92e2e6", f"{P_API_DIR_REL}/MANIFEST.json"),
    "contract_shim": ("8138482d643b744d6c0dfd2fd577ca53ce70cf80a4b20de56a7dba28fc2a9cd8", P_CONTRACT_SHIM_REL),
    "contract_shim_attempt1": ("90e458a580e46783d0bcd9b7b4f096fdd887bc9905d7ab83c3c50f713f8f94fa", P_CONTRACT_SHIM_ATTEMPT1_REL),
    "state_shim": ("18d7c101671cf60283bfd47aea14e867f4e4e7c0609680a21ae8dfda079fecdc", P_STATE_SHIM_REL),
    "report": ("2f84850361953e3aa9cfaa6277d356ba116055b7cfab1d8cafad714bd2862da4", P_REPORT_REL),
}

EXPECTED_PACK_FILES = [
    P_HYP_REL,
    P_INSTRUMENT_REL,
    P_FREEZE_REL,
    P_AMENDMENT_REL,
    P_TEST_REL,
    P_STATE_UPDATE_REL,
    P_VERIF_REL,
    P_REPL_REL,
    P_REPORT_REL,
]

AUDIT_STEP_EXIT_1 = "Process completed with exit code 1."
MODE_A_ANNOTATION = "LEX_NO_HEALTHY_FREE_TOOL_MODEL; model-health workflow must pass before agent work is dispatched."
MODE_B_ANNOTATION_PREFIX = "LEX_WORK_QUANTUM_EXPIRED"
ZERO_DELTA_TOKEN = "LEX_ZERO_DELTA_REPAIR"


def sha(p: Path) -> str | None:
    return G.sha256_file(p)


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=120)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def git_show_json(rev: str, rel: str) -> dict | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, text=True, timeout=30)
        return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# H1 - snapshot git facts (resumed run 50185398798)
# --------------------------------------------------------------------------- #
def h1_snapshot_facts() -> dict:
    subject = git("show", "-s", "--format=%s", SNAPSHOT_HEAD)
    lab_eval_local = git("rev-parse", "refs/remotes/origin/lab/evaluation")
    team_ref_local = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/team")
    audit_ref = git("rev-parse", f"refs/remotes/origin/cycle/core/evaluation/{RESUMED}/audit")
    remote_refs_text = (REPO / REFS_REL).read_text(encoding="utf-8") if (REPO / REFS_REL).is_file() else ""
    remote_audit_present = f"refs/heads/cycle/core/evaluation/{RESUMED}/audit" in remote_refs_text
    remote_team = remote_lab = None
    for line in remote_refs_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == f"refs/heads/cycle/core/evaluation/{RESUMED}/team":
            remote_team = parts[0]
        if len(parts) == 2 and parts[1] == "refs/heads/lab/evaluation":
            remote_lab = parts[0]
    lab_eval = lab_eval_local or remote_lab
    team_ref = team_ref_local or remote_team
    state = git_show_json(SNAPSHOT_HEAD, "state/evaluation.json") or {}
    state2 = git_show_json(SNAPSHOT_HEAD, "evaluation/state/evaluation.json") or {}
    missing_expected = [rel for rel in EXPECTED_PACK_FILES
                        if git("cat-file", "-e", f"{SNAPSHOT_HEAD}:{rel}") is None]
    checks = {
        "snapshot_head_resolves_to_commit": git("cat-file", "-t", SNAPSHOT_HEAD) == "commit",
        "team_ref_equals_snapshot_head": team_ref == SNAPSHOT_HEAD
            and (remote_team is None or remote_team == SNAPSHOT_HEAD),
        "snapshot_subject_mentions_resumed_run": RESUMED in (subject or ""),
        "lab_evaluation_unmoved_at_predecessor_head": lab_eval == PREDECESSOR_HEAD
            and (remote_lab is None or remote_lab == PREDECESSOR_HEAD),
        "no_local_audit_ref": audit_ref is None,
        "no_remote_audit_ref_in_capture": remote_audit_present is False,
        "snapshot_state_stamps_resumed_run":
            state.get("proposed_run_id") == 50185398798
            and state.get("github_run") == 50185398798
            and state2.get("proposed_run_id") == 50185398798
            and state2.get("github_run") == 50185398798,
        "snapshot_state_direction_68":
            state.get("direction_version") == 68 and state2.get("direction_version") == 68,
        "snapshot_state_cycle_complete":
            state.get("cycle_status") == "COMPLETE" and state2.get("cycle_status") == "COMPLETE",
        "snapshot_state_audit_pending":
            state.get("audit_status") == "PENDING_INDEPENDENT_AUDIT"
            and state2.get("audit_status") == "PENDING_INDEPENDENT_AUDIT",
        "snapshot_state_accepted_not_advanced":
            state.get("accepted_run_id") == 40258497460
            and state2.get("accepted_run_id") == 40258497460,
        "ref_sources_recorded": bool(remote_refs_text),
        "expected_50185398798_pack_files_present": len(missing_expected) == 0,
        "all_expected_pack_files_checked": len(EXPECTED_PACK_FILES) == 9,
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "snapshot_head": SNAPSHOT_HEAD, "snapshot_subject": subject,
        "origin_lab_evaluation_ref": lab_eval,
        "origin_team_snapshot_ref": team_ref,
        "remote_team_ref_captured": remote_team,
        "remote_lab_evaluation_ref_captured": remote_lab,
        "origin_audit_ref_local": audit_ref,
        "remote_audit_ref_present_in_capture": remote_audit_present,
        "remote_refs_capture_file": REFS_REL,
        "ref_sources": {
            "lab_evaluation": "local" if lab_eval_local else "captured_remote_refs",
            "team": "local" if team_ref_local else "captured_remote_refs"},
        "state_proposed_run_id_in_snapshot": state.get("proposed_run_id"),
        "state_github_run_in_snapshot": state.get("github_run"),
        "state_direction_version_in_snapshot": state.get("direction_version"),
        "state_cycle_status_in_snapshot": state.get("cycle_status"),
        "effectively_committed_state_refs": {
            "state/evaluation.json": state.get("evidence_refs_n"),
            "evaluation/state/evaluation.json": state2.get("evidence_refs_n")},
        "missing_50185398798_pack_files": missing_expected,
        "durable_complete_pack_persisted": bool(
            team_ref == SNAPSHOT_HEAD and RESUMED in (subject or "") and not missing_expected),
        "promotion_landed": bool(lab_eval == SNAPSHOT_HEAD),
    }


# --------------------------------------------------------------------------- #
# H2 - prior 50181267821 pack integrity + replay of its frozen verifier
# --------------------------------------------------------------------------- #
def _prefix_index() -> tuple[dict[str, list[str]], int]:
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
    return by_pre, hashed


def _resolve_report_prefixes(report_text: str) -> dict:
    prefixes = sorted(set(re.findall(r"([0-9a-f]{8,64})…", report_text)))
    files = [p for p in (git("ls-files", "results", "evaluation", "tests", "reports", "state") or ""
                         ).splitlines() if p]
    hashes: dict[str, str] = {}
    for rel in files:
        p = REPO / rel
        if p.is_file() and p.stat().st_size <= 20_000_000:
            h = sha(p)
            if h:
                hashes[rel] = h
    file_hits, object_hits, unresolved = {}, {}, []
    for pre in prefixes:
        hits = sorted(rel for rel, h in hashes.items() if h.startswith(pre))
        if hits:
            file_hits[pre] = hits[:3]
            continue
        r = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--verify",
                            f"{pre}^{{object}}"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            object_hits[pre] = r.stdout.strip()
        else:
            unresolved.append(pre)
    return {
        "n_prefixes": len(prefixes),
        "prefixes": prefixes,
        "file_prefixes": file_hits,
        "object_prefixes": object_hits,
        "unresolved": unresolved,
        "n_file_prefixes": len(file_hits),
        "n_object_prefixes": len(object_hits),
    }


def _diff_leaf_paths(x, y, prefix: str = "") -> list[str]:
    out: list[str] = []
    if type(x) is not type(y):
        return [prefix or "/"]
    if isinstance(x, dict):
        for k in sorted(set(x) | set(y)):
            if k in x and k in y and x[k] == y[k]:
                continue
            if k not in x or k not in y:
                out.append(f"{prefix}/{k}")
            elif isinstance(x[k], dict) and isinstance(y[k], dict):
                out.extend(_diff_leaf_paths(x[k], y[k], f"{prefix}/{k}"))
            elif isinstance(x[k], list) and isinstance(y[k], list):
                out.extend(_diff_leaf_paths(x[k], y[k], f"{prefix}/{k}"))
            else:
                out.append(f"{prefix}/{k}")
        return out
    if isinstance(x, list):
        if len(x) != len(y):
            return [f"{prefix}/len"]
        for i, (u, w) in enumerate(zip(x, y)):
            if u != w:
                if isinstance(u, (dict, list)) and isinstance(w, (dict, list)):
                    out.extend(_diff_leaf_paths(u, w, f"{prefix}/{i}"))
                else:
                    out.append(f"{prefix}/{i}")
        return out
    return [prefix or "/"]


ALLOWED_REPLAY_DIFF_PATHS = {
    "/generated_at_utc",
    "/elapsed_s",
    "/numeric_environment/platform",
    "/numeric_environment/python",
    "/H1_snapshot_git_facts/ref_sources/team",
    "/H1_snapshot_git_facts/ref_sources/lab_evaluation",
}
ALLOWED_REPLAY_DIFF_PATHS.add(
    "/H3_50181267821_preserved_artifacts/state_files_match_snapshot_head")
for _sf in ("state/evaluation.json", "evaluation/state/evaluation.json"):
    for _field in ("n_evidence_refs", "proposed_run_id", "resumed_run_id",
                   "posture/ready_for_owner_session"):
        ALLOWED_REPLAY_DIFF_PATHS.add(
            "/H3_50181267821_preserved_artifacts/state_integrity/files/"
            f"{_sf}/{_field}")


def _replay_frozen_50185398798() -> subprocess.CompletedProcess:
    """Replay the frozen 50185398798 verifier from a clean detached snapshot
    worktree so its internal nested replay write cannot touch the main tree."""
    replay_path = REPO / REPLAY_REL
    replay_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_root = tempfile.mkdtemp(prefix="lex_replay_50185398798_", dir="/tmp")
    wt = Path(tmp_root) / "snapshot"
    try:
        add = subprocess.run(
            ["git", "-C", str(REPO), "worktree", "add", "--detach",
             str(wt), SNAPSHOT_HEAD],
            capture_output=True, text=True, timeout=120)
        if add.returncode != 0:
            return subprocess.CompletedProcess(
                ["git", "worktree", "add"], 1, add.stdout, add.stderr)
        return subprocess.run(
            [sys.executable, str(wt / P_INSTRUMENT_REL),
             "--out", str(replay_path)],
            cwd=str(wt), capture_output=True, text=True, timeout=240)
    finally:
        subprocess.run(
            ["git", "-C", str(REPO), "worktree", "remove", "--force", str(wt)],
            capture_output=True, text=True, timeout=120)
        shutil.rmtree(tmp_root, ignore_errors=True)


def _strip_h2_nested_diff_list(doc: dict) -> dict:
    out = json.loads(json.dumps(doc))
    rc = (out.get("H2_prior_50181267821_pack_integrity") or {}).get("replay_comparison")
    if isinstance(rc, dict):
        rc.pop("diff_paths_observed", None)
    return out


def _strip_controls_nested_diff_list(doc: dict) -> dict:
    out = json.loads(json.dumps(doc))
    det = ((out.get("controls") or {}).get("C9_prior_50181267821_pack_integrity")
           or {}).get("detail")
    if isinstance(det, dict):
        det.pop("replay_diff_paths", None)
    return out


def _strip_h2_field(doc: dict) -> dict:
    out = json.loads(json.dumps(doc))
    rc = out.get("replay_comparison")
    if isinstance(rc, dict):
        rc.pop("diff_paths_observed", None)
    return out


def h2_prior_pack_integrity() -> dict:
    ver = load_json(REPO / P_VERIF_REL) if (REPO / P_VERIF_REL).is_file() else {}
    repl = load_json(REPO / P_REPL_REL) if (REPO / P_REPL_REL).is_file() else {}
    freeze = load_json(REPO / P_FREEZE_REL) if (REPO / P_FREEZE_REL).is_file() else {}
    amendment = load_json(REPO / P_AMENDMENT_REL) if (REPO / P_AMENDMENT_REL).is_file() else {}
    report_text = (REPO / P_REPORT_REL).read_text(encoding="utf-8") \
        if (REPO / P_REPORT_REL).is_file() else ""
    manifest = load_json(REPO / P_API_DIR_REL / "MANIFEST.json") \
        if (REPO / P_API_DIR_REL / "MANIFEST.json").is_file() else {}
    manifest_pins = {name: sha(REPO / P_API_DIR_REL / name) == meta.get("sha256")
                     for name, meta in (manifest.get("files") or {}).items()}
    contract = load_json(REPO / P_CONTRACT_SHIM_REL) if (REPO / P_CONTRACT_SHIM_REL).is_file() else {}
    stateshim = load_json(REPO / P_STATE_SHIM_REL) if (REPO / P_STATE_SHIM_REL).is_file() else {}
    postcheck = load_json(REPO / P_POSTCHECK_REL) if (REPO / P_POSTCHECK_REL).is_file() else {}
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    prior_controls = ver.get("controls") or {}
    v2 = {k: x for k, x in ver.items() if k not in ("generated_at_utc", "elapsed_s")}
    r2 = {k: x for k, x in repl.items() if k not in ("generated_at_utc", "elapsed_s")}
    prefix_res = _resolve_report_prefixes(report_text)
    target_claims = {
        "verification": ("2458d2e0", P_VERIF_REL),
        "replication": ("9a2b6c3d", P_REPL_REL),
        "freeze": ("4d564ccd", P_FREEZE_REL),
        "instrument": ("a3bf136e", P_INSTRUMENT_REL),
        "hypothesis": ("9e2d1a37", P_HYP_REL),
        "contract_test": ("bc62ab9a", P_TEST_REL),
        "own_api_manifest": ("8c107fdb", f"{P_API_DIR_REL}/MANIFEST.json"),
        "remote_refs_diagnostic": ("556429b3", P_REFS_REL),
        "reachability": ("c1e6754e", REACH_REL),
        "state_integrity_post_update": ("5a349b56", P_STATEINT_REL),
        "post_update_recheck": ("69abf8c5", P_POSTCHECK_REL),
        "amendment": ("ad2ad668", P_AMENDMENT_REL),
        "attempt1_verification": ("f2a33d5f", P_ATTEMPT1_VERIF_REL),
        "attempt1_replication": ("ad612b10", P_ATTEMPT1_REPL_REL),
        "attempt1_shim": ("90e458a5", P_CONTRACT_SHIM_ATTEMPT1_REL),
        "contract_shim": ("8138482d", P_CONTRACT_SHIM_REL),
        "state_shim": ("18d7c101", P_STATE_SHIM_REL),
        "freeze_attempt1": ("44794eb1", P_FREEZE_ATTEMPT1_REL),
        "prior_50181267821_manifest": ("989fc709", f"{MID2_API_DIR_REL}/MANIFEST.json"),
        "prior_50181267821_verification": ("a65dca14", "results/evaluation/operational_resume_50181267821/verification.json"),
        "prior_50181267821_hypothesis": ("1d82ee04", "evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json"),
        "prior_50181267821_instrument": ("341b0326", "evaluation/operational_resume_50181267821.py"),
        "prior_50181267821_freeze": ("fbeda22b", "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1.json"),
        "prior_50181267821_amendment": ("89dec737", "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_AMENDMENT_V1.json"),
        "prior_50181267821_test": ("f89ec348", "tests/evaluation/test_operational_resume_50181267821.py"),
        "prior_50181267821_replication": ("68853b3a", "results/evaluation/operational_resume_50181267821/verification_replication.json"),
        "prior_50181267821_postcheck": ("9da3e4a3", "results/evaluation/operational_resume_50181267821/verification_post_update_recheck.json"),
        "prior_50181267821_stateint": ("e5414222", "results/evaluation/operational_resume_50181267821/state_integrity_post_update.json"),
        "prior_50181267821_diagnostic": ("a72b7872", "results/evaluation/operational_resume_50181267821/diagnostic_inherited_verifier_50174415589.json"),
        "prior_50181267821_attempt1": ("352e6662", "results/evaluation/operational_resume_50181267821/verification_attempt1_expected_fact_defect.json"),
        "prior_50181267821_contract_shim": ("392f13e3", "results/evaluation/orchestration/50181267821_resume_contract_pytest_shim.json"),
        "prior_50181267821_state_shim": ("b0a5ac4e", "results/evaluation/orchestration/50181267821_state_integrity_gate_shim.json"),
        "prior_50181267821_report": ("c896cf37", "reports/evaluation/OPERATIONAL_RESUME_50181267821_AUDIT_READY.md"),
    }
    report_claims = {name: bool(pref in report_text and (REPO / rel).is_file()
                                 and (sha(REPO / rel) or "").startswith(pref))
                     for name, (pref, rel) in target_claims.items()}
    # replay the frozen 50185398798 verifier from a clean snapshot worktree
    cp = _replay_frozen_50185398798()
    replay = load_json(REPO / REPLAY_REL) if (REPO / REPLAY_REL).is_file() else {}
    diff_paths = sorted(_diff_leaf_paths(
        _strip_h2_nested_diff_list(_strip_controls_nested_diff_list(ver)),
        _strip_h2_nested_diff_list(_strip_controls_nested_diff_list(replay)))) \
        if replay else []
    unexpected_diff = [p for p in diff_paths if p not in ALLOWED_REPLAY_DIFF_PATHS]
    h1_checks_equal = bool(
        (ver.get("H1_snapshot_git_facts") or {}).get("checks") ==
        (replay.get("H1_snapshot_git_facts") or {}).get("checks"))
    ver_h2 = ver.get("H2_prior_50181267821_pack_integrity") or {}
    repl_h2 = replay.get("H2_prior_50181267821_pack_integrity") or {}
    h2_equal = _strip_h2_field(ver_h2) == _strip_h2_field(repl_h2)
    vrc = ver_h2.get("replay_comparison") or {}
    rrc = repl_h2.get("replay_comparison") or {}
    h2_replay_semantics_equal = all(
        vrc.get(k) == rrc.get(k)
        for k in ("exit_code", "verdict", "unexpected_diff_paths", "core_equal"))
    h3_checks_equal = bool(
        (ver.get("H3_50181267821_preserved_artifacts") or {}).get("checks") ==
        (replay.get("H3_50181267821_preserved_artifacts") or {}).get("checks"))
    h3_state_checks_equal = bool(
        {k: v for k, v in ((ver.get("H3_50181267821_preserved_artifacts") or {})
                           .get("state_integrity") or {}).items()
         if k != "files"} ==
        {k: v for k, v in ((replay.get("H3_50181267821_preserved_artifacts") or {})
                           .get("state_integrity") or {}).items()
         if k != "files"})
    core_equal = {
        "verdict": ver.get("verdict") == replay.get("verdict"),
        "exit_code": ver.get("exit_code") == replay.get("exit_code"),
        "failed_controls": ver.get("failed_controls") == replay.get("failed_controls"),
        "controls": _strip_controls_nested_diff_list(
            {"controls": ver.get("controls") or {}}).get("controls")
            == _strip_controls_nested_diff_list(
                {"controls": replay.get("controls") or {}}).get("controls"),
        "O5": ver.get("O5_orchestration_evidence_reported_only") ==
              replay.get("O5_orchestration_evidence_reported_only"),
        "O6": ver.get("O6_failure_mode_and_diagnostics_reported_only") ==
              replay.get("O6_failure_mode_and_diagnostics_reported_only"),
        "H4": ver.get("H4_precondition_on_current_mount") ==
              replay.get("H4_precondition_on_current_mount"),
        "posture": ver.get("posture") == replay.get("posture"),
        "pins": (ver.get("hypothesis"), ver.get("freeze"), ver.get("instrument")) ==
                (replay.get("hypothesis"), replay.get("freeze"), replay.get("instrument")),
    }
    prior_freeze_map = {
        "prior_50181267821_hypothesis_sha256": "evaluation/OPERATIONAL_RESUME_50181267821_HYPOTHESIS_V1.json",
        "prior_50181267821_instrument_sha256": "evaluation/operational_resume_50181267821.py",
        "prior_50181267821_freeze_sha256": "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_V1.json",
        "prior_50181267821_freeze_amendment_sha256": "evaluation/OPERATIONAL_RESUME_50181267821_FREEZE_AMENDMENT_V1.json",
        "prior_50181267821_test_sha256": "tests/evaluation/test_operational_resume_50181267821.py",
        "prior_50181267821_verification_sha256": "results/evaluation/operational_resume_50181267821/verification.json",
        "prior_50181267821_replication_sha256": "results/evaluation/operational_resume_50181267821/verification_replication.json",
        "prior_50181267821_post_update_recheck_sha256": "results/evaluation/operational_resume_50181267821/verification_post_update_recheck.json",
        "prior_50181267821_state_integrity_post_update_sha256": "results/evaluation/operational_resume_50181267821/state_integrity_post_update.json",
        "prior_50181267821_api_manifest_sha256": "results/evaluation/orchestration/50181267821_github_api/MANIFEST.json",
        "prior_50181267821_remote_refs_diagnostic_sha256": "results/evaluation/operational_resume_50181267821/remote_refs_diagnostic.txt",
        "prior_50181267821_report_sha256": "reports/evaluation/OPERATIONAL_RESUME_50181267821_AUDIT_READY.md",
    }
    checks = {
        "prior_verdict_audit_ready":
            ver.get("verdict") == "SNAPSHOT_50181267821_VERIFIED_AUDIT_READY",
        "prior_exit_0": ver.get("exit_code") == 0,
        "prior_failed_controls_empty": ver.get("failed_controls") == [],
        "prior_controls_all_true": bool(prior_controls)
            and all(v.get("holds") is True for v in prior_controls.values()),
        "prior_h1_h2_h3_all_pass": bool(
            (ver.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (ver.get("H2_prior_50181267821_pack_integrity") or {}).get("all_pass") is True
            and (ver.get("H3_50181267821_preserved_artifacts") or {}).get("all_pass") is True),
        "prior_o5_27_of_27": bool(
            (ver.get("O5_orchestration_evidence_reported_only") or {}).get("n_checks_true") == 27
            and (ver.get("O5_orchestration_evidence_reported_only") or {}).get("n_checks") == 27),
        "prior_o6_17_of_17": bool(
            (ver.get("O6_failure_mode_and_diagnostics_reported_only") or {}).get("n_checks_true") == 17
            and (ver.get("O6_failure_mode_and_diagnostics_reported_only") or {}).get("n_checks") == 17),
        "replication_identical_excl_ts_elapsed": bool(ver) and v2 == r2,
        "freeze_hypothesis_pin_matches": (freeze.get("hypothesis") or {}).get("sha256")
            == sha(REPO / P_HYP_REL),
        "freeze_instrument_pin_matches": (freeze.get("instrument") or {}).get("sha256")
            == sha(REPO / P_INSTRUMENT_REL),
        "freeze_test_pin_matches": (freeze.get("test") or {}).get("sha256")
            == sha(REPO / P_TEST_REL),
        "freeze_manifest_pin_matches": freeze.get("orchestration_evidence_manifest_sha256")
            == sha(REPO / P_API_DIR_REL / "MANIFEST.json"),
        "freeze_prior_50181267821_pins_match": all(
            freeze.get(k) == sha(REPO / rel) for k, rel in prior_freeze_map.items()),
        "freeze_remote_refs_pin_matches": freeze.get("remote_refs_diagnostic_sha256")
            == sha(REPO / P_REFS_REL),
        "freeze_amendment_link_matches": (
            (freeze.get("amendment") or {}).get("sha256") == sha(REPO / P_AMENDMENT_REL)
            and (freeze.get("amendment") or {}).get("path") == P_AMENDMENT_REL
            and amendment.get("corrected_instrument", {}).get("sha256")
            == sha(REPO / P_INSTRUMENT_REL)
            and amendment.get("corrected_test", {}).get("sha256")
            == sha(REPO / P_TEST_REL)
            and (amendment.get("attempt_1_freeze") or {}).get("sha256")
            == sha(REPO / P_FREEZE_ATTEMPT1_REL)),
        "report_prefixes_count_43": prefix_res["n_prefixes"] == 43,
        "report_prefixes_all_resolve": prefix_res["unresolved"] == [],
        "report_file_sha_prefixes_count_42":
            prefix_res["n_file_prefixes"] == 42,
        "report_mount_commit_prefix_resolves":
            prefix_res["object_prefixes"].get("fe3e1030")
            == "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
        "report_sha_claims_all_match": all(report_claims.values()),
        "prior_api_manifest_14_captures_pinned": bool(manifest_pins)
            and all(manifest_pins.values())
            and len(manifest.get("files") or {}) == 14,
        "prior_contract_shim_pass_11_0_0": (
            contract.get("verdict") == "SHIM_PASS" and contract.get("n_passed") == 11
            and contract.get("n_failed") == 0 and contract.get("n_unsupported") == 0),
        "prior_state_shim_pass_2_0_10": (
            stateshim.get("verdict") == "SHIM_PASS" and stateshim.get("n_passed") == 2
            and stateshim.get("n_failed") == 0 and stateshim.get("n_unsupported") == 10),
        "post_update_recheck_passes": bool(
            postcheck.get("verdict") == "SNAPSHOT_50181267821_VERIFIED_AUDIT_READY"
            and postcheck.get("exit_code") == 0 and postcheck.get("failed_controls") == []
            and (postcheck.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (postcheck.get("H2_prior_50181267821_pack_integrity") or {}).get("all_pass") is True
            and (postcheck.get("H3_50181267821_preserved_artifacts") or {}).get("all_pass") is True),
        "post_update_state_integrity_passes": bool(
            stateint.get("all_pass") is True
            and stateint.get("run_id") == "50185398798"
            and all(f.get("all_pass") is True for f in (stateint.get("files") or {}).values())),
        "replay_exit_0": cp.returncode == 0,
        "replay_verdict_matches": replay.get("verdict") == ver.get("verdict")
            and replay.get("exit_code") == ver.get("exit_code"),
        "replay_core_fields_match": all(core_equal.values()),
        "replay_h1_checks_match": h1_checks_equal,
        "replay_h2_matches": h2_equal,
        "replay_h2_replay_semantics_match": h2_replay_semantics_equal,
        "replay_h3_checks_match": h3_checks_equal and h3_state_checks_equal,
        "replay_differences_only_allowed": bool(replay) and unexpected_diff == [],
        "replay_h3_all_pass": (replay.get("H3_50181267821_preserved_artifacts") or {})
            .get("all_pass") is True,
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "prior_verification_sha256": sha(REPO / P_VERIF_REL),
        "prior_replication_sha256": sha(REPO / P_REPL_REL),
        "prior_post_update_recheck_sha256": sha(REPO / P_POSTCHECK_REL),
        "prior_verdict": ver.get("verdict"),
        "prior_report_cited_prefixes_count": prefix_res["n_prefixes"],
        "prior_report_file_prefixes_count": prefix_res["n_file_prefixes"],
        "prior_report_object_prefixes": prefix_res["object_prefixes"],
        "prior_report_cited_prefixes_unresolved": prefix_res["unresolved"],
        "prior_report_sha_claims": report_claims,
        "prior_api_manifest_file_count": len(manifest.get("files") or {}),
        "prior_api_manifest_pins": manifest_pins,
        "prior_contract_shim": {k: contract.get(k) for k in
                                ("verdict", "n_passed", "n_failed", "n_unsupported")},
        "prior_state_shim": {k: stateshim.get(k) for k in
                             ("verdict", "n_passed", "n_failed", "n_unsupported")},
        "prior_post_update_recheck": {k: postcheck.get(k) for k in
                                      ("verdict", "exit_code", "failed_controls")},
        "prior_state_integrity_post_update": {
            "all_pass": stateint.get("all_pass"),
            "files": {k: {"all_pass": v.get("all_pass"), "n_refs": v.get("n_refs")}
                      for k, v in (stateint.get("files") or {}).items()}},
        "replay_comparison": {
            "path": REPLAY_REL,
            "committed_verification_path": P_VERIF_REL,
            "replay_execution": "clean detached worktree at SNAPSHOT_HEAD; no prior artifact modified",
            "exit_code": cp.returncode,
            "verdict": replay.get("verdict"),
            "core_equal": core_equal,
            "diff_paths_observed": diff_paths,
            "unexpected_diff_paths": unexpected_diff,
            "normalized_environment_dependent_fields": [
                "/H2_prior_50181267821_pack_integrity/replay_comparison/diff_paths_observed",
                "/controls/C9_prior_50181267821_pack_integrity/detail/replay_diff_paths",
            ],
            "normalization_note": ("both nested lists are environment-derived: the "
                                   "replayed verifier's nested replay labels ref sources "
                                   "differently (both lab and team local/captured), adding "
                                   "one allowed ref-source entry; the nested replay's "
                                   "unexpected_diff_paths=[], core_equal all true and "
                                   "checks are compared separately without normalisation"),
            "allowed_diff_matcher": ("timestamps generated_at_utc/elapsed_s; "
                                     "numeric_environment platform/python; "
                                     "H1 ref_sources; H3 state_files_match_snapshot_head; "
                                     "H3 state_integrity n_evidence_refs, "
                                     "proposed_run_id, resumed_run_id and "
                                     "posture/ready_for_owner_session for both state files"),
            "note": ("the frozen 50185398798 verifier was re-executed from a clean "
                     "detached snapshot worktree into this run's namespace; its verdict, "
                     "exit, controls, H1/H2/H3 all_pass, O5, O6, H4 and pins reproduce the "
                     "committed verification; observed differences are induced only by "
                     "running against the post-update snapshot tree on a different host"),
        },
        "prior_H4_recorded": {
            "preconditions": (ver.get("H4_precondition_on_current_mount") or {}).get("preconditions"),
            "mount_head": (ver.get("H4_precondition_on_current_mount") or {}).get("mount_head"),
            "item2_disposition": (ver.get("H4_precondition_on_current_mount") or {}).get("item2_disposition"),
        },
        "prior_O5_O6_recorded": {
            "O5": (ver.get("O5_orchestration_evidence_reported_only") or {}).get("n_checks_true"),
            "O6": (ver.get("O6_failure_mode_and_diagnostics_reported_only") or {}).get("n_checks_true"),
        },
    }


# --------------------------------------------------------------------------- #
# H3 - preserved artifacts of the resumed run 50185398798
# --------------------------------------------------------------------------- #
PRIOR_50181267821_DIAG_REL = (
    "results/evaluation/operational_resume_50181267821/"
    "diagnostic_inherited_verifier_50174415589.json")

PRESERVED_PATHS = [
    P_HYP_REL, P_INSTRUMENT_REL, P_FREEZE_REL, P_FREEZE_ATTEMPT1_REL,
    P_AMENDMENT_REL, P_TEST_REL, P_STATE_UPDATE_REL, P_VERIF_REL, P_REPL_REL,
    P_REPLAY_REL, P_POSTCHECK_REL, P_STATEINT_REL, P_ATTEMPT1_VERIF_REL,
    P_ATTEMPT1_REPL_REL, P_REFS_REL, P_API_DIR_REL, P_CONTRACT_SHIM_REL,
    P_CONTRACT_SHIM_ATTEMPT1_REL, P_STATE_SHIM_REL, P_REPORT_REL,
    "results/evaluation/operational_resume_50181267821",
    "results/evaluation/orchestration/50181267821_github_api",
    "results/evaluation/orchestration/50181267821_resume_contract_pytest_shim.json",
    "results/evaluation/orchestration/50181267821_state_integrity_gate_shim.json",
    "reports/evaluation/OPERATIONAL_RESUME_50181267821_AUDIT_READY.md",
    REACH_REL,
]


def h3_preserved_artifacts() -> dict:
    pin_actual = {name: sha(REPO / rel) for name, (_, rel) in PRIOR_PINS.items()}
    pin_match = {name: pin_actual[name] == expected
                 for name, (expected, _) in PRIOR_PINS.items()}
    api_dir = REPO / P_API_DIR_REL
    manifest = load_json(api_dir / "MANIFEST.json") if (api_dir / "MANIFEST.json").is_file() else {}
    manifest_pins = {n: sha(api_dir / n) == meta.get("sha256")
                     for n, meta in (manifest.get("files") or {}).items()}
    contract = load_json(REPO / P_CONTRACT_SHIM_REL) if (REPO / P_CONTRACT_SHIM_REL).is_file() else {}
    contract1 = load_json(REPO / P_CONTRACT_SHIM_ATTEMPT1_REL) \
        if (REPO / P_CONTRACT_SHIM_ATTEMPT1_REL).is_file() else {}
    stateshim = load_json(REPO / P_STATE_SHIM_REL) if (REPO / P_STATE_SHIM_REL).is_file() else {}
    postcheck = load_json(REPO / P_POSTCHECK_REL) if (REPO / P_POSTCHECK_REL).is_file() else {}
    stateint = load_json(REPO / P_STATEINT_REL) if (REPO / P_STATEINT_REL).is_file() else {}
    attempt1 = load_json(REPO / P_ATTEMPT1_VERIF_REL) if (REPO / P_ATTEMPT1_VERIF_REL).is_file() else {}
    amendment = load_json(REPO / P_AMENDMENT_REL) if (REPO / P_AMENDMENT_REL).is_file() else {}
    olddiag = load_json(REPO / PRIOR_50181267821_DIAG_REL) \
        if (REPO / PRIOR_50181267821_DIAG_REL).is_file() else {}
    reach = load_json(REPO / REACH_REL) if (REPO / REACH_REL).is_file() else {}
    prior_diff = git("status", "--porcelain", "--", *PRESERVED_PATHS)
    state_matches_snapshot = all(
        (git("show", f"{SNAPSHOT_HEAD}:{rel}") is not None)
        and (git("hash-object", rel) == git("rev-parse", f"{SNAPSHOT_HEAD}:{rel}"))
        for rel in ("state/evaluation.json", "evaluation/state/evaluation.json"))
    checks = {
        "prior_pins_all_match": all(pin_match.values()),
        "prior_manifest_14_pins_all_match": bool(manifest_pins)
            and all(manifest_pins.values()) and len(manifest.get("files") or {}) == 14,
        "prior_contract_shim_pass_11_0_0": (
            contract.get("verdict") == "SHIM_PASS" and contract.get("n_passed") == 11
            and contract.get("n_failed") == 0 and contract.get("n_unsupported") == 0),
        "prior_contract_shim_attempt1_fail_preserved": (
            contract1.get("verdict") == "SHIM_FAIL" and contract1.get("n_passed") == 10
            and contract1.get("n_failed") == 1 and contract1.get("n_unsupported") == 0),
        "prior_state_shim_pass_2_0_10": (
            stateshim.get("verdict") == "SHIM_PASS" and stateshim.get("n_passed") == 2
            and stateshim.get("n_failed") == 0 and stateshim.get("n_unsupported") == 10),
        "prior_attempt1_verification_preserved": bool(
            attempt1.get("verdict") == "SNAPSHOT_50181267821_VERIFIED_AUDIT_READY"
            and attempt1.get("exit_code") == 0
            and (attempt1.get("freeze") or {}).get("sha256")
                == sha(REPO / P_FREEZE_ATTEMPT1_REL)
            and (attempt1.get("instrument") or {}).get("sha256")
                == sha(REPO / P_INSTRUMENT_REL)),
        "prior_amendment_preserved": bool(
            amendment.get("id") == "AMENDMENT_1_CONTRACT_TEST_PIN_MAPPING_DEFECT"
            and (amendment.get("attempt_1_freeze") or {}).get("sha256")
                == sha(REPO / P_FREEZE_ATTEMPT1_REL)
            and (amendment.get("corrected_instrument") or {}).get("sha256")
                == sha(REPO / P_INSTRUMENT_REL)
            and (amendment.get("corrected_test") or {}).get("sha256")
                == sha(REPO / P_TEST_REL)
            and ((amendment.get("attempt_1_outputs") or {}).get("contract_shim") or {}).get("sha256")
                == sha(REPO / P_CONTRACT_SHIM_ATTEMPT1_REL)),
        "prior_post_update_recheck_passes": bool(
            postcheck.get("verdict") == "SNAPSHOT_50181267821_VERIFIED_AUDIT_READY"
            and postcheck.get("exit_code") == 0 and postcheck.get("failed_controls") == []
            and (postcheck.get("H1_snapshot_git_facts") or {}).get("all_pass") is True
            and (postcheck.get("H2_prior_50181267821_pack_integrity") or {}).get("all_pass") is True
            and (postcheck.get("H3_50181267821_preserved_artifacts") or {}).get("all_pass") is True),
        "prior_state_integrity_post_update_passes": bool(
            stateint.get("all_pass") is True
            and stateint.get("run_id") == "50185398798"
            and all(f.get("all_pass") is True for f in (stateint.get("files") or {}).values())),
        "prior_50181267821_diagnostic_preserved": bool(
            olddiag.get("verdict") == "INTEGRITY_FAILURE"
            and olddiag.get("exit_code") == 2
            and olddiag.get("failed_controls") == [
                "C6_this_run_freeze_pins", "C10_prior_50165849789_pack_unmodified",
                "C14_reachability_record_pinned", "C15_o5_orchestration_recorded"]
            and (olddiag.get("H2_pack_integrity") or {}).get("all_pass") is True),
        "prior_reachability_14_14_true_reported_only": bool(
            reach.get("all_checks_true") is True and reach.get("n_checks_true") == 14
            and reach.get("n_checks") == 14 and reach.get("reported_only") is True
            and reach.get("verdict_bearing") is False and reach.get("network_calls") == 0),
        "prior_pack_files_unmodified_vs_snapshot_head": prior_diff == "",
    }
    return {
        "checks": checks, "all_pass": all(checks.values()),
        "pins": {"expected": {k: v[0] for k, v in PRIOR_PINS.items()},
                 "actual": pin_actual,
                 "match": pin_match,
                 "paths": {k: v[1] for k, v in PRIOR_PINS.items()}},
        "api_manifest_file_count": len(manifest.get("files") or {}),
        "api_manifest_pins": manifest_pins,
        "prior_pack_status_porcelain": prior_diff,
        "preserved_paths_checked": PRESERVED_PATHS,
        "state_files_match_snapshot_head": state_matches_snapshot,
        "prior_attempt1_verification": {
            "path": P_ATTEMPT1_VERIF_REL, "sha256": sha(REPO / P_ATTEMPT1_VERIF_REL),
            "verdict": attempt1.get("verdict"), "exit_code": attempt1.get("exit_code"),
            "freeze_sha256": (attempt1.get("freeze") or {}).get("sha256"),
            "note": ("attempt-1 verification output preserved byte-for-byte; superseded only "
                     "by the disclosed freeze amendment correcting the contract-test pin map, "
                     "never patched"),
        },
        "prior_amendment": {
            "path": P_AMENDMENT_REL, "sha256": sha(REPO / P_AMENDMENT_REL),
            "id": amendment.get("id"),
        },
        "prior_post_update_recheck": {
            "path": P_POSTCHECK_REL, "sha256": sha(REPO / P_POSTCHECK_REL),
            "verdict": postcheck.get("verdict"), "exit_code": postcheck.get("exit_code"),
            "failed_controls": postcheck.get("failed_controls"),
        },
        "prior_state_integrity_post_update": {
            "path": P_STATEINT_REL, "sha256": sha(REPO / P_STATEINT_REL),
            "all_pass": stateint.get("all_pass"), "run_id": stateint.get("run_id"),
            "files": {k: {"all_pass": v.get("all_pass"), "n_refs": v.get("n_refs")}
                      for k, v in (stateint.get("files") or {}).items()},
        },
        "diagnostic_inherited_verifier": {
            "path": PRIOR_50181267821_DIAG_REL, "sha256": sha(REPO / PRIOR_50181267821_DIAG_REL),
            "verdict": olddiag.get("verdict"), "exit_code": olddiag.get("exit_code"),
            "failed_controls": olddiag.get("failed_controls"),
            "note": ("preserved negative result from run 50181267821; its failures were "
                     "defects of the then-unexecuted inherited 50174415589 instrument, "
                     "not of the prior pack; kept byte-for-byte, never patched"),
        },
        "reachability": {
            "path": REACH_REL, "sha256": sha(REPO / REACH_REL),
            "n_checks_true": reach.get("n_checks_true"), "n_checks": reach.get("n_checks"),
            "all_checks_true": reach.get("all_checks_true"),
            "reported_only": reach.get("reported_only"),
            "verdict_bearing": reach.get("verdict_bearing"),
            "network_calls": reach.get("network_calls"),
            "claim_ceiling": reach.get("claim_ceiling"),
        },
    }


# --------------------------------------------------------------------------- #
# H4 - v68 item-(2) precondition on current accepted mount
# --------------------------------------------------------------------------- #
def h4_precondition_now(hyp488: dict, prior_h4_recorded: dict) -> dict:
    if not MOUNT.is_dir():
        return {"skipped": True, "reason": f"product mount absent: {MOUNT}",
                "mount": str(MOUNT), "preconditions": None,
                "item2_disposition": "NOT_MEASURED_MOUNT_ABSENT",
                "agrees_with_prior_pack": None}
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
    agrees = (preconditions == prior_h4_recorded.get("preconditions")
              and (prior_h4_recorded.get("mount_head") is None
                   or mount_head == prior_h4_recorded.get("mount_head")))
    return {
        "skipped": False,
        "frozen_family_member_pins_all_match_on_mount": members_ok,
        "mount_head": mount_head,
        "mount_head_matches_prior_recorded": mount_head == prior_h4_recorded.get("mount_head"),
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
        "agrees_with_prior_pack": agrees,
    }


# --------------------------------------------------------------------------- #
# API capture helpers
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


def _http_status(name: str) -> str | None:
    p = REPO / API_DIR_REL / name
    if not p.is_file():
        return None
    first = p.read_text(encoding="utf-8", errors="replace").splitlines()[:1]
    m = re.search(r"\s(\d{3})\s*$", first[0]) if first else None
    return m.group(1) if m else None


# --------------------------------------------------------------------------- #
# O5 - orchestration evidence for resumed run 50185398798 (reported only)
# --------------------------------------------------------------------------- #
def o5_orchestration_evidence(h1: dict) -> dict:
    manifest = _api("MANIFEST.json") or {}
    pin_checks = {name: sha(REPO / API_DIR_REL / name) == meta.get("sha256")
                  for name, meta in (manifest.get("files") or {}).items()}
    run = _api(f"run_{RESUMED}.json") or {}
    jobs = _api(f"jobs_{RESUMED}.json") or {}
    team, audit = _job(jobs, "team"), _job(jobs, "audit")
    checkrun_team = _api("checkrun_team_154768753680.json") or {}
    checkrun_audit = _api("checkrun_audit_154781077883.json") or {}
    team_ann_path = REPO / API_DIR_REL / (
        "annotations_team_job_154768753680_run_50185398798.json")
    audit_ann_path = REPO / API_DIR_REL / (
        "annotations_audit_job_154781077883_run_50185398798.json")
    team_ann = load_json(team_ann_path) if team_ann_path.is_file() else []
    audit_ann = load_json(audit_ann_path) if audit_ann_path.is_file() else []
    team_msgs = [a.get("message") for a in team_ann]
    audit_msgs = [a.get("message") for a in audit_ann]
    audit_step = _step(audit, "Independent audit")
    audit_duration = _duration_s(audit_step.get("started_at"), audit_step.get("completed_at"))
    checks = {
        "evidence_files_pinned": bool(pin_checks) and all(pin_checks.values()),
        "manifest_has_14_pinned_captures": len(manifest.get("files") or {}) == 14,
        "run_concluded_failure": run.get("conclusion") == "failure",
        "run_head_sha_recorded":
            run.get("head_sha") == "b5113d2136a21efd9e8ead51d9c51150a11b5e06",
        "team_job_succeeded": team.get("conclusion") == "success",
        "team_all_steps_succeeded": bool(team.get("steps"))
            and all(s.get("conclusion") == "success" for s in team.get("steps", [])),
        "team_run_lane_cycle_succeeded":
            _step(team, "Run lane cycle").get("conclusion") == "success",
        "team_state_validate_step_succeeded":
            _step(team, "Validate active MVP producer state").get("conclusion") == "success",
        "team_clean_junk_step_succeeded":
            _step(team, "Clean generated junk").get("conclusion") == "success",
        "team_write_scope_step_succeeded":
            _step(team, "Enforce lane write scope").get("conclusion") == "success",
        "team_persist_snapshot_succeeded":
            _step(team, "Persist team snapshot").get("conclusion") == "success",
        "team_checkrun_zero_annotations":
            (checkrun_team.get("output") or {}).get("annotations_count") == 0
            and checkrun_team.get("id") == team.get("id") and team_ann == []
            and checkrun_team.get("conclusion") == "success",
        "audit_job_failed": audit.get("conclusion") == "failure",
        "audit_failed_only_at_independent_audit":
            _step_names(audit, "failure") == ["Independent audit"],
        "audit_independent_step_duration_recorded":
            audit_duration is not None and 0 < audit_duration <= 120,
        "audit_scope_and_gate_skipped":
            _step(audit, "Enforce audit scope and read gate").get("conclusion") == "skipped",
        "audit_persist_skipped":
            _step(audit, "Persist audit snapshot").get("conclusion") == "skipped",
        "integrate_skipped": _job(jobs, "integrate").get("conclusion") == "skipped",
        "resilience_succeeded": _job(jobs, "resilience").get("conclusion") == "success",
        "audit_checkrun_single_exit_1_annotation":
            len(audit_ann) == 1 and audit_msgs == [AUDIT_STEP_EXIT_1]
            and audit_ann[0].get("annotation_level") == "failure"
            and audit_ann[0].get("path") == ".github"
            and audit_ann[0].get("start_line") == 64,
        "audit_checkrun_captured_one_annotation":
            (checkrun_audit.get("output") or {}).get("annotations_count") == 1
            and checkrun_audit.get("id") == audit.get("id"),
        "audit_checkrun_conclusion_failure":
            checkrun_audit.get("conclusion") == "failure"
            and checkrun_audit.get("id") == 154781077883,
        "team_checkrun_id_and_conclusion":
            checkrun_team.get("id") == 154768753680
            and checkrun_team.get("conclusion") == "success",
        "job_logs_http_403_audit":
            _http_status(f"job_logs_{RESUMED}_audit_http_headers.txt") == "403",
        "job_logs_http_403_team":
            _http_status(f"job_logs_{RESUMED}_team_http_headers.txt") == "403",
        "snapshot_has_no_audit_ref_in_h1": h1["origin_audit_ref_local"] is None
            and h1["remote_audit_ref_present_in_capture"] is False,
        "lab_evaluation_unmoved_in_h1": h1["origin_lab_evaluation_ref"] == PREDECESSOR_HEAD,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "evidence_manifest_captured_at": manifest.get("captured_at_utc"),
        "evidence_file_pins": pin_checks,
        "run": {k: run.get(k) for k in ("id", "conclusion", "status", "head_sha", "display_title")},
        "jobs": {n: {"id": _job(jobs, n).get("id"), "conclusion": _job(jobs, n).get("conclusion"),
                     "failed_steps": _step_names(_job(jobs, n), "failure"),
                     "skipped_steps": _step_names(_job(jobs, n), "skipped")}
                 for n in ("team", "audit", "resilience", "integrate")},
        "audit_failed_step": {"name": audit_step.get("name"),
                              "conclusion": audit_step.get("conclusion"),
                              "started_at": audit_step.get("started_at"),
                              "completed_at": audit_step.get("completed_at"),
                              "duration_s": audit_duration},
        "team_annotations": team_ann,
        "audit_annotations": audit_ann,
        "checkruns": {
            "team": {"id": checkrun_team.get("id"), "conclusion": checkrun_team.get("conclusion"),
                     "annotations_count": (checkrun_team.get("output") or {}).get("annotations_count")},
            "audit": {"id": checkrun_audit.get("id"), "conclusion": checkrun_audit.get("conclusion"),
                      "annotations_count": (checkrun_audit.get("output") or {}).get("annotations_count")},
        },
        "job_logs_http_status": {
            "audit": _http_status(f"job_logs_{RESUMED}_audit_http_headers.txt"),
            "team": _http_status(f"job_logs_{RESUMED}_team_http_headers.txt")},
        "statement": (
            "Run 50185398798's TEAM job SUCCEEDED (all steps, including 'Run lane cycle', "
            "'Validate active MVP producer state', 'Clean generated junk', 'Enforce lane "
            "write scope' and 'Persist team snapshot') and persisted commit f934923c, a "
            "COMPLETE pack for the resumed 50181267821 snapshot. Its AUDIT job FAILED "
            "only at the 'Independent audit' step (16s) with check-run annotation "
            "'Process completed with exit code 1.'; gate-reader/scope and persist steps "
            "and integrate were skipped, resilience succeeded and dispatched this resume "
            "run. No gate file or audit ref exists, origin/lab/evaluation is unmoved at "
            "84ad0cee. Both job-log endpoints return HTTP 403 unauthenticated, so the "
            "exact production audit error is NOT asserted. Same mode-C audit-leg "
            "signature as the prior chain; NOT a verdict on snapshot content."),
    }


# --------------------------------------------------------------------------- #
# O6 - failure-mode taxonomy, local diagnostic, reachability, ledger (reported only)
# --------------------------------------------------------------------------- #
def _git_show_bytes_sha(rev: str, rel: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, timeout=60)
        return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None
    except Exception:
        return None


def _git_show_text(rev: str, rel: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{rev}:{rel}"],
                           capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ""
    except Exception:
        return ""


def o6_failure_mode_and_diagnostics(h1: dict, o5: dict) -> dict:
    reach = load_json(REPO / REACH_REL) if (REPO / REACH_REL).is_file() else {}
    static = reach.get("static") or {}
    summary = (reach.get("dynamic") or {}).get("summary") or {}
    reach_critical = {
        "guard_inside_rc0_branch": static.get("guard_inside_rc0_branch") is True,
        "guard_line_before_rc78_branch": static.get("guard_line_before_rc78_branch") is True,
        "n_occurrences_in_wrapper_is_1": static.get("n_occurrences_in_wrapper") == 1,
        "single_emitter_in_control_plane": static.get("single_emitter_in_control_plane") is True,
    }
    def _ann_dir(directory: str, kind: str) -> list[Path]:
        return sorted((REPO / directory).glob(f"annotations_{kind}_*_run_*.json"))
    def _msgs(path: Path) -> list[str]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return [a.get("message") for a in data] if isinstance(data, list) else []
        except Exception:
            return []
    hist_team_msgs = [m for p in _ann_dir(HIST_API_DIR_REL, "team") for m in _msgs(p)]
    mid_team_msgs = [m for p in _ann_dir(MID_API_DIR_REL, "team") for m in _msgs(p)]
    mid2_team_msgs = [m for p in _ann_dir(MID2_API_DIR_REL, "team") for m in _msgs(p)]
    p_team_msgs = [m for p in _ann_dir(P_API_DIR_REL, "team") for m in _msgs(p)]
    cur_team_msgs = [m for p in _ann_dir(API_DIR_REL, "team") for m in _msgs(p)]
    hist_audit_msgs = [_msgs(p) for p in _ann_dir(HIST_API_DIR_REL, "audit")]
    mid_audit_msgs = [_msgs(p) for p in _ann_dir(MID_API_DIR_REL, "audit")]
    mid2_audit_msgs = [_msgs(p) for p in _ann_dir(MID2_API_DIR_REL, "audit")]
    p_audit_msgs = [_msgs(p) for p in _ann_dir(P_API_DIR_REL, "audit")]
    cur_audit_msgs = [m for p in _ann_dir(API_DIR_REL, "audit") for m in _msgs(p)]
    mode_a = [m for m in hist_team_msgs if m == MODE_A_ANNOTATION]
    mode_b = [m for m in hist_team_msgs if str(m).startswith(MODE_B_ANNOTATION_PREFIX)]
    later_mode_a = [m for m in mid_team_msgs + mid2_team_msgs + p_team_msgs + cur_team_msgs
                    if m == MODE_A_ANNOTATION]
    hist_audit_ok = bool(hist_audit_msgs) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in hist_audit_msgs)
    mid2_audit_ok = bool(mid2_audit_msgs) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in mid2_audit_msgs)
    p_audit_ok = bool(p_audit_msgs) and all(
        msgs == [AUDIT_STEP_EXIT_1] for msgs in p_audit_msgs)
    total_audit = (len(hist_audit_msgs) + len(mid_audit_msgs) + len(mid2_audit_msgs)
                   + len(p_audit_msgs) + len(cur_audit_msgs))
    all_bare = (hist_audit_ok and mid2_audit_ok and p_audit_ok
                and cur_audit_msgs == [AUDIT_STEP_EXIT_1]
                and all(msgs == [] for msgs in mid_audit_msgs))
    diag = load_json(REPO / DIAG_LOCAL_REL) if (REPO / DIAG_LOCAL_REL).is_file() else {}
    freeze_cur = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    exps = {e.get("name"): e for e in (diag.get("local_experiments") or [])}
    fl = exps.get("free_usage_limit_repro_realistic_audit_prompt") or {}
    static_fl = exps.get("free_usage_limit_phrase_not_classified_static") or {}
    zd = exps.get("zero_delta_guard_repro_with_inherited_env") or {}
    smoke = exps.get("trivial_prompt_smoke_controls") or {}
    wrapper_sha = _git_show_bytes_sha("origin/main", ".github/scripts/run-ox-with-retry.sh")
    wf_text = _git_show_text("b5113d2136a21efd9e8ead51d9c51150a11b5e06",
                             ".github/workflows/core-lane.yml")
    wf_sha = hashlib.sha256(wf_text.encode("utf-8")).hexdigest() if wf_text else None
    blocks: dict[str, str] = {}
    matches = list(re.finditer(r"(?m)^  ([a-zA-Z0-9_-]+):\s*$", wf_text))
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(wf_text)
        blocks[m.group(1)] = wf_text[start:end]
    olddiag = load_json(REPO / PRIOR_50181267821_DIAG_REL) \
        if (REPO / PRIOR_50181267821_DIAG_REL).is_file() else {}
    ledger = load_json(REPO / LEDGER_HYP_REL) if (REPO / LEDGER_HYP_REL).is_file() else {}
    population = [str(x) for x in ((ledger.get("population_frozen") or {}).get("run_ids") or [])]
    claim_ceiling = reach.get("claim_ceiling") or ""
    diag_ceiling = diag.get("claim_ceiling") or ""
    cp_ref = diag.get("control_plane_reference") or {}
    checks = {
        "reachability_record_14_14_true": bool(
            reach.get("all_checks_true") is True and reach.get("n_checks_true") == 14
            and reach.get("n_checks") == 14),
        "reachability_static_critical_facts": all(reach_critical.values()),
        "reachability_dynamic_summary_all_true": bool(summary)
            and all(v is True for v in summary.values()),
        "reachability_reported_only_zero_network": bool(
            reach.get("reported_only") is True and reach.get("verdict_bearing") is False
            and reach.get("network_calls") == 0),
        "reachability_claim_ceiling_preserved": (
            "HTTP 403" in claim_ceiling and "production origin" in claim_ceiling
            and ZERO_DELTA_TOKEN in claim_ceiling),
        "mode_a_exit76_annotations_recount_8": len(mode_a) == 8,
        "mode_b_exit78_annotations_recount_1": len(mode_b) == 1,
        "later_team_captures_no_mode_a": later_mode_a == [],
        "later_team_captures_model_warnings_present": bool(
            any(str(m).startswith("LEX_MODEL_ROTATE") for m in mid2_team_msgs)
            and any(str(m).startswith("LEX_MODEL_AUTH_FAILURE") for m in mid2_team_msgs)),
        "historical_audit_exit1_samples_all_bare_3": bool(
            hist_audit_ok and len(hist_audit_msgs) == 3),
        "mid_dir_no_audit_annotations": len(mid_audit_msgs) == 0,
        "mid2_audit_exit1_sample_bare_1": bool(
            mid2_audit_ok and len(mid2_audit_msgs) == 1),
        "prior_dir_audit_exit1_sample_bare_1": bool(
            p_audit_ok and len(p_audit_msgs) == 1),
        "current_audit_exit1_only": cur_audit_msgs == [AUDIT_STEP_EXIT_1],
        "audit_exit1_total_samples_6_all_bare": bool(
            total_audit == 6 and all_bare),
        "local_diagnostic_pinned_in_freeze":
            freeze_cur.get("local_audit_wrapper_diagnostic_sha256")
            == sha(REPO / DIAG_LOCAL_REL),
        "local_diagnostic_status_declared_not_production_log": bool(
            diag.get("status") == "LOCAL_DIAGNOSTIC_NOT_PRODUCTION_LOG"
            and "HTTP 403" in diag_ceiling and "NOT asserted" in diag_ceiling),
        "local_diagnostic_free_limit_unclassified_rc1": bool(
            static_fl.get("matches_network_re") is False
            and static_fl.get("matches_auth_re") is False
            and fl.get("wrapper_exit_code") == 1
            and fl.get("selected_model") == "opencode/mimo-v2.6-flash-free"
            and "Free usage limit reached" in str(fl.get("observed_opencode_error"))
            and fl.get("wrapper_stderr_line")
                == "OpenCode failed without transient/auth signature (rc=1)"),
        "local_diagnostic_zero_delta_guard_rc67_when_inherited": bool(
            zd.get("wrapper_exit_code") == 67
            and zd.get("wrapper_error") == "::error::LEX_ZERO_DELTA_REPAIR"
            and "NOT asserted" in str(zd.get("interpretation"))),
        "local_diagnostic_smoke_controls_exit_0": bool(
            len(smoke.get("experiments") or []) == 2
            and all(e.get("wrapper_exit_code") == 0
                    for e in (smoke.get("experiments") or []))),
        "control_plane_wrapper_sha_matches_diagnostic": bool(
            wrapper_sha is not None and wrapper_sha == cp_ref.get("wrapper_sha256")),
        "control_plane_workflow_sha_matches_diagnostic": bool(
            wf_sha is not None and wf_sha == cp_ref.get("workflow_sha256")),
        "audit_job_does_not_export_lex_require_delta": bool(
            blocks.get("audit") and "LEX_REQUIRE_DELTA" not in blocks.get("audit", "")),
        "team_job_exports_lex_require_delta": bool(
            blocks.get("team") and "export LEX_REQUIRE_DELTA=1" in blocks.get("team", "")),
        "inherited_diagnostic_preserved": bool(
            olddiag.get("verdict") == "INTEGRITY_FAILURE" and olddiag.get("exit_code") == 2
            and (olddiag.get("H2_pack_integrity") or {}).get("all_pass") is True),
        "production_logs_not_retrievable_unauthenticated": bool(
            o5.get("job_logs_http_status") == {"audit": "403", "team": "403"}),
        "quantum_ledger_rule_source_present": (REPO / LEDGER_HYP_REL).is_file(),
        "resumed_run_not_in_ledger_frozen_population": RESUMED not in population,
    }
    return {
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "reachability_critical_facts": reach_critical,
        "reachability_claim_ceiling": claim_ceiling,
        "mode_A_exit76_model_health": {
            "n_annotations_recounted": len(mode_a),
            "source": hist_api_dir_note(HIST_API_DIR_REL)},
        "mode_B_exit78_quantum": {
            "n_annotations_recounted": len(mode_b),
            "source": hist_api_dir_note(HIST_API_DIR_REL)},
        "later_team_captures_mode_a_count": len(later_mode_a),
        "mode_C_audit_exit1": {
            "historical_samples": len(hist_audit_msgs),
            "historical_all_bare_exit1": hist_audit_ok,
            "mid_samples": len(mid_audit_msgs),
            "mid2_samples": len(mid2_audit_msgs),
            "mid2_all_bare_exit1": mid2_audit_ok,
            "prior_dir_samples": len(p_audit_msgs),
            "prior_dir_all_bare_exit1": p_audit_ok,
            "current_samples": len(cur_audit_msgs),
            "current_run_annotation": cur_audit_msgs,
            "total_samples_including_current": total_audit,
            "all_samples_bare_exit1": all_bare},
        "local_audit_wrapper_diagnostic": {
            "path": DIAG_LOCAL_REL, "sha256": sha(REPO / DIAG_LOCAL_REL),
            "status": diag.get("status"),
            "pinned_in_freeze": freeze_cur.get("local_audit_wrapper_diagnostic_sha256")
                == sha(REPO / DIAG_LOCAL_REL),
            "wrapper_sha256_origin_main": wrapper_sha,
            "workflow_sha256_head": wf_sha,
            "free_limit_selected_model": fl.get("selected_model"),
            "free_limit_wrapper_exit_code": fl.get("wrapper_exit_code"),
            "free_limit_matches_network_re": static_fl.get("matches_network_re"),
            "free_limit_matches_auth_re": static_fl.get("matches_auth_re"),
            "zero_delta_wrapper_exit_code": zd.get("wrapper_exit_code"),
            "audit_job_exports_lex_require_delta": "LEX_REQUIRE_DELTA"
                in blocks.get("audit", ""),
            "team_job_exports_lex_require_delta": "export LEX_REQUIRE_DELTA=1"
                in blocks.get("team", ""),
            "claim_ceiling": diag_ceiling,
            "note": ("descriptive local diagnostic pinned in the freeze; candidate mechanism "
                     "only, never proof of the production error (job logs are HTTP 403)"),
        },
        "inherited_instrument_diagnostic": {
            "path": PRIOR_50181267821_DIAG_REL, "verdict": olddiag.get("verdict"),
            "exit_code": olddiag.get("exit_code"),
            "failed_controls": olddiag.get("failed_controls")},
        "statement": (
            "The resumed run 50185398798 audit leg reproduces mode C: team job success with "
            "a persisted complete pack, audit job failure only at the 'Independent audit' "
            "agent step with a single bare 'Process completed with exit code 1.' annotation, "
            "gate/persist/integrate skipped, resilience success. Historical witness counts "
            f"from pinned captures: mode A exit-76 {len(mode_a)} annotations, mode B exit-78 "
            f"{len(mode_b)} run, mode C bare exit-1 3 historical + 1 in 50181267821_github_api "
            "+ 1 in 50185398798_github_api + 1 in this run's capture dir (for 50185398798) = "
            f"{total_audit}. Later team captures carry no mode A (model rotation/auth warnings "
            "in 50181267821_github_api, empty in the two most recent). The prior 50181267821 "
            "reachability record stands 14/14 with its claim ceiling. A pinned local wrapper "
            "diagnostic reproduces an unclassified provider free-usage-limit error on the "
            "audit slot's model as a candidate mechanism for bare exit 1 (AUTH/NETWORK regexes "
            "do not match the phrase) and separately shows the zero-delta guard would exit 67 "
            "only if LEX_REQUIRE_DELTA=1 were inherited; the audit job does not export it. "
            "These are diagnosis only and never proof of the production error (logs HTTP 403). "
            "Resumed run 50185398798 is not in the frozen quantum-ledger population."),
    }


def hist_api_dir_note(d: str) -> str:
    return f"pinned captures {d}"


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(h1: dict, h2: dict, h3: dict, h4: dict, o5: dict, o6: dict) -> dict:
    a = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    b = G.multiset_relation({"a": 4}, {"a": 5})
    src = Path(__file__).read_text(encoding="utf-8")
    freeze = load_json(REPO / FREEZE_REL) if (REPO / FREEZE_REL).is_file() else {}
    mount_present = MOUNT.is_dir()
    prior_pin_fields = {
        f"prior_50185398798_{name}_sha256": PRIOR_PINS[name][1]
        for name in PRIOR_PINS
    }
    prior_freeze_ok = all(
        freeze.get(field) == sha(REPO / rel)
        for field, rel in prior_pin_fields.items())
    this_pins = {
        "hypothesis_sha256": sha(REPO / HYP_REL),
        "frozen_hypothesis_sha256": (freeze.get("hypothesis") or {}).get("sha256"),
        "instrument_sha256": sha(Path(__file__).resolve()),
        "frozen_instrument_sha256": (freeze.get("instrument") or {}).get("sha256"),
        "test_sha256": sha(REPO / TEST_REL),
        "frozen_test_sha256": (freeze.get("test") or {}).get("sha256"),
        "manifest_sha256": sha(REPO / API_DIR_REL / "MANIFEST.json"),
        "frozen_manifest_sha256": freeze.get("orchestration_evidence_manifest_sha256"),
        "remote_refs_sha256": sha(REPO / REFS_REL),
        "frozen_remote_refs_sha256": freeze.get("remote_refs_diagnostic_sha256"),
        "local_diagnostic_sha256": sha(REPO / DIAG_LOCAL_REL),
        "frozen_local_diagnostic_sha256":
            freeze.get("local_audit_wrapper_diagnostic_sha256"),
    }
    this_pins_ok = (
        this_pins["hypothesis_sha256"] == this_pins["frozen_hypothesis_sha256"]
        and this_pins["instrument_sha256"] == this_pins["frozen_instrument_sha256"]
        and this_pins["test_sha256"] == this_pins["frozen_test_sha256"]
        and this_pins["manifest_sha256"] == this_pins["frozen_manifest_sha256"]
        and this_pins["remote_refs_sha256"] == this_pins["frozen_remote_refs_sha256"]
        and this_pins["local_diagnostic_sha256"]
            == this_pins["frozen_local_diagnostic_sha256"]
        and prior_freeze_ok)
    return {
        "C1_multiset_relation_synthetic": {
            "holds": a["superset"] is False and a["deficit_roles"] == {"a": 1}
            and b["superset"] is True,
            "detail": "equal-total role deficit must fail; superset must pass"},
        "C2_marker_detector_absent_token": {
            "holds": G.marker_lines("some text\nwithout the token",
                                    f"TOKEN_ABSENT_{RUN_ID}") == [],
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
        "C5_this_run_freeze_pins": {
            "holds": this_pins_ok,
            "detail": {**this_pins,
                       "prior_freeze_pins_ok": prior_freeze_ok}},
        "C6_no_forbidden_invocation": {
            "holds": not re.search(
                r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|d2_path_scope_probe)",
                src),
            "detail": "no import of the standing falsifier or d2_path_scope_probe"},
        "C7_mount_head_git_resolved": {
            "holds": (h4.get("mount_head") is not None if mount_present else None),
            "not_applicable_when_mount_absent": not mount_present,
            "detail": h4.get("mount_head")},
        "C8_H1_snapshot_facts": {
            "holds": h1["all_pass"],
            "detail": "team ref == f934923c, subject names 50185398798, lab unmoved "
                      "at 84ad0cee, no audit ref, snapshot state stamps 50185398798, "
                      "all 9 expected pack files present"},
        "C9_prior_50185398798_pack_integrity": {
            "holds": h2["all_pass"],
            "detail": {"prior_verification_sha256": h2["prior_verification_sha256"],
                       "prior_report_cited_prefixes": h2["prior_report_cited_prefixes_count"],
                       "prior_report_cited_prefixes_unresolved":
                           h2["prior_report_cited_prefixes_unresolved"],
                       "replay_diff_paths":
                           (h2.get("replay_comparison") or {}).get("diff_paths_observed")}},
        "C10_preserved_50185398798_artifacts_pinned": {
            "holds": h3["all_pass"],
            "detail": {"pins_match": all(h3["pins"]["match"].values()),
                       "api_manifest_file_count": h3["api_manifest_file_count"]}},
        "C11_O5_orchestration_reported_all_true": {
            "holds": o5["n_checks_true"] == o5["n_checks"],
            "detail": f"{o5['n_checks_true']}/{o5['n_checks']} reported-only checks true"},
        "C12_state_integrity": {
            "holds": h3.get("state_all_pass") is True,
            "detail": "both state files, mandatory fields, refs, posture"},
        "C13_O6_diagnostics_reported_all_true": {
            "holds": o6["n_checks_true"] == o6["n_checks"],
            "detail": f"{o6['n_checks_true']}/{o6['n_checks']} reported-only checks true"},
    }


# --------------------------------------------------------------------------- #
# H3b - state integrity (assigned into H3 result by run)
# --------------------------------------------------------------------------- #
def h_state_integrity() -> dict:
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
            "accepted_run_id_not_advanced_to_this_run": d.get("accepted_run_id") == 40258497460,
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
            "resumed_run_id": d.get("resumed_run_id"),
            "posture": {k: d.get(k) for k in posture_keys if k in d},
        }
    return {"files": out, "all_pass": all_pass}


# --------------------------------------------------------------------------- #
# run
# --------------------------------------------------------------------------- #
def run(out_path: Path) -> int:
    started = time.time()
    hyp488 = load_json(REPO / HYP488_REL)
    h1 = h1_snapshot_facts()
    h2 = h2_prior_pack_integrity()
    h3 = h3_preserved_artifacts()
    state = h_state_integrity()
    h3["state_integrity"] = state
    h3["state_all_pass"] = state["all_pass"]
    h3["all_pass"] = all(h3.get("checks", {}).values()) and state["all_pass"]
    h4 = h4_precondition_now(hyp488, h2["prior_H4_recorded"])
    o5 = o5_orchestration_evidence(h1)
    o6 = o6_failure_mode_and_diagnostics(h1, o5)
    ctrl = controls(h1, h2, h3, h4, o5, o6)
    failed = [k for k, v in ctrl.items() if v.get("holds") is False]
    not_applicable = [k for k, v in ctrl.items() if v.get("holds") is None]
    integrity_ok = (not failed and h1["all_pass"] and h2["all_pass"] and h3["all_pass"])
    verdict = VERDICT_PASS if integrity_ok else "INTEGRITY_FAILURE"
    record = {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "resumed_snapshot_run_id": RESUMED,
        "snapshot_head": SNAPSHOT_HEAD,
        "generated_at_utc": utc_now(), "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict, "exit_code": 0 if integrity_ok else 2,
        "hypothesis": {"path": HYP_REL, "sha256": sha(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha(REPO / FREEZE_REL)},
        "instrument": {"path": INSTRUMENT_REL, "sha256": sha(Path(__file__))},
        "H1_snapshot_git_facts": h1,
        "H2_prior_50185398798_pack_integrity": h2,
        "H3_50185398798_preserved_artifacts": h3,
        "H4_precondition_on_current_mount": h4,
        "O5_orchestration_evidence_reported_only": o5,
        "O6_failure_mode_and_diagnostics_reported_only": o6,
        "controls": ctrl, "failed_controls": failed,
        "not_applicable_controls": not_applicable,
        "benchmark_reexecuted": False, "falsifier_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls_by_instrument": 0,
        "frozen_bar_moved": False, "frozen_edit": False, "serve_verdict_issued": False,
        "numeric_environment": {"python": platform.python_version(),
                                "platform": platform.platform()},
        "posture": {"packet_admitted": False, "machine_gate_ready": False,
                    "human_gate_ready": False, "ready_for_owner_session": False,
                    "owner_decision_required": False},
        "claim_ceiling": (
            "The persisted 50185398798 snapshot is verified from committed bytes: its "
            "complete pack (its own hypothesis/instrument/freeze+amendment+attempt-1/"
            "test/verification/replication/replay/post-update-recheck/state-update/"
            "report and 14-file API manifest) and its preserved verification of the "
            "50181267821 snapshot. Its team job succeeded and passed producer validation; "
            "the audit job failed at the 'Independent audit' step (mode C) before any "
            "gate, so nothing from 50185398798 is accepted evidence and "
            "origin/lab/evaluation is unmoved at 84ad0cee. Item-(2) remains "
            "NOT_YET_DISCRIMINATING. The pinned local audit-wrapper diagnostic is a "
            "candidate mechanism only; no product-quality, serve, label-soundness or "
            "human-gate claim; production log lines and annotation origin are not "
            "asserted (HTTP 403)."),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict, "exit_code": record["exit_code"],
        "H1_all_pass": h1["all_pass"],
        "H2_all_pass": h2["all_pass"], "H3_all_pass": h3["all_pass"],
        "H1_failed": [k for k, v in h1["checks"].items() if v is not True],
        "H2_failed": [k for k, v in h2["checks"].items() if v is not True],
        "H3_failed": [k for k, v in h3["checks"].items() if v is not True],
        "state_all_pass": state["all_pass"],
        "H4_preconditions": h4.get("preconditions"),
        "H4_item2_disposition": h4.get("item2_disposition"),
        "H4_agrees_with_prior": h4.get("agrees_with_prior_pack"),
        "O5_checks_true": f"{o5['n_checks_true']}/{o5['n_checks']}",
        "O6_checks_true": f"{o6['n_checks_true']}/{o6['n_checks']}",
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
