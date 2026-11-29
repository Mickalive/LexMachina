#!/usr/bin/env python3
"""Re-derive the product lane's accepted pointer from BOTH halves of requirement 4.

    python product/state_pointer_hygiene.py --write

Why this exists
---------------
Requirement 4 says a cycle is accepted only when (i) its independent audit gate
says gate=PASS / safe_to_integrate=true / required_fixes=[] AND (ii) the lane
branch contains the matching ``accept <lane> cycle <run_id>`` commit.  Product
had recorded CYCLE_40269774540 / 5adaa66d as accepted even though run
40284658455 had both halves, so the lane's own cycle test failed against the
accepted world.  This instrument makes the pointer a derived value instead of
prose: every check names the artifact it read, and a missing/unreadable input
is FAIL, never a silent pass.

Scope: state-pointer hygiene only.  It scores no frozen bar, changes no counter
claim, reads no Frontier verdict, and promotes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCHEMA = "product-state-pointer-hygiene/1"
CLAIM_CEILING = (
    "State-pointer hygiene only. Scores no frozen bar, changes no counter "
    "claim, reads no Frontier verdict and promotes nothing."
)
FAIL_CLOSED_FLAGS = (
    "human_gate_ready", "machine_gate_ready", "packet_admitted",
    "ready_for_owner_session",
)


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=str(REPO_ROOT), capture_output=True, text=True,
        check=True).stdout.strip()


def _origin_head() -> tuple[str, str]:
    """Prefer the live remote; fall back to the local origin tracking ref."""
    try:
        out = _git("ls-remote", "--heads", "origin",
                   "refs/heads/lab/product")
        if out:
            return out.split()[0], "git ls-remote --heads origin"
    except (subprocess.CalledProcessError, OSError):
        pass
    return (_git("rev-parse", "refs/remotes/origin/lab/product"),
            "git rev-parse refs/remotes/origin/lab/product")


def _check(name: str, claim: str, observed: Any, ok: bool) -> dict[str, Any]:
    return {"check": name, "claim": claim, "observed": observed,
            "status": "PASS" if ok else "FAIL"}


def verify(
    run_id: str | None = None,
    *,
    state: dict[str, Any] | None = None,
    gate: dict[str, Any] | None = None,
    head: str | None = None,
) -> dict[str, Any]:
    """Re-derive the pointer.  Injected dicts are for non-vacuity tests only."""
    st = state if state is not None else _load(REPO_ROOT / "state" / "product.json")
    rid = run_id or str(st.get("accepted_run_id") or "").removeprefix("CYCLE_")
    gate_path = (REPO_ROOT / "results" / "audit" / "product" /
                 f"CYCLE_{rid}_GATE.json")
    g = gate if gate is not None else _load(gate_path)
    head_value, head_source = ((head, "injected") if head is not None
                               else _origin_head())
    commit = str(st.get("accepted_commit") or "")
    checks: list[dict[str, Any]] = []

    checks.append(_check(
        "direction", "state/product.json parses and is anchored to v68",
        {"direction_version": st.get("direction_version"),
         "lane": st.get("lane")},
        st.get("direction_version") == 68 and st.get("lane") == "product"))
    checks.append(_check(
        "pointer", f"accepted_run_id names CYCLE_{rid}",
        {"accepted_run_id": st.get("accepted_run_id")},
        st.get("accepted_run_id") == f"CYCLE_{rid}"))

    checks.append(_check(
        "gate_half", "independent audit gate is PASS / integrable / fix-free",
        {"artifact": str(gate_path.relative_to(REPO_ROOT)),
         "gate": g.get("gate"), "safe_to_integrate": g.get("safe_to_integrate"),
         "required_fixes": g.get("required_fixes"),
         "sha256": _sha256(gate_path) if gate is None else "injected"},
        g.get("gate") == "PASS" and g.get("safe_to_integrate") is True
        and g.get("required_fixes") == []))

    subject = ""
    if head_value and commit and head_value.startswith(commit):
        try:
            subject = _git("log", "-1", "--format=%s", commit)
        except subprocess.CalledProcessError:
            subject = ""
    checks.append(_check(
        "branch_half",
        f"origin/lab/product HEAD is the accept commit for CYCLE_{rid}",
        {"head": head_value, "head_source": head_source,
         "accepted_commit": commit, "subject": subject},
        bool(commit) and head_value.startswith(commit)
        and subject == f"accept product cycle {rid}"))

    block = st.get("cycle_46223946441_state_pointer_hygiene") or {}
    halves = block.get("both_halves") or {}
    checks.append(_check(
        "disclosure",
        "state carries an append-only both-halves disclosure for this pointer",
        {"block_present": bool(block),
         "half_1_artifact": (halves.get("half_1") or {}).get("artifact"),
         "half_2_head": (halves.get("half_2") or {}).get("head"),
         "pointer_before": block.get("pointer_before")},
        bool(block) and (halves.get("half_1") or {}).get("artifact")
        == f"results/audit/product/CYCLE_{rid}_GATE.json"
        and (halves.get("half_2") or {}).get("head") == head_value
        and bool(block.get("pointer_before"))
        and block.get("pointer_before", {}).get("accepted_run_id")
        != st.get("accepted_run_id")))

    checks.append(_check(
        "posture",
        "every admission flag stays fail-closed while continuation is kept",
        {k: st.get(k) for k in FAIL_CLOSED_FLAGS}
        | {"continue_recommended": st.get("continue_recommended"),
           "owner_decision_required": st.get("owner_decision_required", False)},
        all(st.get(k) is False for k in FAIL_CLOSED_FLAGS)
        and st.get("continue_recommended") is True))

    failed = [c["check"] for c in checks if c["status"] != "PASS"]
    return {
        "schema": SCHEMA,
        "run_id": rid,
        "direction_version": st.get("direction_version"),
        "claim_ceiling": CLAIM_CEILING,
        "checks": checks,
        "n_claims": len(checks),
        "n_failed": len(failed),
        "verdict": "PASS" if not failed else "FAIL",
        "state_sha256": _sha256(REPO_ROOT / "state" / "product.json")
        if state is None else "injected",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=None,
                    help="GitHub run id; defaults to the state's accepted_run_id")
    ap.add_argument("--out", default=None, help="artifact path for --write")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    result = verify(args.run_id)
    if args.write:
        out = Path(args.out) if args.out else (
            REPO_ROOT / "results" / "product" / "state_pointer_hygiene" /
            f"CYCLE_{result['run_id']}_pointer.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                  sort_keys=True) + "\n", encoding="utf-8")
        try:
            shown = out.resolve().relative_to(REPO_ROOT)
        except ValueError:
            shown = out
        print(f"pointer artifact: {shown}")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for c in result["checks"]:
            print(f"[{c['status']}] {c['check']}: {c['claim']}")
        print(f"verdict: {result['verdict']} "
              f"({result['n_claims'] - result['n_failed']}/{result['n_claims']})")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
