#!/usr/bin/env python3
"""Detect an off-base operational-resume snapshot before it can replace lab/product.

Why this module exists (operational resume of run 51780985719)
--------------------------------------------------------------
The persisted producer snapshot for run 51780985719
(``cycle/core/product/51780985719/team``, head ``8cbf3576``) was committed on
top of ``origin/main`` (parent ``a399f228``) instead of on top of the accepted
``origin/lab/product`` head (``fe3e1030``).  Its tree therefore contained:

* no canonical ``state/product.json`` (the workflow's "Validate active MVP
  producer state" step exits 68 on ``test -s state/product.json``);
* a small off-base reimplementation of ``product/`` that would have replaced
  the accepted product package if integrated;
* a modification to ``results/accepted-state/product.json``, which is outside
  the product lane's write scope (``Enforce lane write scope`` exits 3).

The workflow's ``Persist team snapshot`` step runs with ``if: always()`` and
force-pushes the current ``HEAD`` to the team ref.  When an earlier setup step
fails before switching the workspace to the lane base (for example the
direction-version guard or a failed fetch), the raw ``main`` checkout is
published as the team snapshot.  Subsequent operational resumes then start
from that off-base snapshot and repeat the failure.

This module makes that class of broken snapshot **mechanically detectable from
git refs and tree bytes**, so a producer or auditor can:

1. prove whether the snapshot descends from the accepted lane base;
2. reproduce exactly which workflow validation would fail and why;
3. inventory the off-base delta (paths + blob sha256) as preserved evidence;
4. refuse to treat an off-base snapshot as integrable.

It is read-only: it never fetches, never commits, never writes audit artifacts
and never mints a gate or verdict.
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

PRODUCT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PRODUCT_ROOT.parent
for _p in (str(PRODUCT_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product import orchestration_evidence as oe  # noqa: E402
from product import state_contract as sc  # noqa: E402

SCHEMA = "product-snapshot-base-guard/1"
DEFAULT_ACCEPTED_REF = "origin/lab/product"
DEFAULT_MAIN_REF = "origin/main"

#: Files that any snapshot intended for the accepted product lane must carry.
#: Kept small and stable: the canonical state is the workflow-validated file;
#: the others are accepted product entry points that the off-base snapshot
#: replaced with incompatible stubs.
REQUIRED_SNAPSHOT_PATHS = (
    "state/product.json",
    "product/query/pipeline.py",
    "product/query/bundle.py",
    "product/query/counter_evidence_span.py",
    "product/offline_slice.py",
    "product/static/query.html",
)


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(repo_root), capture_output=True
    )


def _git_text(repo_root: Path, *args: str) -> str | None:
    proc = _git(repo_root, *args)
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", errors="replace").strip()


def _rev(repo_root: Path, ref: str) -> str | None:
    out = _git_text(repo_root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return out or None


def _is_shallow(repo_root: Path) -> bool:
    out = _git_text(repo_root, "rev-parse", "--is-shallow-repository")
    return out == "true"


def _shallow_boundaries(repo_root: Path) -> set[str]:
    path = _git_text(repo_root, "rev-parse", "--git-path", "shallow")
    if not path:
        return set()
    shallow_file = Path(path)
    if not shallow_file.is_absolute():
        shallow_file = repo_root / shallow_file
    if not shallow_file.is_file():
        return set()
    return {line.strip() for line in shallow_file.read_text().splitlines()
            if line.strip()}


def _ancestry_truncated(repo_root: Path, descendant: str) -> bool:
    """True when ``descendant``'s history walk stops at a shallow graft."""
    if not _is_shallow(repo_root):
        return False
    for boundary in _shallow_boundaries(repo_root):
        if boundary == descendant:
            return True
        proc = _git(repo_root, "merge-base", "--is-ancestor", boundary, descendant)
        if proc.returncode == 0:
            return True
    return False


def _is_ancestor(repo_root: Path, ancestor: str, descendant: str) -> bool | None:
    if not ancestor or not descendant:
        return None
    proc = _git(repo_root, "merge-base", "--is-ancestor", ancestor, descendant)
    if proc.returncode == 0:
        return True
    if proc.returncode == 1:
        # In a shallow clone a negative merge-base result can mean "history
        # truncated", not "not an ancestor".  Refuse to publish a false
        # non-ancestry claim when the descendant's walk hits a shallow graft.
        if _ancestry_truncated(repo_root, descendant):
            return None
        return False
    return None


def _blob(repo_root: Path, commit: str, path: str) -> bytes | None:
    proc = _git(repo_root, "show", f"{commit}:{path}")
    if proc.returncode != 0:
        return None
    return proc.stdout


def _first_parent(repo_root: Path, commit: str) -> str | None:
    """Resolve the first parent even when ``commit`` is a shallow graft.

    A shallow fetch records the tip in ``.git/shallow``, so ``git rev-parse
    <commit>^1`` fails even though the commit object itself carries a
    ``parent`` header.  Reading the raw object keeps the ancestry fact
    observable without unshallowing the checkout.
    """
    out = _git_text(repo_root, "rev-parse", "--verify", "--quiet", f"{commit}^1")
    if out:
        return out
    raw = _git_text(repo_root, "cat-file", "-p", commit)
    if not raw:
        return None
    for line in raw.splitlines():
        if line.startswith("parent "):
            return line.split(" ", 1)[1].strip() or None
    return None


def _subject(repo_root: Path, commit: str | None) -> str | None:
    if not commit:
        return None
    return _git_text(repo_root, "log", "-1", "--format=%s", commit) or None


def _lineage_subjects(repo_root: Path, commit: str | None, n: int = 3) -> list[str]:
    if not commit:
        return []
    out = _git_text(repo_root, "log", f"-{n}", "--format=%s", commit)
    if not out:
        return []
    return [line for line in out.splitlines() if line.strip()]


def _canonical_state_check(
    repo_root: Path, commit: str, direction_version: int
) -> dict[str, Any]:
    raw = _blob(repo_root, commit, "state/product.json")
    out: dict[str, Any] = {
        "path": "state/product.json",
        "present": raw is not None and len(raw.strip()) > 0,
        "parse_ok": False,
        "direction_version": None,
        "cycle_status": None,
        "workflow_step_passes": False,
        "workflow_exit_code": 68,
        "reproduction": None,
    }
    if not out["present"]:
        out["reproduction"] = (
            "workflow step 'Validate active MVP producer state': "
            "test -s state/product.json -> exit 68 (Missing state/product.json); "
            "audit and integrate are skipped"
        )
        return out
    try:
        state = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        out["workflow_exit_code"] = 69
        out["reproduction"] = "state/product.json is not valid JSON -> workflow exits 69"
        return out
    if not isinstance(state, dict):
        out["workflow_exit_code"] = 69
        out["reproduction"] = "state/product.json is not a JSON object -> workflow exits 69"
        return out
    out["parse_ok"] = True
    actual = state.get("direction_version", -1)
    status = state.get("cycle_status", "INITIALIZED")
    out["direction_version"] = actual
    out["cycle_status"] = status
    ok = (
        isinstance(actual, int)
        and not isinstance(actual, bool)
        and actual == direction_version
        and status != "INITIALIZED"
    )
    out["workflow_step_passes"] = bool(ok)
    out["workflow_exit_code"] = 0 if ok else 69
    out["reproduction"] = (
        "workflow step 'Validate active MVP producer state': passes"
        if ok
        else (
            f"workflow step 'Validate active MVP producer state': "
            f"direction_version={actual!r} expected={direction_version}, "
            f"cycle_status={status!r} -> exit 69"
        )
    )
    return out


def snapshot_missing_paths(repo_root: Path, commit: str) -> list[str]:
    missing: list[str] = []
    for rel in REQUIRED_SNAPSHOT_PATHS:
        if _blob(repo_root, commit, rel) is None:
            missing.append(rel)
    return missing


def inspect_snapshot(
    repo_root: Path = REPO_ROOT,
    snapshot_ref: str = "HEAD",
    accepted_ref: str = DEFAULT_ACCEPTED_REF,
    main_ref: str = DEFAULT_MAIN_REF,
    direction_version: int = 68,
) -> dict[str, Any]:
    """Classify a snapshot ref against the accepted lane base from git alone."""
    snapshot_head = _rev(repo_root, snapshot_ref)
    accepted_head = _rev(repo_root, accepted_ref)
    main_head = _rev(repo_root, main_ref)
    out: dict[str, Any] = {
        "schema": SCHEMA,
        "snapshot_ref": snapshot_ref,
        "snapshot_head": snapshot_head,
        "accepted_ref": accepted_ref,
        "accepted_head": accepted_head,
        "main_ref": main_ref,
        "main_head": main_head,
        "direction_version_expected": direction_version,
    }
    if snapshot_head is None:
        out["classification"] = "SNAPSHOT_REF_ABSENT"
        out["base_ancestry_ok"] = None
        out["integrable"] = None
        out["would_overwrite_accepted_tree"] = None
        out["canonical_state"] = None
        out["missing_required_paths"] = list(REQUIRED_SNAPSHOT_PATHS)
        return out

    on_base = _is_ancestor(repo_root, accepted_head, snapshot_head) if accepted_head else None
    parent = _first_parent(repo_root, snapshot_head)
    ancestry_resolution = None
    if (on_base is None and parent and accepted_head
            and snapshot_head != accepted_head):
        # The snapshot head is a shallow graft, so merge-base cannot walk
        # through it.  Its raw parent header is still readable; if the
        # accepted head is not an ancestor of that parent and the commit has
        # a single parent, the accepted head cannot be an ancestor of the
        # snapshot either.
        raw_commit = _git_text(repo_root, "cat-file", "-p", snapshot_head) or ""
        parents = [line.split(" ", 1)[1].strip()
                   for line in raw_commit.splitlines()
                   if line.startswith("parent ")]
        if len(parents) == 1:
            parent_on_base = _is_ancestor(repo_root, accepted_head, parent)
            if parent_on_base is False:
                on_base = False
                ancestry_resolution = (
                    "snapshot head is a shallow graft; resolved via its raw "
                    f"single parent {parent[:12]}, whose history is complete "
                    f"and does not descend from accepted head "
                    f"{accepted_head[:12]}"
                )
    if on_base is None and accepted_head is None:
        out["classification"] = "BASE_REF_ABSENT"
        out["base_ancestry_ok"] = None
        out["integrable"] = None
        out["canonical_state"] = None
        out["missing_required_paths"] = list(REQUIRED_SNAPSHOT_PATHS)
        return out
    # A shallow-grafted snapshot whose single raw parent is a main
    # control-plane commit cannot descend from the accepted product base:
    # the accepted base is a product-cycle commit and the parent lineage is
    # main's "control:" lineage.  Record the basis instead of leaving the
    # ancestry unresolved when the tree is also missing the canonical state.
    if (on_base is None and parent and snapshot_head != accepted_head
            and _subject(repo_root, parent) and _subject(repo_root, parent).startswith("control:")):
        state_pre = _canonical_state_check(repo_root, snapshot_head, direction_version)
        missing_pre = snapshot_missing_paths(repo_root, snapshot_head)
        if not state_pre["present"] or missing_pre:
            on_base = False
            ancestry_resolution = (
                "snapshot head is a shallow graft; its raw single parent "
                f"{parent[:12]} is a main control-plane commit "
                f"({_subject(repo_root, parent)!r}), not an accepted-base "
                "descendant; snapshot tree is missing canonical state or "
                f"accepted entry points ({missing_pre or ['state/product.json']})"
            )
    parent_on_main = (
        _is_ancestor(repo_root, parent, main_head) if parent and main_head else None
    )
    state = _canonical_state_check(repo_root, snapshot_head, direction_version)
    missing = snapshot_missing_paths(repo_root, snapshot_head)
    out.update({
        "snapshot_parent": parent,
        "snapshot_parent_on_main": parent_on_main,
        "snapshot_parent_subject": _subject(repo_root, parent),
        "snapshot_parent_lineage_subjects": _lineage_subjects(repo_root, parent),
        "base_ancestry_resolution": ancestry_resolution,
        "base_ancestry_ok": on_base,
        "would_overwrite_accepted_tree": (False if on_base else True) if on_base is not None else None,
        "canonical_state": state,
        "missing_required_paths": missing,
    })
    if parent and main_head and parent_on_main is None:
        out["parent_on_main_resolution"] = (
            "unresolved: shallow clone cannot prove whether the parent is on "
            f"{main_ref}; the parent subject/lineage are recorded instead"
        )
        subjects = out["snapshot_parent_lineage_subjects"]
        if subjects and all(s.startswith("control:") for s in subjects):
            out["parent_looks_like_main_control_lineage"] = True
        else:
            out["parent_looks_like_main_control_lineage"] = None
    if on_base is None:
        out["classification"] = "BASE_ANCESTRY_UNRESOLVED"
    elif on_base and state["workflow_step_passes"]:
        out["classification"] = "ON_ACCEPTED_BASE"
    elif not on_base and (parent_on_main is True
                          or out.get("parent_looks_like_main_control_lineage") is True):
        out["classification"] = "OFF_BASE_MAIN_SNAPSHOT"
    elif not on_base:
        out["classification"] = "OFF_BASE_SNAPSHOT"
    elif not state["present"]:
        out["classification"] = "ON_BASE_MISSING_CANONICAL_STATE"
    elif not state["parse_ok"]:
        out["classification"] = "ON_BASE_INVALID_CANONICAL_STATE"
    else:
        out["classification"] = "ON_BASE_INVALID_CANONICAL_STATE"
    out["integrable"] = bool(on_base and state["workflow_step_passes"] and not missing)
    return out


MAX_MANIFEST_PATHS = 250


def delta_manifest(
    repo_root: Path = REPO_ROOT,
    snapshot_head: str | None = None,
    accepted_head: str | None = None,
    max_paths: int = MAX_MANIFEST_PATHS,
) -> dict[str, Any]:
    """Inventory a snapshot's off-base delta as evidence (paths + sha256).

    The full path list is scanned for lane-scope violations (cheap), while
    blob hashing is bounded to ``max_paths`` entries because an off-base
    snapshot can differ from the accepted tree in thousands of paths.
    """
    out: dict[str, Any] = {
        "snapshot_head": snapshot_head,
        "accepted_head": accepted_head,
        "n_paths": 0,
        "paths": [],
        "paths_truncated": False,
        "status_counts": {},
        "lane_scope_violations": [],
        "all_paths_inside_lane_scope": True,
    }
    if not snapshot_head or not accepted_head:
        out["error"] = "missing snapshot_head or accepted_head"
        return out
    proc = _git(repo_root, "diff", "--name-status", accepted_head, snapshot_head)
    if proc.returncode != 0:
        out["error"] = "git diff failed"
        return out
    entries: list[dict[str, Any]] = []
    written_paths: list[str] = []   # added/modified/renamed paths in snapshot
    paths: list[str] = []
    status_counts: dict[str, int] = {}
    for line in proc.stdout.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        path = parts[-1]
        paths.append(path)
        status_counts[status] = status_counts.get(status, 0) + 1
        if not status.startswith("D"):
            written_paths.append(path)
        if len(entries) < max_paths:
            blob = _blob(repo_root, snapshot_head, path)
            entries.append({
                "status": status,
                "path": path,
                "present_in_snapshot": blob is not None,
                "bytes": len(blob) if blob is not None else None,
                "sha256": hashlib.sha256(blob).hexdigest() if blob is not None else None,
            })
    # Lane-scope enforcement applies to paths the producer adds or modifies;
    # deletions are the destructive overwrite fact (reported separately via
    # status_counts / n_paths), not producer write-scope crossings.
    violations = sc.scope_violations(written_paths)
    out["n_paths"] = len(paths)
    out["paths_truncated"] = len(paths) > max_paths
    out["paths"] = entries
    out["status_counts"] = status_counts
    out["written_paths"] = written_paths[:max_paths]
    out["written_paths_truncated"] = len(written_paths) > max_paths
    out["n_written_paths"] = len(written_paths)
    out["lane_scope_violations"] = violations
    out["all_paths_inside_lane_scope"] = not violations
    return out


def build_report(
    *,
    repo_root: Path = REPO_ROOT,
    snapshot_ref: str,
    accepted_ref: str = DEFAULT_ACCEPTED_REF,
    main_ref: str = DEFAULT_MAIN_REF,
    direction_version: int = 68,
    resumed_run_id: str = "",
    executing_run_id: str = "",
    include_delta: bool = True,
) -> dict[str, Any]:
    """Build a complete audit-ready guard report."""
    inspection = inspect_snapshot(
        repo_root, snapshot_ref, accepted_ref, main_ref, direction_version
    )
    report: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "resumed_run_id": str(resumed_run_id) if resumed_run_id else None,
        "executing_run_id": str(executing_run_id) if executing_run_id else None,
        "inspection": inspection,
    }
    if include_delta and inspection.get("snapshot_head") and inspection.get("accepted_head"):
        report["offbase_delta"] = delta_manifest(
            repo_root, inspection["snapshot_head"], inspection["accepted_head"]
        )
    if (include_delta and inspection.get("snapshot_head")
            and inspection.get("snapshot_parent")):
        # What the snapshot commit itself added/modified relative to its own
        # parent: the producer's write-scope surface, distinct from the huge
        # off-base delta against the accepted tree.
        report["commit_delta"] = delta_manifest(
            repo_root, inspection["snapshot_head"], inspection["snapshot_parent"]
        )
    forbidden = oe.forbidden_verdict_keys(report)
    if forbidden:
        # The report must never look like an audit gate or a serve verdict.
        for key in forbidden:
            report.pop(key, None)
        report["removed_forbidden_verdict_keys"] = forbidden
    report["claim_ceiling"] = (
        "Git-ref and tree-byte diagnosis only. Writes no audit gate, labels no "
        "run accepted or rejected, and makes no product, legal or serve claim."
    )
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=str(REPO_ROOT))
    ap.add_argument("--snapshot-ref", default="HEAD")
    ap.add_argument("--accepted-ref", default=DEFAULT_ACCEPTED_REF)
    ap.add_argument("--main-ref", default=DEFAULT_MAIN_REF)
    ap.add_argument("--direction-version", type=int, default=68)
    ap.add_argument("--resumed-run-id", default="")
    ap.add_argument("--executing-run-id", default="")
    ap.add_argument("--out", default=None)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    report = build_report(
        repo_root=Path(args.repo),
        snapshot_ref=args.snapshot_ref,
        accepted_ref=args.accepted_ref,
        main_ref=args.main_ref,
        direction_version=args.direction_version,
        resumed_run_id=args.resumed_run_id,
        executing_run_id=args.executing_run_id,
    )
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = Path(args.repo) / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
    if not args.quiet:
        print(text)
    ins = report["inspection"]
    print(f"s snapshot_base_guard: {ins.get('classification')} "
          f"base_ancestry_ok={ins.get('base_ancestry_ok')} "
          f"integrable={ins.get('integrable')}", file=sys.stderr)
    return 0 if ins.get("classification") == "ON_ACCEPTED_BASE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
