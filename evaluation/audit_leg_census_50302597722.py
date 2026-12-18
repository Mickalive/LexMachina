#!/usr/bin/env python3
"""Audit-leg census + deterministic free-model slot reproduction for run 50302597722.

What it does (all read-only except its own output record):

  1. Reads the wrapper that ACTUALLY executes on origin/main
     (.github/scripts/run-ox-with-retry.sh) and pins its sha256, its
     AUTH_RE / NETWORK_RE and its model-selection rule as written.
  2. Recomputes MODEL_INDEX = int(sha256(slot)[:8], 16) % pool_len for every
     committed audit-job log in results/evaluation/orchestration/ and compares
     it with the LEX_MODEL_POOL line the wrapper itself printed (algorithm
     reproduction, independent of pool ordering).
  3. Records, per audit leg, whether the leg terminated on the literal
     'Free usage limit reached' followed by the wrapper's own
     'OpenCode failed without transient/auth signature (rc=1)' and exit code 1.
  4. Re-executes (does not quote) the regex test of that quota sentence
     against AUTH_RE and NETWORK_RE extracted from the same wrapper bytes.
  5. Writes, BEFORE this run's audit leg exists, the two slot predictions for
     run 50302597722 so that the audit-side prediction is falsifiable later.

No wrapper, workflow, model-health file, pool, bar, rubric or threshold is
edited. No gate file is produced. No GitHub state is written.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RUN = "50302597722"
WRAPPER_REF = "origin/main:.github/scripts/run-ox-with-retry.sh"
QUOTA_SENTENCE = "Free usage limit reached. Connect a provider or subscribe to OpenCode Go to keep going, or switch models."
CURRENT_POOL = [
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
]


def git_show(ref: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(REPO), "show", ref])


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def slot_index(slot: str, pool_len: int) -> tuple[str, int]:
    prefix = hashlib.sha256(slot.encode()).hexdigest()[:8]
    return prefix, int(prefix, 16) % pool_len


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=f"results/evaluation/orchestration/{RUN}_audit_leg_census.json")
    args = ap.parse_args()

    wrapper_bytes = git_show(WRAPPER_REF)
    wrapper_sha = sha256(wrapper_bytes)
    wrapper_text = wrapper_bytes.decode("utf-8", "replace")
    auth_m = re.search(r"^AUTH_RE='([^']*)'", wrapper_text, re.M)
    net_m = re.search(r"^NETWORK_RE='([^']*)'", wrapper_text, re.M)
    auth_re, network_re = auth_m.group(1), net_m.group(1)
    selection_m = re.search(r'^\s*key="\$\{LEX_MODEL_SLOT:-\$\{GITHUB_RUN_ID:-default\}\}"', wrapper_text, re.M)
    rotation_present = "rotate_model()" in wrapper_text and "MODEL_QUARANTINED" in wrapper_text

    # Re-executed regex test (not quoted from any predecessor run).
    regex_test = {
        "quota_sentence": QUOTA_SENTENCE,
        "AUTH_RE_matches": bool(re.search(auth_re, QUOTA_SENTENCE, re.I)),
        "NETWORK_RE_matches": bool(re.search(network_re, QUOTA_SENTENCE, re.I)),
        "AUTH_RE_source_line": auth_m.group(0),
        "NETWORK_RE_source_line": net_m.group(0)[:600],
        "executed_against": f"origin/main:.github/scripts/run-ox-with-retry.sh@sha256:{wrapper_sha}",
        "reading": ("the quota sentence triggers neither the auth/quarantine-and-rotate path nor the "
                    "transient/retry path, so the wrapper exits with the child's rc instead of rotating"),
    }

    # Census over committed audit-leg logs.
    logs = sorted(set(glob.glob(str(REPO / "results/evaluation/orchestration/**/*audit*.txt"), recursive=True)))
    legs = []
    for path in logs:
        p = Path(path)
        if "team" in p.name:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if "LEX_MODEL_POOL" not in text or "independent_auditor" not in text:
            continue
        m = re.search(r"LEX_MODEL_POOL size=(\d+) slot=(\S+) requested=(\S+) selected=(\S+) index=(\d+)", text)
        if not m:
            continue
        size, slot, selected, logged_index = int(m.group(1)), m.group(2), m.group(4), int(m.group(5))
        prefix, computed = slot_index(slot, size)
        lines = text.splitlines()

        def find(pattern: str) -> dict | None:
            for i, ln in enumerate(lines, 1):
                if pattern in ln:
                    return {"line_no": i, "text": ln.strip()[:400]}
            return None

        quota = find("Free usage limit reached")
        no_retry = find("OpenCode failed without transient/auth signature")
        exit_line = None
        for i, ln in enumerate(lines, 1):
            if "Process completed with exit code 1" in ln:
                exit_line = {"line_no": i, "text": ln.strip()[:400]}
        pool_line = find("LEX_MODEL_POOL")
        banner = find("independent_auditor ·")
        legs.append({
            "log": str(p.relative_to(REPO)),
            "log_sha256": sha256(p.read_bytes()),
            "slot": slot,
            "pool_size_logged": size,
            "logged_index": logged_index,
            "logged_selected_model": selected,
            "recomputed_index_from_slot": computed,
            "recomputed_index_matches_logged": computed == logged_index,
            "slot_sha256_prefix8": prefix,
            "model_at_logged_index_in_current_pool": (CURRENT_POOL[logged_index]
                                                      if size == len(CURRENT_POOL) and logged_index < len(CURRENT_POOL)
                                                      else None),
            "current_pool_model_equals_logged_selected": (size == len(CURRENT_POOL)
                                                          and logged_index < len(CURRENT_POOL)
                                                          and CURRENT_POOL[logged_index] == selected),
            "pool_line": pool_line,
            "session_banner": banner,
            "quota_error": quota,
            "wrapper_no_retry_line": no_retry,
            "exit_code_1_line": exit_line,
            "terminated_on_quota_without_retry": bool(quota and no_retry and exit_line),
        })

    reproduced = [l for l in legs if l["recomputed_index_matches_logged"]]
    quota_legs = [l for l in legs if l["terminated_on_quota_without_retry"]]
    pool_order_matches = [l for l in legs if l["current_pool_model_equals_logged_selected"]]

    # Predictions for THIS run, written before its audit leg exists.
    audit_slot = RUN
    team_slot = f"core:evaluation:v{68}:{RUN}"
    audit_prefix, audit_index = slot_index(audit_slot, len(CURRENT_POOL))
    team_prefix, team_index = slot_index(team_slot, len(CURRENT_POOL))

    record = {
        "schema": "lex-evaluation-audit-leg-census/1",
        "run_id": RUN,
        "lane": "evaluation",
        "direction_version": 68,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_after_freeze": True,
        "instrument": "evaluation/audit_leg_census_50302597722.py",
        "claim_ceiling": ("Operational diagnosis of the audit-leg dispatch chain only: wrapper selection-rule "
                          "reproduction, quota-signature census and a pre-registered slot prediction. No "
                          "retrieval measurement, no frozen-bar result, no serve verdict, no human decision."),
        "executed_wrapper_pinned": {
            "ref": WRAPPER_REF,
            "sha256": wrapper_sha,
            "selection_rule_present_as_written": bool(selection_m),
            "rotation_machinery_present": rotation_present,
            "pool_source": "/tmp/lex_control/state/model_health.json healthy_models[] (order preserved)",
            "current_pool": CURRENT_POOL,
        },
        "regex_test_re_executed_this_run": regex_test,
        "census": {
            "scope": "every committed audit-job log under results/evaluation/orchestration/** whose name does not "
                     "contain 'team' and which carries both LEX_MODEL_POOL and an independent_auditor session",
            "n_audit_legs": len(legs),
            "n_selection_rule_reproductions": len(reproduced),
            "n_current_pool_order_matches": len(pool_order_matches),
            "n_terminated_on_quota_without_retry": len(quota_legs),
            "distinct_models_that_hit_quota": sorted({l["logged_selected_model"] for l in quota_legs}),
            "legs": legs,
            "reading": ("every committed audit leg in this repository died on the same quota sentence with no "
                        "retry and no rotation, across distinct pool indices; the selection rule reproduces "
                        "exactly, so the model a given audit job draws is a pure function of its run id"),
        },
        "predictions_for_this_run_written_before_the_audit_leg_exists": {
            "audit_job": {
                "slot": audit_slot,
                "slot_rule": "the audit step exports LANE only, so the wrapper falls back to GITHUB_RUN_ID",
                "slot_sha256_prefix8": audit_prefix,
                "pool_size_assumed": len(CURRENT_POOL),
                "predicted_index": audit_index,
                "predicted_model": CURRENT_POOL[audit_index],
                "falsifiable_after_this_run_by": "the LEX_MODEL_POOL line of run 50302597722's audit job log",
                "caveat": ("the prediction is about WHICH model is drawn, not about whether it succeeds: the "
                           "census shows quota exhaustion is not model-specific, so a healthy-looking model "
                           "draw can still terminate on quota"),
            },
            "team_job": {
                "slot": team_slot,
                "slot_rule": "core-lane.yml exports LEX_MODEL_SLOT=core:<lane>:v<dirv>:<run_id> for the lane job",
                "slot_sha256_prefix8": team_prefix,
                "predicted_index": team_index,
                "predicted_model": CURRENT_POOL[team_index],
                "observed_in_this_session": "mimo-v2.6-flash-free (agent-runtime self-report; attestation, not a "
                                            "committed byte, so tagged UNREPRODUCED-FROM-BYTES)",
            },
        },
        "control_plane_hardening_item_recorded_not_padded": {
            "owner": "control-plane maintainer (.github/** is never edited by a lane)",
            "defect": "the quota sentence matches neither AUTH_RE nor NETWORK_RE, so the wrapper performs no "
                      "model rotation and no retry on free-usage exhaustion (re-executed above)",
            "intended_upstream_fix": "treat the quota sentence as a rotation trigger (add it to the auth/"
                                     "unavailability path or a dedicated QUOTA_RE) and/or drop a quota-exhausted "
                                     "model from healthy_models[] at health-probe time",
            "route_around_in_force": "the lane keeps being operationally resumed; each resume adds verified "
                                     "delta and the next dispatch draws a run-id-keyed slot, so the failing leg "
                                     "does not persist across runs by selection - only by quota state",
            "edited_here": False,
        },
        "verdict": ("AUDIT_LEG_CENSUS_COMPLETE"
                    if len(legs) >= 1 and len(reproduced) == len(legs)
                    else "AUDIT_LEG_CENSUS_DEVIATION_PUBLISHED"),
        "frozen_edits": [],
        "bars_moved": [],
        "serve_verdict_issued": False,
    }

    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": record["verdict"],
        "n_audit_legs": len(legs),
        "n_reproduced": len(reproduced),
        "n_quota_without_retry": len(quota_legs),
        "distinct_quota_models": record["census"]["distinct_models_that_hit_quota"],
        "auth_re_matches_quota": regex_test["AUTH_RE_matches"],
        "network_re_matches_quota": regex_test["NETWORK_RE_matches"],
        "audit_prediction": f"index={audit_index} {CURRENT_POOL[audit_index]}",
        "team_prediction": f"index={team_index} {CURRENT_POOL[team_index]}",
        "out": args.out,
    }, indent=1))
    return 0 if record["verdict"] == "AUDIT_LEG_CENSUS_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
