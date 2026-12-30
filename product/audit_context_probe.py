#!/usr/bin/env python3
"""Local audit-context probe: can the audit job's OWN preflight run here?

Why this exists
---------------
The audit job's ``Independent audit`` step fails in ~16 s on every sampled
core-lane run while the team job (same wrapper, same runner pool) succeeds.
Job logs are admin-only (HTTP 403), so the log-level cause is unobservable
from CI.  What CAN be observed is whether the deterministic pre-flight
inputs of that step - the agent card, the healthy model pool, the opencode
binary, and a boot of ``--agent independent_auditor`` - are broken in the
producer environment of the same workflow generation.

This probe executes exactly those boots (one trivial prompt per healthy
pool model, plus one ``independent_auditor`` boot) and records commands,
exit codes and elapsed seconds.  It is a NEGATIVE-RESULT instrument: if
everything boots (rc=0), the failure is NOT reproduced by card/pool/binary
in this environment and the cause stays with the unobservable log-level
surface; if something fails, that failure IS the finding.

It never runs an audit, never writes an auditor-namespace path, and never
mints a gate: the auditor boot gets a reply-only prompt with an explicit
no-tools instruction.

Usage
-----
    python3 product/audit_context_probe.py --run-id 52690548809 \
        --out results/product/orchestration/CYCLE_52690548809_audit_context_probe.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "product-audit-context-probe/1"
HEALTH = Path("/tmp/lex_control/state/model_health.json")
CARDS = ROOT / "docs" / "agents" / "AGENT_CARDS.md"
AGENT_FILE = ROOT / ".opencode" / "agents" / "independent_auditor.md"
OPENCODE = Path.home() / ".opencode" / "bin" / "opencode"
BOOT_TIMEOUT_S = 90


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run(cmd: list[str], timeout: int) -> dict[str, Any]:
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True,
                              text=True, timeout=timeout, check=False)
        return {
            "command": " ".join(cmd),
            "exit_code": proc.returncode,
            "seconds": round(time.monotonic() - started, 2),
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": " ".join(cmd),
            "exit_code": None,
            "seconds": round(time.monotonic() - started, 2),
            "stdout_tail": str(exc.stdout or "")[-2000:],
            "stderr_tail": str(exc.stderr or "")[-2000:],
            "timed_out": True,
        }


def card_inventory() -> dict[str, Any]:
    registry = CARDS.read_text(encoding="utf-8") if CARDS.is_file() else ""
    n_cards = len(re.findall(r"<!-- AGENT_CARD: independent_auditor ",
                             registry))
    return {
        "agent_file_present": AGENT_FILE.is_file(),
        "agent_file_sha256": (
            hashlib.sha256(AGENT_FILE.read_bytes()).hexdigest()
            if AGENT_FILE.is_file() else None),
        "registry_card_count_independent_auditor": n_cards,
        "registry_path": str(CARDS.relative_to(ROOT)),
    }


def probe(run_id: str) -> dict[str, Any]:
    health: dict[str, Any] = {}
    if HEALTH.is_file():
        health = json.loads(HEALTH.read_text(encoding="utf-8"))
    pool = list(health.get("healthy_models") or [])
    resolved = health.get("resolved_model")
    inventory = card_inventory()

    boots: list[dict[str, Any]] = []
    if not OPENCODE.is_file():
        boots.append({"model": None, "error": f"missing binary {OPENCODE}"})
    for i, model in enumerate(pool, start=1):
        token = f"PROBE-{run_id}-M{i}"
        boots.append({
            "model": model,
            "kind": "pool_model_boot",
            **_run([str(OPENCODE), "run", "--model", model,
                    f"Reply with exactly: {token}"], BOOT_TIMEOUT_S),
            "expected_token": token,
        })
    if resolved and OPENCODE.is_file():
        token = f"PROBE-{run_id}-AUD"
        boots.append({
            "model": resolved,
            "kind": "independent_auditor_boot",
            "agent": "independent_auditor",
            **_run([str(OPENCODE), "run", "--model", resolved,
                    "--agent", "independent_auditor",
                    f"Reply with exactly: {token}. Do not use any tools."],
                   BOOT_TIMEOUT_S),
            "expected_token": token,
        })

    for b in boots:
        if "exit_code" in b:
            b["token_seen"] = b["expected_token"] in (b.get("stdout_tail") or "")

    ok = bool(boots) and all(
        b.get("exit_code") == 0 and b.get("token_seen") for b in boots)
    return {
        "schema": SCHEMA,
        "generated_at": _utcnow(),
        "run_id": str(run_id),
        "environment": {
            "note": "executed inside the team job of the same workflow "
                    "generation that the audit job runs in",
            "opencode_binary": str(OPENCODE),
            "opencode_present": OPENCODE.is_file(),
            "health_file": str(HEALTH),
            "health_healthy": health.get("healthy"),
            "resolved_model": resolved,
            "pool": pool,
        },
        "agent_card": inventory,
        "boots": boots,
        "verdict": ("ALL_BOOTS_OK" if ok else "BOOT_FAILURE_OBSERVED"),
        "claim_ceiling": (
            "Environment probe only. A green verdict means the failure is "
            "NOT reproduced by agent card / model pool / binary boot in this "
            "environment; it does NOT identify the CI log-level cause (still "
            "unobserved, logs endpoint HTTP 403) and it does not adjudicate "
            "any run."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    rec = probe(args.run_id)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "verdict": rec["verdict"],
        "n_boots": len(rec["boots"]),
        "boots": [{k: b.get(k) for k in ("kind", "model", "exit_code",
                                         "token_seen", "seconds")}
                  for b in rec["boots"]],
    }, indent=2))
    return 0 if rec["verdict"] == "ALL_BOOTS_OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
