#!/usr/bin/env python3
"""Vendor the ACCEPTED Frontier component's own bytes so the lane's adoption
decision stays re-derivable after the workflow mount goes away.

Why this file exists
--------------------
``product/frontier_recall_adoption.py`` recorded ``DECLINE`` on the accepted
``frontier-query-concept-recall`` component while its workflow mount
(``/tmp/lex_accepted/frontier/<team>``) was populated.  The standing stop
contract (factory-wide requirements 13/15/22) then requires that team's
portfolio ``status`` move OFF ``RUN`` the moment its charter is accepted - and
the mount is populated **only** for teams whose portfolio status is ``RUN`` at
dispatch time (requirement 18).  Compliance with the stop contract therefore
removes the very bytes the lane's own ledger re-derives its decision from, and
``product/cycle_verify.py`` goes red on three handoff claims with no product
defect behind them.  Requirement 18 also states the durable half of the
contract: *accepted ``lab/frontier/<team>`` branches remain fetchable
regardless*.

This module copies that accepted branch's decision-relevant files into a
product-owned, sha256-manifested mirror.  Nothing is typed, nothing is
re-derived from prose:

* every file is read out of the accepted ref with ``git show``;
* every file's sha256 is written into ``MANIFEST.json`` beside its repo-
  relative path, together with the accepted ref name and resolved commit;
* ``inspect()`` re-hashes each mirrored file before it will read it, so a
  tampered or stale mirror fails CLOSED to ``DECISION_NOT_REACHABLE``, exactly
  as an absent mount does.

Scope
-----
Input-mirroring only: no decision, no number and no claim is produced here.
The decision still comes from ``frontier_recall_adoption.inspect()`` reading
the team's own contract bytes.

Usage
-----
    git fetch origin lab/frontier/frontier-query-concept-recall
    python3 product/vendor_frontier_accepted_source.py --run-id <id> --json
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

from product.frontier_recall_adoption import (  # noqa: E402
    CONTRACT_CHECK_REL, CONTRACT_REL, GATES_REL, HARNESS_REL, STATE_REL, TEAM,
)

SCHEMA = "product-frontier-accepted-source-vendor/1"

DEFAULT_REF = f"origin/lab/frontier/{TEAM}"

#: Where the mirror lives.  Product-owned, committed, and read by
#: ``frontier_recall_adoption.inspect()`` when the workflow mount is absent.
MIRROR = (REPO_ROOT / "results" / "product" / "frontier_verdicts"
          / "frontier_query_concept_recall_accepted_source")
MANIFEST = MIRROR / "MANIFEST.json"

#: The decision-relevant files of the accepted component: the three contract
#: artifacts, the team state, and every independent audit gate on the branch.
FIXED_FILES = (CONTRACT_REL, CONTRACT_CHECK_REL, HARNESS_REL, STATE_REL)


def _git(*args: str, timeout: int = 120) -> bytes:
    proc = subprocess.run(["git", "-C", str(REPO_ROOT), *args],
                          capture_output=True, timeout=timeout, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args[:2])} failed rc={proc.returncode}: "
            f"{proc.stderr.decode('utf-8', 'replace').strip()[:400]}")
    return proc.stdout


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def files_at_ref(ref: str) -> list[str]:
    """Every decision-relevant path the accepted branch actually carries."""
    listed = _git("ls-tree", "-r", "--name-only", ref).decode("utf-8").splitlines()
    gates = [p for p in listed if p.startswith(f"{GATES_REL}/")
             and p.endswith("_GATE.json")]
    wanted = [p for p in FIXED_FILES if p in listed]
    missing = [p for p in FIXED_FILES if p not in listed]
    if missing:
        raise RuntimeError(f"accepted ref {ref} is missing {missing}")
    return sorted(wanted + gates)


def build(ref: str = DEFAULT_REF, run_id: str = "MANUAL") -> dict[str, Any]:
    commit = _git("rev-parse", ref).decode("utf-8").strip()
    out: dict[str, Any] = {
        "schema": SCHEMA,
        "team_id": TEAM,
        "accepted_ref": ref,
        "accepted_commit": commit,
        "vendored_by_run": str(run_id),
        "files": {},
        "failures": [],
    }
    for rel in files_at_ref(ref):
        data = _git("show", f"{ref}:{rel}")
        dest = MIRROR / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        out["files"][rel] = {"sha256": _sha256(data), "bytes": len(data)}
    # Re-hash from disk: the manifest may only state what is really on disk.
    for rel, meta in list(out["files"].items()):
        on_disk = _sha256((MIRROR / rel).read_bytes())
        if on_disk != meta["sha256"]:
            out["failures"].append(f"re-hash mismatch after write: {rel}")
    out["n_files"] = len(out["files"])
    out["claim_ceiling"] = (
        "An input mirror of an ACCEPTED Frontier branch's own bytes, with "
        "per-file sha256 provenance. It is not a decision, not a measurement, "
        "not an adoption, and it asserts nothing about retrieval quality, any "
        "frozen bar or rubric, or human-gate readiness."
    )
    return out


def verify(mirror: Path = MIRROR) -> dict[str, Any]:
    """Re-hash the mirror against its own manifest.  Fail-closed, never raises."""
    res: dict[str, Any] = {"ok": False, "manifest": None, "failures": []}
    manifest = Path(mirror) / "MANIFEST.json"
    if not manifest.is_file():
        res["failures"].append("MANIFEST.json absent")
        return res
    try:
        man = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        res["failures"].append(f"manifest unreadable: {exc!r}")
        return res
    res["manifest"] = str(manifest)
    res["accepted_ref"] = man.get("accepted_ref")
    res["accepted_commit"] = man.get("accepted_commit")
    files = man.get("files") or {}
    if not files:
        res["failures"].append("manifest declares no files")
        return res
    for rel, meta in files.items():
        p = Path(mirror) / rel
        if not p.is_file():
            res["failures"].append(f"missing mirrored file: {rel}")
            continue
        if _sha256(p.read_bytes()) != meta.get("sha256"):
            res["failures"].append(f"sha256 mismatch: {rel}")
    res["n_files"] = len(files)
    res["ok"] = not res["failures"]
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ref", default=DEFAULT_REF)
    ap.add_argument("--run-id", default="MANUAL")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    res = verify() if args.verify_only else build(args.ref, args.run_id)
    if not args.verify_only and not res.get("failures"):
        (MIRROR / "MANIFEST.json").write_text(
            json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        res = verify()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":  # pragma: no cover - CLI
    raise SystemExit(main())
