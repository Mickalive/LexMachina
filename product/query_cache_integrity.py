#!/usr/bin/env python3
"""Structural integrity check for the product-owned OpenCaseLaw cache.

    python3 product/query_cache_integrity.py --commit 628247b6 \\
        --out results/product/query_cache_integrity/CYCLE_52686508363.json

Why this exists
---------------
``results/product/query_cache/**`` is the retrieval leg of the query-map
pipeline: every offline replay, fixture-mode slice and counter-authority pass
re-reads these envelopes instead of the network.  A snapshot that lands a
cache delta (runs 52677759625 and 52684120992 each did) is therefore only as
trustworthy as the envelopes it writes, and until now nothing pinned that
shape: a truncated body, a key that no longer matches its filename, a non-200
envelope or a foreign host would only surface as a mysterious replay miss.

The check is deliberately mechanical and network-free:

* every envelope parses as JSON and carries ``body``/``key``/``status``/
  ``cache_version``/``url``/``params``/``path``;
* ``key`` equals the filename stem (the content-addressed layout the
  Frontier adapter and the product cache share);
* ``status`` is 200 and ``cache_version`` is the shipped ``1``;
* ``url`` stays on the canonical host ``https://mcp.opencaselaw.ch/``.

``--commit`` narrows the walk to the cache files a named commit added or
modified (``git diff-tree``), which is how a resumed snapshot is checked
against exactly the bytes it persisted.  Exit code is 0 only for a clean
verdict, so it can gate a cycle.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_ROOT = REPO_ROOT / "results" / "product" / "query_cache"
SCHEMA = "product-query-cache-integrity/1"
CANONICAL_HOST = "https://mcp.opencaselaw.ch/"
REQUIRED_FIELDS = ("body", "key", "status", "cache_version", "url",
                   "params", "path")
MAX_ERROR_SAMPLES = 25


def validate_envelope_doc(doc: Any, stem: str) -> list[dict]:
    """Return one finding per structural defect in a parsed cache envelope.

    Factored out of :func:`validate_envelope` so an audit that reads an
    envelope from a git blob (rather than from the working tree) validates
    exactly the same fields with the same messages.
    """
    findings: list[dict] = []
    if not isinstance(doc, dict):
        return [{"code": "not_an_object", "detail": type(doc).__name__}]
    for field in REQUIRED_FIELDS:
        if field not in doc:
            findings.append({"code": "missing_field", "detail": field})
    if doc.get("key") != stem:
        findings.append({"code": "key_filename_mismatch",
                         "detail": {"key": doc.get("key"), "stem": stem}})
    if str(doc.get("status")) != "200":
        findings.append({"code": "non_200_status",
                         "detail": doc.get("status")})
    if doc.get("cache_version") != 1:
        findings.append({"code": "cache_version",
                         "detail": doc.get("cache_version")})
    url = str(doc.get("url") or "")
    if not url.startswith(CANONICAL_HOST):
        findings.append({"code": "non_canonical_host", "detail": url})
    body = doc.get("body")
    if not isinstance(body, str) or not body:
        findings.append({"code": "empty_body", "detail": type(body).__name__})
    elif not _parses(body):
        findings.append({"code": "body_not_json", "detail": body[:80]})
    return findings


def validate_envelope(path: Path) -> list[dict]:
    """Return one finding per structural defect in a single cache envelope."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [{"code": "unreadable_or_invalid_json", "detail": str(exc)}]
    return validate_envelope_doc(doc, path.stem)


def _display(path: Path) -> str:
    """Repo-relative when possible, absolute otherwise (out-of-tree probes)."""
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def _parses(raw: str) -> bool:
    try:
        json.loads(raw)
    except ValueError:
        return False
    return True


def cache_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.json") if p.is_file())


def commit_cache_files(commit: str) -> tuple[list[Path], list[str]]:
    """Cache files touched by ``commit``; the second element is git's error."""
    proc = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=False,
    )
    names = [n for n in proc.stdout.splitlines()
             if n.startswith("results/product/query_cache/")]
    files = [REPO_ROOT / n for n in names if (REPO_ROOT / n).is_file()]
    missing = [n for n in names if not (REPO_ROOT / n).is_file()]
    if proc.returncode != 0:
        missing.append(f"git diff-tree failed: {proc.stderr.strip()[:200]}")
    return files, missing


def inspect(paths: list[Path]) -> dict:
    errors: list[dict] = []
    by_path: dict[str, int] = {}
    queries: set[str] = set()
    fetches: list[float] = []
    for path in paths:
        findings = validate_envelope(path)
        for finding in findings:
            errors.append({"file": _display(path), **finding})
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        request_path = str(doc.get("path") or "?")
        by_path[request_path] = by_path.get(request_path, 0) + 1
        query = (doc.get("params") or {}).get("query")
        if query:
            queries.add(str(query))
        fetched = doc.get("fetched_at")
        if isinstance(fetched, (int, float)):
            fetches.append(float(fetched))
    iso = (lambda ts: datetime.fromtimestamp(ts, timezone.utc)
           .strftime("%Y-%m-%dT%H:%M:%SZ"))
    return {
        "n_files": len(paths),
        "n_errors": len(errors),
        "errors": errors[:MAX_ERROR_SAMPLES],
        "n_errors_truncated": max(0, len(errors) - MAX_ERROR_SAMPLES),
        "by_request_path": dict(sorted(by_path.items(),
                                       key=lambda kv: (-kv[1], kv[0]))[:20]),
        "n_distinct_queries": len(queries),
        "fetched_at_min_iso": iso(min(fetches)) if fetches else None,
        "fetched_at_max_iso": iso(max(fetches)) if fetches else None,
        "verdict": "PASS" if not errors else "FAIL",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--commit", default="",
                    help="restrict to the cache files this commit touched")
    ap.add_argument("--root", default=str(CACHE_ROOT))
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)

    root = Path(args.root)
    missing: list[str] = []
    if args.commit:
        paths, missing = commit_cache_files(args.commit)
        scope = {"kind": "commit", "commit": args.commit,
                 "n_cache_files_in_commit": len(paths)}
    else:
        paths = cache_files(root)
        scope = {"kind": "whole_cache", "root": str(root)}
    report = {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": scope,
        "missing_cache_files": missing,
        **inspect(paths),
    }
    if missing:
        report["verdict"] = "FAIL"
        report["n_errors"] = report["n_errors"] + len(missing)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n",
                       encoding="utf-8")
    print(json.dumps({k: report[k] for k in
                      ("schema", "scope", "n_files", "n_errors", "verdict",
                       "missing_cache_files")}, indent=1, ensure_ascii=False))
    if args.out:
        print(f"wrote {args.out}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
