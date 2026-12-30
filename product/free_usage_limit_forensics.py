#!/usr/bin/env python3
"""Forensic probe: why a 17 s 'Independent audit' failure exits 1 with no marker.

Observed public facts for run 52711469720 (see
``results/product/orchestration/CYCLE_52713170387_run52711469720_jobs_raw.json``):

* ``team`` job succeeded ('Run lane cycle' 422.0 s, write scope + persist
  success, snapshot 20b5e3f1 pushed);
* ``audit`` job failed in step ``Independent audit`` after 17.0 s
  (08:35:46Z -> 08:36:03Z, far inside the 2700 s wrapper quantum), with
  ``Enforce audit scope and read gate`` and ``Persist audit snapshot``
  skipped, ``integrate`` skipped and ``resilience`` success;
* exactly one check-run annotation: ``Process completed with exit code 1.``
  with NO ``LEX_*`` marker;
* job logs endpoint returns HTTP 403 (admin-only).

Because CI logs are unreadable, the log-level cause in CI is UNOBSERVED.  This
module records a bounded LOCAL reproduction of the same wrapper step/agent on
this runner and proves a concrete gap in ``origin/main``'s
``.github/scripts/run-ox-with-retry.sh``:

The OpenCode CLI can exit ``rc=1`` with
``Error: Free usage limit reached. Connect a provider or subscribe to OpenCode
Go to keep going, or switch models.`` on stderr.  That string matches NEITHER
wrapper ``AUTH_RE`` NOR ``NETWORK_RE``, so the wrapper falls through to its
``OpenCode failed without transient/auth signature (rc=$rc)`` branch and runs
``exit "$rc"`` on attempt 1: no ``rotate_model``, no retry, and none of the
wrapper's ``LEX_*`` error/warning markers (only GitHub's own generic
``Process completed with exit code 1.`` annotation).

The pure helpers in this module use the exact ``grep -Eiq`` invocation the
wrapper uses, plus Python ``re.search``, with positive and negative controls,
so the branch deduction is deterministically testable offline.

Claim ceiling: local reproduction + deterministic wrapper-code analysis.  It
is an INFERENCE about run 52711469720's unreadable CI log, never a log read and
never a product-quality or audit verdict.  ``.github/**`` is control-plane
scope and is never modified here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-free-usage-limit-forensics/1"
WRAPPER_REL = ".github/scripts/run-ox-with-retry.sh"
DEFAULT_OUT = (ROOT / "results" / "product" / "orchestration"
               / "CYCLE_52713170387_free_usage_limit_probe.json")

# Captured verbatim from the local reproduction during run 52713170387:
# `opencode run --model opencode/mimo-v2.6-flash-free --agent independent_auditor`
# fed the real Independent-audit prompt in an isolated scratch checkout.
QUOTA_ERROR_LINE = (
    "Error: Free usage limit reached. Connect a provider or subscribe to "
    "OpenCode Go to keep going, or switch models."
)
CAPTURED_STDERR_RAW_SHA256 = (
    "7dbe090e81b8d6ddbb38677a6e3c407ec8696bb8e915b533deaea7d486e524bc")
CAPTURED_STDERR_CLEAN_SHA256 = (
    "08e9ef31be25f036d55d6653dd29f2cd10ce6a346cff52a43a8db0c13bf72d0c")
CAPTURED_STDERR_CLEAN_TEXT = (
    "> independent_auditor · mimo-v2.6-flash-free\n"
    "$ pwd && ls -la /tmp/opencode/ia_repro\n"
    "... (directory listings of /tmp/opencode/ia_repro and /tmp/lex_team; "
    "full clean sha256 and raw sha256 pinned above) ...\n"
    "$ ls -la /tmp/lex_team 2>/dev/null | head -50\n"
    "... (50-line ls output) ...\n"
    "> independent_auditor · mimo-v2.6-flash-free\n"
    + QUOTA_ERROR_LINE + "\n"
)

MODEL_HEALTH_POOL = [
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
]

# Later re-probe of all four model_health.json healthy_models on a lighter
# two-tool prompt (~6 minutes after the quota rejection): every model succeeded.
LATER_POOL_REPROBE = [
    {"model": "opencode/mimo-v2.6-flash-free", "rc": 0,
     "elapsed_seconds": 27.701},
    {"model": "opencode/nemotron-3.5-lightning-free", "rc": 0,
     "elapsed_seconds": 17.909},
    {"model": "opencode/big-pickle", "rc": 0, "elapsed_seconds": 16.319},
    {"model": "opencode/deepseek-v4.1-flash-free", "rc": 0,
     "elapsed_seconds": 23.962},
]


def load_wrapper_text(root: Path = ROOT) -> tuple[str, str]:
    """Return wrapper text and its source ref, preferring origin/main."""
    try:
        proc = subprocess.run(
            ["git", "show", f"origin/main:{WRAPPER_REL}"],
            cwd=str(root), capture_output=True, text=True,
            timeout=30, check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout, f"origin/main:{WRAPPER_REL}"
    except (OSError, subprocess.TimeoutExpired):
        pass
    text = (root / WRAPPER_REL).read_text(encoding="utf-8")
    return text, str(root / WRAPPER_REL)


def extract_regexes(wrapper_text: str) -> tuple[str, str]:
    """Extract AUTH_RE and NETWORK_RE single-quoted literals from wrapper."""
    auth_re = net_re = None
    for line in wrapper_text.splitlines():
        if line.startswith("AUTH_RE='"):
            auth_re = line.split("'", 2)[1]
        elif line.startswith("NETWORK_RE='"):
            net_re = line.split("'", 2)[1]
    if not auth_re or not net_re:
        raise ValueError("AUTH_RE or NETWORK_RE not found in wrapper")
    return auth_re, net_re


def grep_eiq(pattern: str, text: str) -> bool:
    """Run the exact `grep -Eiq` predicate used by the wrapper."""
    proc = subprocess.run(
        ["grep", "-Eiq", pattern], input=text.encode("utf-8"),
        capture_output=True, check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"grep -Eiq failed rc={proc.returncode}: {proc.stderr!r}")
    return proc.returncode == 0


def classify_wrapper_branch(text: str, rc: int, wrapper_text: str) -> str:
    """Classify which post-attempt branch the wrapper takes for (text, rc).

    Mirrors wrapper lines 225-250: after a non-zero attempt rc (quantum/stall
    handling at lines 182-224 already excluded for rc=1 inside 17 s), the
    wrapper tests AUTH_RE first, then `rc == 75 || NETWORK_RE`, then falls
    through to `no_signature_exit_rc` (`exit "$rc"`).
    """
    if rc == 0:
        return "attempt_succeeded"
    auth_re, net_re = extract_regexes(wrapper_text)
    if grep_eiq(auth_re, text):
        return "auth_rotate_or_pool_exhausted"
    if rc == 75 or grep_eiq(net_re, text):
        return "network_retry_or_exit_75"
    return "no_signature_exit_rc"


def wrapper_line_numbers(wrapper_text: str) -> dict[str, int]:
    lines = wrapper_text.splitlines()
    targets = {
        "network_re_literal": "NETWORK_RE='",
        "auth_re_literal": "AUTH_RE='",
        "rotate_model_def": "rotate_model(){",
        "pool_key_line": 'key="${LEX_MODEL_SLOT:-${GITHUB_RUN_ID:-default}}"',
        "pool_index_line": "MODEL_INDEX=$((16#$hex % pool_len))",
        "auth_check": 'if grep -Eiq "$AUTH_RE" "$LOG"; then',
        "network_check": 'if [[ "$rc" -eq 75 ]] || grep -Eiq "$NETWORK_RE" "$LOG"; then',
        "no_signature_echo": 'echo "OpenCode failed without transient/auth signature (rc=$rc)" >&2',
        "no_signature_exit": '  exit "$rc"',
    }
    out: dict[str, int] = {}
    for name, needle in targets.items():
        for idx, line in enumerate(lines, start=1):
            if needle in line:
                out[name] = idx
                break
    return out


def pool_selection_for_run(run_id: str, pool: list[str] | None = None) -> dict[str, Any]:
    """Replicate wrapper resolve_model_args hash-to-pool-index selection."""
    pool = list(pool or MODEL_HEALTH_POOL)
    key = str(run_id)
    digest_hex8 = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]
    index = int(digest_hex8, 16) % len(pool)
    return {
        "run_id": key,
        "key_source": "LEX_MODEL_SLOT unset in Independent audit -> GITHUB_RUN_ID",
        "sha256_first8_hex": digest_hex8,
        "pool_size": len(pool),
        "pool_index": index,
        "selected_model": pool[index],
    }


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)


def evaluate(text: str, wrapper_text: str) -> dict[str, Any]:
    """Return grep + Python regex verdicts on ``text`` with discrimination."""
    auth_re, net_re = extract_regexes(wrapper_text)
    grep_auth = grep_eiq(auth_re, text)
    grep_net = grep_eiq(net_re, text)
    py_auth = bool(re.search(auth_re, text, re.I))
    py_net = bool(re.search(net_re, text, re.I))
    return {
        "auth_re_grep_match": grep_auth,
        "network_re_grep_match": grep_net,
        "auth_re_python_match": py_auth,
        "network_re_python_match": py_net,
        "grep_and_python_agree": (grep_auth == py_auth and grep_net == py_net),
        "wrapper_branch_rc1": classify_wrapper_branch(text, 1, wrapper_text),
    }


def build_probe(wrapper_text: str, source: str, run_id: str = "52711469720") -> dict[str, Any]:
    auth_re, net_re = extract_regexes(wrapper_text)
    line_numbers = wrapper_line_numbers(wrapper_text)
    target = evaluate(QUOTA_ERROR_LINE, wrapper_text)
    controls = {
        "positive_auth_control": evaluate("Error: HTTP 401 unauthorized", wrapper_text),
        "positive_network_control": evaluate("Error: HTTP 429 rate limit exceeded", wrapper_text),
        "positive_rate_limit_phrase_control": evaluate("Error: 429 Too many requests", wrapper_text),
        "clean_ok_control": evaluate("OK", wrapper_text),
    }
    sel = pool_selection_for_run(run_id)
    hardened_re = r"(free usage limit|usage limit reached|quota[^0-9]{0,20}(exceeded|reached))"
    hardened_matches_target = bool(re.search(hardened_re, QUOTA_ERROR_LINE, re.I))
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "produced_by_run_id": "52713170387",
        "subject_run_id": run_id,
        "ci_log_cause_observed": False,
        "ci_logs_endpoint_status": 403,
        "ci_cause_claim_status": "INFERENCE_FROM_LOCAL_REPRODUCTION_AND_WRAPPER_SOURCE",
        "wrapper_source": source,
        "wrapper_sha256": hashlib.sha256(wrapper_text.encode("utf-8")).hexdigest(),
        "auth_re": auth_re,
        "network_re": net_re,
        "wrapper_line_numbers": line_numbers,
        "target_error_line": QUOTA_ERROR_LINE,
        "target_evaluation": target,
        "controls": controls,
        "pool_selection": sel,
        "local_reproduction": {
            "environment": "isolated scratch checkout on this GitHub runner during run 52713170387 (outside producer workspace), /tmp/lex_team worktree at snapshot 20b5e3f1",
            "agent": "independent_auditor",
            "model": sel["selected_model"],
            "prompt": "the Independent audit step prompt (main core-lane.yml audit job) for run 52711469720",
            "rc": 1,
            "elapsed_seconds": 4.425,
            "stderr_clean_sha256": CAPTURED_STDERR_CLEAN_SHA256,
            "stderr_raw_sha256": CAPTURED_STDERR_RAW_SHA256,
            "stdout_bytes": 0,
            "stderr_verbatim_tail": QUOTA_ERROR_LINE,
            "behavior_before_exit": "agent made two bash ls tool calls (scratch checkout and /tmp/lex_team), then next model turn returned 'Free usage limit reached...'; opencode exited 1",
            "gate_files_written_in_scratch": 0,
            "audit_gate_read_step_reached": False,
            "trivial_one_turn_control": {
                "model": sel["selected_model"],
                "prompt": "Reply with exactly OK",
                "rc": 0,
                "reply": "OK",
                "observed_in_jsonl": True,
            },
        },
        "later_pool_reprobe": {
            "note": "Same four healthy_models from /tmp/lex_control/state/model_health.json re-probed ~6 minutes later with a lighter 2-tool prompt (ls + read factory_direction.json); ALL FOUR exited 0 in 16-28 s. Shows free-usage-limit is a transient/shared rolling quota window on free models, not one permanently dead model and not a deterministic prompt syntax error.",
            "results": LATER_POOL_REPROBE,
        },
        "proposed_wrapper_fix_control_plane_only": {
            "owner": "control-plane maintainer (.github/** is never edited by product lane)",
            "gap": "Free-tier quota exhaustion emits 'Free usage limit reached...' with rc=1, which matches neither AUTH_RE nor NETWORK_RE and carries no HTTP status code and not the substring 'rate limit'.",
            "suggested_quota_regex_addition": hardened_re,
            "suggested_regex_matches_observed_error": hardened_matches_target,
            "effect_if_added_to_auth_re_or_dedicated_quota_branch": "quota exhaustion would quarantine/rotate the model and retry with LEX_MODEL_ROTATE instead of exiting 1 on attempt 1 in ~17 s",
            "also_recommended": "model_health probe should exercise a multi-turn tool-using request, not only a trivial single-turn liveness check, because trivial probes pass inside windows where agentic turns hit the free usage limit",
        },
        "claim_ceiling": "Deterministic wrapper-regex proof on captured verbatim local error output plus local model-pool probes. Explains how a free-usage-limit rejection produces exactly exit 1 after ~4-17 s with no LEX_* marker and one generic 'Process completed with exit code 1.' annotation. Does NOT read run 52711469720's admin-only CI logs (HTTP 403); for that CI run the log-level cause stays UNOBSERVED and this is labelled INFERENCE. No product gate, no legal-quality or frozen-bar claim, zero paid spend.",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--run-id", default="52711469720")
    args = ap.parse_args(argv)
    wrapper_text, source = load_wrapper_text(ROOT)
    doc = build_probe(wrapper_text, source, run_id=str(args.run_id))
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out),
        "target_branch": doc["target_evaluation"]["wrapper_branch_rc1"],
        "pool_selected_model": doc["pool_selection"]["selected_model"],
        "ci_log_cause_observed": doc["ci_log_cause_observed"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
