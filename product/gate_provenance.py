#!/usr/bin/env python3
"""Did the PRODUCER write into the independent auditor's namespace?

Why this module exists (operational resume of run 52596765504)
--------------------------------------------------------------
The recurring defect class on this lane is a producer minting
``results/audit/product/CYCLE_<run>_GATE.json`` for its own run: the file then
sits in the auditor's namespace with a producer commit behind it, the workflow's
``Persist team snapshot`` (``if: always()``) publishes it even after the scope
guard has rejected it, and the next promote would launder it onto the accepted
branch.  Two runs in this chain (52592697409 -> 52590052521) died exactly that
way, and the retirement only exists as prose unless something re-derives it.

This is that re-derivation.  It is read-only: it verifies the retirement
manifest against git history, inventories what is left in the auditor namespace
and who minted it, and records whether THIS run minted a gate or a report.  It
never writes under ``results/audit/**`` or ``reports/audit/**`` and never
labels a run accepted or rejected.

Usage
-----
    python3 product/gate_provenance.py --run-id 52596765504 \\
        --out results/product/gate_provenance/CYCLE_52596765504.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import resume_chain_diagnosis as rcd      # noqa: E402
from product import state_contract as sc               # noqa: E402

SCHEMA = "product-gate-provenance/1"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_retirement(run_id: str) -> dict[str, Any]:
    """Re-derive the retirement: bytes in the incident stream == bytes git has."""
    manifest_path = (REPO_ROOT / "results" / "product" / "incidents"
                     / f"CYCLE_{run_id}_self_minted_retirement.json")
    out: dict[str, Any] = {
        "manifest": str(manifest_path.relative_to(REPO_ROOT)),
        "manifest_present": manifest_path.is_file(),
        "entries": [],
    }
    if not manifest_path.is_file():
        out["problem"] = "manifest_missing"
        return out
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest.get("entries") or []:
        original = str(entry.get("original_path") or "")
        retired = REPO_ROOT / str(entry.get("retired_path") or "")
        record: dict[str, Any] = {
            "original_path": original,
            "retired_path": entry.get("retired_path"),
            "original_absent_from_worktree": not (REPO_ROOT / original).exists(),
            "retired_present": retired.is_file(),
        }
        if retired.is_file():
            record["retired_sha256"] = _sha256(retired)
            record["matches_manifest_sha256"] = (
                record["retired_sha256"] == entry.get("retired_sha256"))
        added = rcd._adding_commit(original)
        record["added_by_producer_snapshot"] = added
        if added and retired.is_file():
            # The strongest form of the claim: the retired copy is byte-equal
            # to the bytes the producer snapshot committed, recovered from git
            # history.  The original path being gone therefore loses nothing.
            shown = subprocess.run(
                ["git", "show", f"{added['sha']}:{original}"],
                cwd=str(REPO_ROOT), capture_output=True, check=False)
            record["recovered_from_git_byte_identical"] = (
                shown.returncode == 0
                and shown.stdout == retired.read_bytes())
        out["entries"].append(record)
    out["all_retired"] = all(
        e.get("original_absent_from_worktree") and e.get("retired_present")
        and e.get("recovered_from_git_byte_identical") is not False
        for e in out["entries"])
    return out


def verify(run_id: str) -> dict[str, Any]:
    inventory = rcd.audit_namespace_inventory()
    retirement = verify_retirement(run_id)
    gate_rel = f"results/audit/product/CYCLE_{run_id}_GATE.json"
    report_rel = f"reports/audit/product/CYCLE_{run_id}.md"

    minted_here: list[dict[str, Any]] = []
    for prefix in rcd.AUDIT_PREFIXES:
        root = REPO_ROOT / prefix
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            rel = str(path.relative_to(REPO_ROOT))
            added = rcd._adding_commit(rel)
            if added and str(run_id) in added["subject"]:
                minted_here.append({"path": rel, "adding_commit": added})

    state = json.loads((REPO_ROOT / "state" / "product.json").read_text("utf-8"))
    pointer = sc.accepted_pointer_evidence(state, REPO_ROOT)
    return {
        "schema": SCHEMA,
        "run_id": str(run_id),
        "lane": "product",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "this_run_minted_gate": (REPO_ROOT / gate_rel).exists(),
        "this_run_minted_report": (REPO_ROOT / report_rel).exists(),
        "producer_minted_paths_naming_this_run": minted_here,
        "audit_namespace": {
            "files_total": inventory["files_total"],
            "producer_minted_total": inventory["producer_minted_total"],
            "producer_minted_unadjudicated_chain": inventory[
                "producer_minted_unadjudicated_chain"],
            "producer_minted_accepted_baseline_count": len(
                inventory["producer_minted_accepted_baseline"]),
            "producer_minted_accepted_baseline": inventory[
                "producer_minted_accepted_baseline"],
            "rule": inventory["rule"],
        },
        "retirement": retirement,
        "accepted_pointer": pointer,
        "posture": {k: state.get(k) for k in (
            "continue_recommended", "human_gate_ready", "machine_gate_ready",
            "packet_admitted", "ready_for_owner_session",
            "direction_version")},
        "claim_ceiling": (
            "Reported-only provenance of who wrote the auditor's namespace "
            "and whether a producer-minted file was retired byte-exactly. It "
            "writes no gate, scores no frozen bar, and labels no run accepted "
            "or rejected; the historical accepted-baseline files are disclosed "
            "evidence and are never removed."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    record = verify(args.run_id)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    problems = []
    if record["this_run_minted_gate"] or record["this_run_minted_report"]:
        problems.append("this_run_minted_into_auditor_namespace")
    if record["producer_minted_paths_naming_this_run"]:
        problems.append("producer_minted_paths_naming_this_run")
    if record["audit_namespace"]["producer_minted_unadjudicated_chain"]:
        problems.append("unadjudicated_producer_minted_file_present")
    if not record["retirement"].get("all_retired"):
        problems.append("retirement_not_verified")
    print(json.dumps({
        "out": str(out),
        "problems": problems,
        "producer_minted_unadjudicated_chain": record["audit_namespace"][
            "producer_minted_unadjudicated_chain"],
        "retirement_all_verified": record["retirement"].get("all_retired"),
    }, indent=2))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
