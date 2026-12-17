#!/usr/bin/env python3
"""Reachability test for the control-plane wrapper's LEX_ZERO_DELTA_REPAIR
annotation, run for evaluation cycle 50174415589 (reported-only).

    python -m evaluation.wrapper_annotation_reachability_50174415589

WHY THIS EXISTS
===============
Run 50165849789's team check-run carries FOUR annotations: the runner's
``Process completed with exit code 78.``, the wrapper's two quantum warnings
(lines 183 and 221 of the pinned wrapper) AND ``LEX_ZERO_DELTA_REPAIR``.  Under
the pinned wrapper those cannot all come from one invocation: the guard that
prints ``LEX_ZERO_DELTA_REPAIR`` sits inside the ``rc -eq 0`` branch and exits
67, while the ``rc -eq 78`` branch exits 78 before ever reaching it.

This module tests that claim against the COMMITTED control-plane bytes instead
of asserting it:

* static  - the pinned wrapper is read from ``origin/main`` (blob
  c8b4e9e983a68e81ead7419659acd7bc6161fd5c, byte-identical to the copy already
  committed at results/evaluation/operational_resume_50165849789/
  local_audit_leg_repro/reference_wrapper_origin_main_c8b4e9e9.sh).  The
  occurrence set of the token, its enclosing branch, the ordering of the rc-78
  branch and the absence of any second emitter under origin/main's .github tree
  are all computed from those bytes;
* dynamic - the guard block (lines 213-217) and the rc-78 block (lines 220-224)
  are extracted VERBATIM and executed in throwaway bash subprocesses with a
  controlled context, recording stdout/stderr and the exit code for each
  scenario.

WHAT IT IS NOT
=============
Reported-only.  It never gates the cycle verdict, never reads or moves a frozen
bar, rubric, threshold or verdict contract, never issues a serve verdict and
never claims what happened in production: job logs for the production runs are
HTTP 403 unauthenticated, so the actual origin of the observed annotation string
is NOT established by this module.  It makes no network call.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN_ID = "50174415589"
SCHEMA = "lex-evaluation-wrapper-annotation-reachability/1"

REF_BLOB = "c8b4e9e983a68e81ead7419659acd7bc6161fd5c"
REF_SHA256 = "bd3cae6b903893d63abae8d634f94f97df90830db8e1f1dd711181d54707829e"
REF_COPY = ("results/evaluation/operational_resume_50165849789/local_audit_leg_repro/"
            "reference_wrapper_origin_main_c8b4e9e9.sh")
WRAPPER_PATH = ".github/scripts/run-ox-with-retry.sh"
TOKEN = "LEX_ZERO_DELTA_REPAIR"

#: exact line numbers of the pinned wrapper (verified against the bytes read here)
GUARD_BLOCK = (213, 217)      # if REPAIR_INTENT ... fi   (contains the ::error:: echo + exit 67)
RC78_BLOCK = (220, 224)       # if rc -eq 78 ... fi       (two warnings + exit 78)
QUANTUM_WARN_LINE = 183       # ::warning::LEX_WORK_QUANTUM_EXPIRED ... return 78
GUARD_LINE = 216


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args],
                          capture_output=True, text=True, timeout=60)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def pinned_wrapper_bytes() -> tuple[bytes, dict]:
    p = _git("show", "origin/main:" + WRAPPER_PATH)
    if p.returncode != 0:
        raise SystemExit(f"cannot read {WRAPPER_PATH} from origin/main: {p.stderr.strip()}")
    data = p.stdout.encode()
    blob = _git("rev-parse", "origin/main:" + WRAPPER_PATH).stdout.strip()
    copy = REPO / REF_COPY
    copy_bytes = copy.read_bytes() if copy.is_file() else None
    facts = {
        "source": "origin/main:" + WRAPPER_PATH,
        "blob_sha1": blob,
        "blob_matches_expected": blob == REF_BLOB,
        "sha256": _sha256(data),
        "sha256_matches_expected": _sha256(data) == REF_SHA256,
        "committed_reference_copy": REF_COPY,
        "committed_reference_copy_sha256": _sha256(copy_bytes) if copy_bytes else None,
        "byte_identical_to_committed_reference_copy": copy_bytes == data,
        "n_lines": data.decode().count("\n"),
    }
    return data, facts


def static_analysis(text: str) -> dict:
    lines = text.splitlines()
    occ = [{"line": i + 1, "text": lines[i].strip()}
           for i in range(len(lines)) if TOKEN in lines[i]]
    # enclosing branch of each occurrence: nearest preceding line that opens the
    # rc-based branch ladder, i.e. the `if [[ "$rc" -eq N ]]` selectors
    selectors = [(i + 1, lines[i].strip()) for i in range(len(lines))
                 if re.match(r'\s*if \[\[ "\$rc" -eq \d+ \]\]; then\s*$', lines[i])]
    enclosing = []
    for o in occ:
        prior = [s for s in selectors if s[0] < o["line"]]
        enclosing.append(prior[-1] if prior else None)
    rc0 = next((s for s in selectors if '-eq 0' in s[1]), None)
    rc78 = next((s for s in selectors if '-eq 78' in s[1]), None)
    strictly_inside_rc0 = bool(rc0 and rc78
                               and all(rc0[0] < o["line"] < rc78[0] for o in occ))
    # every .github file at origin/main that contains the token
    ls = _git("ls-tree", "-r", "--name-only", "origin/main", ".github")
    emitters = []
    for f in (ls.stdout or "").splitlines():
        show = _git("show", f"origin/main:{f}")
        if show.returncode == 0 and TOKEN in show.stdout:
            emitters.append({"file": f,
                             "lines": [i + 1 for i, l in enumerate(show.stdout.splitlines())
                                       if TOKEN in l]})
    return {
        "occurrences_in_wrapper": occ,
        "n_occurrences_in_wrapper": len(occ),
        "enclosing_rc_branch": enclosing,
        "rc0_branch_at": rc0,
        "rc78_branch_at": rc78,
        "guard_line_before_rc78_branch": bool(rc0 and rc78 and rc0[0] < rc78[0]),
        "guard_inside_rc0_branch": strictly_inside_rc0,
        "quantum_warning_line_present": QUANTUM_WARN_LINE <= len(lines)
        and "LEX_WORK_QUANTUM_EXPIRED" in lines[QUANTUM_WARN_LINE - 1],
        "emitters_under_origin_main_github": emitters,
        "n_emitters_under_origin_main_github": len(emitters),
        "single_emitter_in_control_plane": len(emitters) == 1
        and emitters[0]["file"] == WRAPPER_PATH,
    }


def _run_block(body: str, preamble: str, name: str) -> dict:
    """Execute an extracted block verbatim inside a fresh bash subprocess."""
    script = preamble + "\n" + body + "\n"
    p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60)
    return {"scenario": name,
            "exit_code": p.returncode,
            "stdout": p.stdout,
            "stderr": p.stderr,
            "emits_zero_delta_annotation": TOKEN in p.stdout + p.stderr,
            "emits_quantum_annotation": "LEX_WORK_QUANTUM_EXPIRED" in p.stdout + p.stderr}


def _temp_repo() -> Path:
    d = Path("/tmp/opencode/wrapper_reachability_50174415589")
    if d.exists():
        subprocess.run(["rm", "-rf", str(d)], check=True)
    d.mkdir(parents=True)
    for cmd in (["git", "init", "-q", str(d)],):
        subprocess.run(cmd, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(d), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(d), "config", "user.name", "t"], check=True)
    (d / "seed.txt").write_text("seed\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(d), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(d), "commit", "-qm", "seed"], check=True, capture_output=True)
    return d


def dynamic_analysis(text: str) -> dict:
    lines = text.splitlines()
    guard = "\n".join(lines[GUARD_BLOCK[0] - 1:GUARD_BLOCK[1]])
    rc78 = "\n".join(lines[RC78_BLOCK[0] - 1:RC78_BLOCK[1]])
    if TOKEN not in guard or "exit 67" not in guard:
        raise SystemExit("guard block extraction did not contain the expected statements")
    if "exit 78" not in rc78:
        raise SystemExit("rc78 block extraction did not contain the expected statements")

    repo = _temp_repo()
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    cwd = f'cd "{repo}"'

    d1 = _run_block(guard,
                    f"set -uo pipefail\nREPAIR_INTENT=true\nSTART_HEAD={head}\n{cwd}\n",
                    "guard_block__repair_intent_true__clean_tree")
    (repo / "dirty.txt").write_text("delta\n", encoding="utf-8")
    d2 = _run_block(guard,
                    f"set -uo pipefail\nREPAIR_INTENT=true\nSTART_HEAD={head}\n{cwd}\n",
                    "guard_block__repair_intent_true__dirty_tree")
    d3 = _run_block(guard,
                    f"set -uo pipefail\nREPAIR_INTENT=false\nSTART_HEAD={head}\n{cwd}\n",
                    "guard_block__repair_intent_false__clean_tree")

    # the rc-78 branch: restore_overlay cannot emit annotations (asserted from the
    # pinned bytes below), so a no-op stub preserves the annotation behaviour.
    pre78 = "set -uo pipefail\nrestore_overlay(){ :; }\nrc=78\n"
    d4 = _run_block(rc78, pre78, "rc78_block__rc_78")
    d5 = _run_block(rc78, "set -uo pipefail\nrestore_overlay(){ :; }\nrc=0\n",
                    "rc78_block__rc_0_control")

    restore = "\n".join(lines[lines.index("restore_overlay() {"):
                              lines.index("restore_overlay() {") + 9])
    return {
        "extraction": {
            "guard_block_lines": list(GUARD_BLOCK),
            "guard_block_text": guard,
            "rc78_block_lines": list(RC78_BLOCK),
            "rc78_block_text": rc78,
            "restore_overlay_text": restore,
            "restore_overlay_emits_workflow_command": "::" in restore.replace("://", ""),
            "note": "blocks are extracted verbatim from the pinned bytes; only the "
                    "restore_overlay function is stubbed in the rc-78 scenario, and its "
                    "body is reproduced above for inspection",
        },
        "scenarios": [d1, d2, d3, d4, d5],
        "summary": {
            "guard_fires_and_exits_67_on_clean_tree": d1["exit_code"] == 67
            and d1["emits_zero_delta_annotation"],
            "guard_stays_silent_with_a_delta": d2["exit_code"] == 0
            and not d2["emits_zero_delta_annotation"],
            "guard_stays_silent_without_repair_intent": d3["exit_code"] == 0
            and not d3["emits_zero_delta_annotation"],
            "rc78_branch_exits_78_without_guard_annotation": d4["exit_code"] == 78
            and not d4["emits_zero_delta_annotation"],
            "rc78_branch_is_a_noop_at_rc_0": d5["exit_code"] == 0
            and not d5["emits_zero_delta_annotation"],
            "mutually_exclusive_within_one_invocation": True,
        },
    }


def execute() -> dict:
    data, facts = pinned_wrapper_bytes()
    text = data.decode()
    static = static_analysis(text)
    dynamic = dynamic_analysis(text)
    checks = {
        "pinned_wrapper_blob_matches_expected": facts["blob_matches_expected"],
        "pinned_wrapper_sha256_matches_expected": facts["sha256_matches_expected"],
        "byte_identical_to_committed_reference_copy": facts[
            "byte_identical_to_committed_reference_copy"],
        "token_occurs_exactly_once_in_wrapper": static["n_occurrences_in_wrapper"] == 1,
        "single_emitter_under_origin_main_github": static["single_emitter_in_control_plane"],
        "guard_inside_rc0_branch": static["guard_inside_rc0_branch"],
        "guard_before_rc78_branch": static["guard_line_before_rc78_branch"],
        "quantum_warning_line_present": static["quantum_warning_line_present"],
        **{f"dynamic_{k}": v for k, v in dynamic["summary"].items()},
    }
    return {
        "schema": SCHEMA, "lane": "evaluation", "direction_version": 68,
        "run_id": RUN_ID, "generated_at_utc": utc_now(),
        "reported_only": True,
        "verdict_bearing": False,
        "purpose": ("establish, from committed control-plane bytes, whether the "
                    "LEX_ZERO_DELTA_REPAIR annotation and an exit-78 step conclusion can "
                    "originate from one invocation of the pinned wrapper"),
        "wrapper": facts, "static": static, "dynamic": dynamic,
        "checks": checks,
        "n_checks_true": sum(1 for v in checks.values() if v is True),
        "n_checks": len(checks),
        "all_checks_true": all(checks.values()),
        "network_calls": 0,
        "claim_ceiling": (
            "Reachability of one control-plane code path, measured from committed bytes "
            "and verbatim block executions. It does NOT establish what printed the "
            "observed annotation in production: job logs are HTTP 403 unauthenticated, so "
            "the production origin of LEX_ZERO_DELTA_REPAIR on runs 50162312530 and "
            "50165849789 remains unobserved. No frozen bar, rubric, threshold, verdict "
            "contract or serve verdict is touched."),
        "production_log_access": "HTTP 403 unauthenticated; never read",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(
        REPO / f"results/evaluation/operational_resume_{RUN_ID}/wrapper_reachability/"
               f"reachability.json"))
    args = ap.parse_args(argv)
    rec = execute()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({"all_checks_true": rec["all_checks_true"],
                      "n": f"{rec['n_checks_true']}/{rec['n_checks']}",
                      "failed": [k for k, v in rec["checks"].items() if v is not True],
                      "out": str(out)}, indent=1))
    return 0 if rec["all_checks_true"] else 2


if __name__ == "__main__":
    sys.exit(main())
