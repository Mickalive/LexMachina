#!/usr/bin/env python3
"""Audit a committed OpenCaseLaw cache delta for encoding and replay provenance.

    python3 product/query_cache_delta_audit.py \\
        --commit 365fd9ee --run-id 52698206210 \\
        --out results/product/query_cache_delta_audit/CYCLE_52698206210_snapshot365fd9ee.json

Why this exists
---------------
``product/query_cache_integrity.py`` checks that every cache envelope is
structurally valid JSON on the canonical host with a matching content key.
Those checks cannot see a *semantically wrong request*: snapshot 52695506124
committed 16 structurally valid 200-response envelopes, but 15 of them carry
double-encoded Latin-1/UTF-8 mojibake in ``params.query`` (``KÃ¼ndigung...``
or lowercased ``kã¼ndigung...``) instead of the canonical query
``Kündigung Mietvertrag Mietrecht``.

A structurally valid cache delta is not necessarily usable retrieval evidence.
Two independent questions must be answered from the committed bytes:

1. **Encoding.** Does each search query round-trip as UTF-8, or is it
   mojibake?  A mojibake query is recovered by ``latin-1 encode -> utf-8
   decode`` when it was produced that way; the recovered text is recorded,
   never used to rewrite the snapshot.
2. **Provenance.** Does the delta actually supply the cache entries that the
   canonical offline query replay reads?  Snapshot 52695506124's 16 entries
   are never read by the canonical query (its clean key uses limit=50 while
   the replay plan reads other limits and query variants), so any replay on
   this tree relies on older committed cache entries.  Without this check a
   replay summary would over-attribute those bodies to the interrupted run.

The tool reads envelopes from the **git commit blob** (not the ambient
working tree), runs the canonical offline pipeline under the product's
non-loopback socket guard with a ``FileCache.get`` spy to record the exact
cache keys it reads, and reports read coverage against the delta keys.  It
never writes cache entries, never calls the network, never edits snapshot
bytes, mints no gate, and labels no run accepted or rejected.

Reuse
-----
* :func:`product.query_cache_integrity.validate_envelope_doc` supplies the
  structural envelope findings;
* :mod:`product.query.pipeline` and the accepted ``ocl_adapter`` cache are
  executed unchanged (the spy only observes ``get``/``set`` calls);
* :func:`product.server_slice.install_loopback_guard` arms the same
  non-loopback socket trap used by :mod:`product.live_cache_replay`.

Usage
-----
    python3 product/query_cache_delta_audit.py --commit <sha> --out <file>

    # fast structural/encoding-only audit (no pipeline probe):
    python3 product/query_cache_delta_audit.py --commit <sha> --skip-probe

    # exit non-zero unless the delta is clean and self-sufficient:
    python3 product/query_cache_delta_audit.py --commit <sha> --strict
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
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from product import query_cache_integrity as qci  # noqa: E402

SCHEMA = "product-query-cache-delta-audit/1"
DEFAULT_QUERY = "Kündigung Mietvertrag Mietrecht"
DEFAULT_TOP_N = 150
DEFAULT_EVIDENCE = 12
CACHE_PREFIX = "results/product/query_cache/"
CLAIM_CEILING = (
    "COMMITTED-CACHE DELTA AUDIT ONLY. It checks structural validity, query "
    "encoding and whether the canonical offline pipeline actually reads the "
    "delta's keys; it is not a fresh-network retrieval, not an audit gate, "
    "and not an acceptance or rejection of any run. The canonical probe runs "
    "offline under a non-loopback trap and never rewrites cache entries."
)


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(REPO_ROOT),
                          capture_output=True, check=False)


def _git_text(*args: str) -> subprocess.CompletedProcess:
    proc = _git(*args)
    return subprocess.CompletedProcess(
        proc.args, proc.returncode,
        proc.stdout.decode("utf-8", "replace"),
        proc.stderr.decode("utf-8", "replace"),
    )


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso(ts: Any) -> str | None:
    if not isinstance(ts, (int, float)):
        return None
    return datetime.fromtimestamp(float(ts), timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


# A Latin-1-decoded UTF-8 pair is a lead byte in the C2/C3/E2/E3 range followed
# by a continuation character; the lowercase mojibake variant ("ã¼" from
# lowercasing "KÃ¼ndigung") has its own lead byte.  A token containing such a
# pair is a mojibake span even when the rest of the query carries legitimate
# non-ASCII text (the appended clean German counter markers do).
MOJIBAKE_PAIR_RE = re.compile(
    r"[\u00c2\u00c3\u00e3\u00e2][\u0080-\u00bf]|â€")
MOJIBAKE_TOKEN_RE = re.compile(
    r"\S*(?:[\u00c2\u00c3\u00e3\u00e2][\u0080-\u00bf]|â€)\S*")
_LOWER_TO_TITLE_MOJIBAKE = str.maketrans({
    "\u00e3": "\u00c3",  # ã -> Ã (lowercased "Ã¼")
    "\u00e2": "\u00c2",  # â -> Â
})


def _decode_pass(text: str) -> str:
    current = text
    for _ in range(3):
        try:
            repaired = current.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if repaired == current:
            break
        current = repaired
    return current


def _repair_token(token: str) -> str | None:
    for candidate in (token, token.translate(_LOWER_TO_TITLE_MOJIBAKE)):
        repaired = _decode_pass(candidate)
        if repaired != candidate and not MOJIBAKE_PAIR_RE.search(repaired):
            return repaired
    return None


def repair_mojibake(text: str) -> str | None:
    """Recover text mis-decoded as Latin-1 from UTF-8 bytes, if that applies.

    Works per mojibake token so a query that mixes a mojibake base query with
    clean non-ASCII counter markers (e.g. ``Einschränkung``) is still
    recovered.  Returns ``None`` when no token is recoverable.  This is a
    detector, not a sanitizer: callers must not silently rewrite committed
    cache bytes with it.
    """
    if not isinstance(text, str) or not text or not MOJIBAKE_PAIR_RE.search(
            text):
        return None
    parts: list[str] = []
    last = 0
    repaired_count = 0
    for match in MOJIBAKE_TOKEN_RE.finditer(text):
        repaired = _repair_token(match.group(0))
        if repaired is None:
            continue
        parts.append(text[last:match.start()])
        parts.append(repaired)
        last = match.end()
        repaired_count += 1
    if repaired_count == 0:
        return None
    parts.append(text[last:])
    return "".join(parts)


def classify_query(query: Any) -> dict[str, Any]:
    """Classify a cache ``params.query`` value as clean, mojibake or absent."""
    if query is None:
        return {"status": "no_query"}
    if not isinstance(query, str):
        return {"status": "non_string", "type": type(query).__name__,
                "value": repr(query)}
    markers = sorted(set(MOJIBAKE_PAIR_RE.findall(query)))
    repaired = repair_mojibake(query)
    if markers or repaired is not None:
        out: dict[str, Any] = {
            "status": "mojibake",
            "encoding": "utf8_bytes_mis_decoded_as_latin1",
            "markers": markers,
            "repairable": repaired is not None,
            "repaired_query": repaired,
        }
        return out
    return {"status": "clean"}


def _body(doc: dict) -> Any:
    raw = doc.get("body")
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except ValueError:
            return None
    return raw


def _read_commit_blob(commit: str, path: str) -> bytes:
    proc = subprocess.run(
        ["git", "show", f"{commit}:{path}"], cwd=str(REPO_ROOT),
        capture_output=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"cannot read {path} at {commit}: "
            f"{proc.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return proc.stdout


def _describe_entry(commit: str, path: str, git_status: str) -> dict[str, Any]:
    blob = _read_commit_blob(commit, path)
    sha256 = hashlib.sha256(blob).hexdigest()
    stem = Path(path).stem
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return {
            "cache_file": path,
            "git_status": git_status,
            "sha256": sha256,
            "readable_json": False,
            "error": f"{type(exc).__name__}: {exc}",
            "structural_findings": [{"code": "unreadable_or_invalid_json",
                                      "detail": str(exc)}],
            "query_encoding": {"status": "unreadable"},
        }
    findings = qci.validate_envelope_doc(doc, stem)
    params = doc.get("params") if isinstance(doc, dict) else {}
    if not isinstance(params, dict):
        params = {}
    body = _body(doc if isinstance(doc, dict) else {})
    entry: dict[str, Any] = {
        "cache_file": path,
        "git_status": git_status,
        "sha256": sha256,
        "readable_json": True,
        "key": doc.get("key"),
        "key_matches_filename": doc.get("key") == stem,
        "request_path": doc.get("path"),
        "params": params,
        "query": params.get("query"),
        "query_encoding": classify_query(params.get("query")),
        "http_status": doc.get("status"),
        "cache_version": doc.get("cache_version"),
        "url": doc.get("url"),
        "fetched_at": doc.get("fetched_at"),
        "fetched_at_iso": _iso(doc.get("fetched_at")),
        "structural_findings": findings,
    }
    if isinstance(body, dict) and "results" in body:
        entry["body_kind"] = "search"
        entry["result_total"] = body.get("total")
        entry["result_returned"] = body.get("returned")
        entry["n_results"] = len(body.get("results") or [])
    elif isinstance(body, dict) and "decision_id" in body:
        entry["body_kind"] = "citation"
        entry["decision_id"] = body.get("decision_id")
        entry["n_outgoing"] = len(body.get("outgoing") or [])
        entry["n_incoming"] = len(body.get("incoming") or [])
    else:
        entry["body_kind"] = "other"
    return entry


def load_commit_delta(commit: str, predecessor: str = "") -> dict[str, Any]:
    """Read the changed file list and cache envelopes from committed blobs.

    Raises ``RuntimeError`` when the commit (or predecessor) cannot be
    resolved or git cannot diff them, so a wrong revision fails closed instead
    of reporting an empty "clean" delta.
    """
    resolved = _git_text("rev-parse", "--verify", "--quiet",
                         f"{commit}^{{commit}}")
    if resolved.returncode != 0 or not resolved.stdout.strip():
        raise RuntimeError(f"cannot resolve commit {commit!r}")
    full_commit = resolved.stdout.strip()
    if predecessor:
        pred_probe = _git_text("rev-parse", "--verify", "--quiet",
                               f"{predecessor}^{{commit}}")
        if pred_probe.returncode != 0 or not pred_probe.stdout.strip():
            raise RuntimeError(f"cannot resolve predecessor {predecessor!r}")
        full_pred = pred_probe.stdout.strip()
        diff = _git_text("diff", "--name-status", full_pred, full_commit)
    else:
        parents = _git_text("rev-list", "--parents", "-n", "1",
                            full_commit).stdout.split()
        full_pred = parents[1] if len(parents) > 1 else None
        if full_pred is None:
            diff = _git_text("show", "--format=", "--name-status",
                             "--root", full_commit)
        else:
            diff = _git_text("diff", "--name-status", full_pred, full_commit)
    if diff.returncode != 0:
        raise RuntimeError(
            f"git diff failed for {full_commit}: "
            f"{(diff.stderr or '').strip()[:200]}")
    changed: list[dict[str, str]] = []
    for line in diff.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("R") and len(parts) >= 3:
            status = status[0]
            path = parts[2]
        elif len(parts) >= 2:
            path = parts[1]
        else:
            continue
        changed.append({"status": status, "path": path})
    cache_changed = [row for row in changed
                     if row["path"].startswith(CACHE_PREFIX)]
    entries: list[dict[str, Any]] = []
    deleted: list[str] = []
    for row in sorted(cache_changed, key=lambda r: r["path"]):
        if row["status"] == "D":
            deleted.append(row["path"])
            continue
        entries.append(_describe_entry(full_commit, row["path"],
                                       row["status"]))
    subject = _git_text("show", "-s", "--format=%s", full_commit).stdout.strip()
    authored = _git_text("show", "-s", "--format=%aI", full_commit).stdout.strip()
    return {
        "commit": full_commit,
        "predecessor": full_pred,
        "commit_subject": subject,
        "commit_created_at": authored or None,
        "changed_files_total": len(changed),
        "changed_paths_outside_cache": sorted(
            row["path"] for row in changed
            if not row["path"].startswith(CACHE_PREFIX)),
        "cache_entry_count": len(entries),
        "cache_deleted": deleted,
        "entries": entries,
    }


def summarize_coverage(read_keys: list[str] | set[str],
                       delta_keys: list[str] | set[str]) -> dict[str, Any]:
    """Compare the cache keys read by a probe with the delta's keys."""
    unique_reads = sorted(set(str(k) for k in read_keys))
    supplied = set(str(k) for k in delta_keys)
    from_delta = [k for k in unique_reads if k in supplied]
    prior = [k for k in unique_reads if k not in supplied]
    never_read = sorted(supplied - set(unique_reads))
    return {
        "n_unique_read_keys": len(unique_reads),
        "n_delta_keys": len(supplied),
        "n_read_keys_supplied_by_delta": len(from_delta),
        "n_read_keys_from_prior_cache": len(prior),
        "fraction_read_keys_supplied_by_delta": (
            round(len(from_delta) / len(unique_reads), 6)
            if unique_reads else None),
        "all_read_keys_supplied_by_delta": (
            bool(unique_reads) and not prior),
        "read_keys_supplied_by_delta": from_delta,
        "delta_keys_never_read_by_probe": never_read,
        "delta_keys_never_read_count": len(never_read),
    }


def probe_canonical_replay(query: str, top_n: int, evidence_count: int,
                           delta_keys: list[str] | set[str]) -> dict[str, Any]:
    """Run the canonical offline pipeline and observe which cache keys it reads.

    No network call: the product loopback guard is armed before the pipeline
    imports and FileCache.set is spied to prove zero cache writes.  The probe
    records only cache-key attribution and bundle shape; it is not a fresh
    retrieval and does not write a bundle file.
    """
    from product import server_slice
    from product.query.pipeline import enrich_query_bundle, run_query_initial
    from product.query.bundle import validate_bundle
    from ocl_adapter.cache import FileCache

    orig_get = FileCache.get
    orig_set = FileCache.set
    reads: list[tuple[str, bool]] = []
    writes: list[str] = []

    def spy_get(self, key):  # type: ignore[no-untyped-def]
        entry = orig_get(self, key)
        reads.append((str(key), entry is not None))
        return entry

    def spy_set(self, key, entry):  # type: ignore[no-untyped-def]
        writes.append(str(key))
        return orig_set(self, key, entry)

    restore = server_slice.install_loopback_guard()
    trap_probe = None
    try:
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                sock.connect(("192.0.2.1", 80))  # TEST-NET-1, never reached
                trap_probe = "CONNECTED - the trap is NOT armed"
            except AssertionError:
                trap_probe = "blocked before any packet left the machine"
            finally:
                sock.close()
        except Exception as exc:  # pragma: no cover - defensive
            trap_probe = f"{type(exc).__name__}: {exc}"
        FileCache.get = spy_get  # type: ignore[method-assign]
        FileCache.set = spy_set  # type: ignore[method-assign]
        initial = run_query_initial(query, top_n=top_n,
                                    retrieval_mode="offline")
        bundle = enrich_query_bundle(
            initial, retrieval_mode="offline",
            evidence_count=evidence_count, fixture_generation=True)
    finally:
        FileCache.get = orig_get  # type: ignore[method-assign]
        FileCache.set = orig_set  # type: ignore[method-assign]
        restore()

    read_keys = [key for key, _ in reads]
    coverage = summarize_coverage(read_keys, delta_keys)
    hit_calls = sum(1 for _, ok in reads if ok)
    miss_calls = len(reads) - hit_calls
    unique_hits = {key for key, ok in reads if ok}
    unique_misses = {key for key, ok in reads if not ok}
    rows = bundle.get("decisions") or []
    clusters = bundle.get("clusters") or []
    answer = bundle.get("answer") or {}
    span = (bundle.get("provenance") or {}).get(
        "counter_evidence_span") or {}
    return {
        "query": query,
        "top_n": top_n,
        "evidence_count": evidence_count,
        "retrieval_mode_requested": "offline",
        "network_guard": {
            "trap_probe": trap_probe,
            "non_loopback_trap_armed": (
                trap_probe == "blocked before any packet left the machine"),
            "cache_writes_observed": len(writes),
        },
        "cache_reads": {
            "get_calls": len(reads),
            "hits": hit_calls,
            "misses": miss_calls,
            "unique_keys_read": coverage["n_unique_read_keys"],
            "unique_hit_keys": len(unique_hits),
            "unique_miss_keys": len(unique_misses),
            "unique_miss_keys_sample": sorted(unique_misses)[:10],
            "note": (
                "raw FileCache.get calls include repeated reads and optional "
                "lookups; misses degrade offline and never hit the network"),
        },
        "delta_coverage": coverage,
        "bundle_shape": {
            "validate_errors": validate_bundle(bundle),
            "n_decisions": len(rows),
            "n_clusters": len(clusters),
            "rows_with_xy": sum(
                1 for r in rows
                if r.get("x") is not None and r.get("y") is not None),
            "rows_with_source_link": sum(
                1 for r in rows
                if r.get("canonical_url") or r.get("source_url")),
            "answer_status": answer.get("status"),
            "n_cited_decision_ids": len(
                answer.get("cited_decision_ids") or []),
            "counter_span_applied": span.get("applied"),
            "counter_n_verified": span.get("n_verified"),
            "counter_n_verified_defective": span.get(
                "n_verified_defective"),
        },
    }


def assess_delta(structural_ok: bool, mojibake_count: int,
                 probe: dict[str, Any] | None) -> dict[str, Any]:
    """Turn the measured facts into explicit, non-verdict findings."""
    encoding_clean = mojibake_count == 0
    if probe is None:
        coverage = None
        self_sufficient = None
        usable = None
    else:
        coverage = probe["delta_coverage"]
        self_sufficient = bool(coverage["all_read_keys_supplied_by_delta"])
        usable = bool(structural_ok and encoding_clean and self_sufficient)
    if not structural_ok:
        finding = ("committed cache delta contains structurally invalid "
                   "envelope(s)")
    elif mojibake_count > 0:
        finding = (
            f"{mojibake_count} cache entr(y/ies) carry mojibake query params "
            "and are not valid canonical-query retrieval evidence")
        if probe is not None and not self_sufficient:
            finding += (
                "; the canonical offline probe reads 0 bytes from this delta "
                "and depends on prior committed cache entries"
                if coverage["n_read_keys_supplied_by_delta"] == 0 else
                "; the canonical offline probe depends partly on prior "
                "committed cache entries")
    elif probe is not None and not self_sufficient:
        finding = ("delta is encoding-clean but does not supply all cache "
                   "reads of the canonical offline probe")
    else:
        finding = ("committed cache delta is structurally valid, "
                   "encoding-clean and supplies every canonical probe read"
                   if probe is not None else
                   "committed cache delta is structurally valid and "
                   "encoding-clean (probe skipped)")
    return {
        "structural_envelopes": "PASS" if structural_ok else "FAIL",
        "query_encoding": ("CLEAN" if encoding_clean
                           else "DEFECTIVE_MOJIBAKE"),
        "mojibake_entries": mojibake_count,
        "probe_executed": probe is not None,
        "canonical_probe_self_sufficient": self_sufficient,
        "usable_as_canonical_live_replay_source": usable,
        "finding": finding,
    }


def audit_commit(commit: str, predecessor: str = "", *,
                 query: str = DEFAULT_QUERY,
                 top_n: int = DEFAULT_TOP_N,
                 evidence_count: int = DEFAULT_EVIDENCE,
                 probe: bool = True,
                 run_id: str = "") -> dict[str, Any]:
    delta = load_commit_delta(commit, predecessor)
    entries = delta["entries"]
    by_status: dict[str, int] = {}
    by_endpoint: dict[str, int] = {}
    by_encoding: dict[str, int] = {}
    by_body_kind: dict[str, int] = {}
    mojibake_entries: list[dict[str, Any]] = []
    clean_search_entries: list[dict[str, Any]] = []
    structural_defects: list[dict[str, Any]] = []
    fetched_ats: list[float] = []
    for entry in entries:
        by_status[entry["git_status"]] = by_status.get(
            entry["git_status"], 0) + 1
        endpoint = str(entry.get("request_path") or "?")
        by_endpoint[endpoint] = by_endpoint.get(endpoint, 0) + 1
        enc_status = (entry.get("query_encoding") or {}).get(
            "status", "unknown")
        by_encoding[enc_status] = by_encoding.get(enc_status, 0) + 1
        kind = entry.get("body_kind", "other")
        by_body_kind[kind] = by_body_kind.get(kind, 0) + 1
        if entry.get("structural_findings"):
            structural_defects.append({
                "cache_file": entry["cache_file"],
                "findings": entry["structural_findings"],
            })
        if enc_status == "mojibake":
            mojibake_entries.append({
                "cache_file": entry["cache_file"],
                "request_path": entry.get("request_path"),
                "query": entry.get("query"),
                "repaired_query": entry["query_encoding"].get(
                    "repaired_query"),
                "limit": (entry.get("params") or {}).get("limit"),
                "language": (entry.get("params") or {}).get("language"),
                "fetched_at_iso": entry.get("fetched_at_iso"),
            })
        elif enc_status == "clean":
            clean_search_entries.append({
                "cache_file": entry["cache_file"],
                "git_status": entry["git_status"],
                "request_path": entry.get("request_path"),
                "query": entry.get("query"),
                "limit": (entry.get("params") or {}).get("limit"),
                "language": (entry.get("params") or {}).get("language"),
                "fetched_at_iso": entry.get("fetched_at_iso"),
                "result_total": entry.get("result_total"),
                "result_returned": entry.get("result_returned"),
            })
        if isinstance(entry.get("fetched_at"), (int, float)):
            fetched_ats.append(float(entry["fetched_at"]))
    delta_keys = sorted({str(e["key"]) for e in entries
                         if isinstance(e.get("key"), str) and e["key"]})
    structural_ok = bool(entries) and not structural_defects and not (
        delta.get("cache_deleted"))
    probe_result = (
        probe_canonical_replay(query, top_n, evidence_count, delta_keys)
        if probe else None)
    assessment = assess_delta(structural_ok, len(mojibake_entries),
                              probe_result)
    return {
        "schema": SCHEMA,
        "generated_at": _now(),
        "run_id": str(run_id) if run_id else None,
        "commit": delta["commit"],
        "predecessor": delta["predecessor"],
        "commit_subject": delta["commit_subject"],
        "commit_created_at": delta["commit_created_at"],
        "changed_files_total": delta["changed_files_total"],
        "changed_paths_outside_cache": delta["changed_paths_outside_cache"],
        "cache_delta": {
            "n_entries": len(entries),
            "n_deleted": len(delta["cache_deleted"]),
            "deleted_cache_files": delta["cache_deleted"],
            "by_git_status": dict(sorted(by_status.items())),
            "by_endpoint": dict(sorted(by_endpoint.items())),
            "by_body_kind": dict(sorted(by_body_kind.items())),
            "by_query_encoding": dict(sorted(by_encoding.items())),
            "n_distinct_queries": len({
                str(e.get("query")) for e in entries
                if e.get("query") is not None}),
            "fetched_at_min_iso": (
                _iso(min(fetched_ats)) if fetched_ats else None),
            "fetched_at_max_iso": (
                _iso(max(fetched_ats)) if fetched_ats else None),
            "all_http_200": all(
                str(e.get("http_status")) == "200" for e in entries),
            "structural_defects": structural_defects,
            "structural_verdict": ("PASS" if structural_ok else "FAIL"),
            "delta_keys": delta_keys,
            "mojibake_entries": mojibake_entries,
            "clean_query_entries": clean_search_entries,
            "entries": entries,
        },
        "canonical_probe": probe_result,
        "assessment": assessment,
        "claim_ceiling": CLAIM_CEILING,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--commit", required=True)
    ap.add_argument("--predecessor", default="",
                    help="explicit baseline commit (default: commit's parent)")
    ap.add_argument("--run-id", default="",
                    help="resuming/auditing run id recorded in the artifact")
    ap.add_argument("--query", default=DEFAULT_QUERY)
    ap.add_argument("--top-n", type=int, default=DEFAULT_TOP_N)
    ap.add_argument("--evidence", type=int, default=DEFAULT_EVIDENCE)
    ap.add_argument("--skip-probe", action="store_true",
                    help="skip the canonical offline pipeline probe")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 unless the delta is usable as canonical "
                         "live replay source")
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    try:
        record = audit_commit(
            args.commit, args.predecessor, query=args.query,
            top_n=args.top_n, evidence_count=args.evidence,
            probe=not args.skip_probe, run_id=args.run_id)
    except RuntimeError as exc:
        print(f"query_cache_delta_audit: {exc}", file=sys.stderr)
        return 2
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True)
            + "\n", encoding="utf-8")
    summary = {
        "schema": record["schema"],
        "commit": record["commit"],
        "cache_entries": record["cache_delta"]["n_entries"],
        "by_query_encoding": record["cache_delta"]["by_query_encoding"],
        "structural_verdict": record["cache_delta"]["structural_verdict"],
        "assessment": record["assessment"],
    }
    if record["canonical_probe"]:
        summary["canonical_probe_coverage"] = (
            record["canonical_probe"]["delta_coverage"])
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if args.out:
        print(f"wrote {args.out}")
    if args.strict and not record["assessment"][
            "usable_as_canonical_live_replay_source"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
