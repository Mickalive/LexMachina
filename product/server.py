"""LEXMachina product server — minimal threaded HTTP server for the query-map MVP.

Serves:
- /api/query/start -> initial bundle (map-ready, no answer yet)
- /api/query/enrich -> enrich bundle with answer, counter-authority, adversarial pass
- /api/query/map -> return the map bundle
- /api/query/answer -> return the sourced answer
- / -> serve the index page
- /query -> serve the query page

The server boots in query mode without the 174k corpus (<3s startup target,
QUERY_MAP_MVP 9A).  Legacy artifacts are lazy/optional fallback only.
"""

from __future__ import annotations

import json
import os
import sys
import time
import hashlib
import threading
import json
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs
from typing import Dict, Optional, Any, List

# Ensure product package is importable from both launch styles:
#   python3 product/server.py <port>   (sys.path[0] == product/)
#   python3 -m product.server           (sys.path[0] == repository root)
#
# The PRODUCT directory is required because query/pipeline.py resolves
# against it.  This mirrors query_app.py exactly.
_REPO_ROOT = Path(__file__).resolve().parent.parent
_PRODUCT_ROOT = Path(__file__).resolve().parent
for _import_root in (_PRODUCT_ROOT, _REPO_ROOT):
    if str(_import_root) not in sys.path:
        sys.path.insert(0, str(_import_root))

import logging

from product.query.bundle import build_bundle, validate_bundle, annotate_content_state, bundle_summary
from product.query.pipeline import run_query_initial, rerank_product_bundle
from product.qmap import build_map, color_for, cluster_summary, find_citations
from product.answer import build_answer, counter_authority_pass

logger = logging.getLogger("lexmachina.server")

# Global state
_server_start_time = time.time()
_cache: Dict[str, dict] = {}  # query -> bundle cache
_cache_lock = threading.Lock()
_MAX_CACHE_SIZE = 50


class RateLimiter:
    """Simple in-memory rate limiter per client IP."""

    def __init__(self, max_requests: int = 100, window_sec: int = 60):
        self.max_requests = max_requests
        self.window_sec = window_sec
        self.store: Dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def allow(self, client_ip: str) -> bool:
        with self.lock:
            now = time.time()
            bucket = self.store.setdefault(client_ip, [])
            # Remove timestamps outside the window
            while bucket and now - bucket[0] > self.window_sec:
                bucket.pop(0)
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True


rate_limiter = RateLimiter()


def _bundle_json(bundle: dict) -> str:
    """Serialize a bundle to JSON, stripping internal fields for the API."""
    # Create a clean copy for serialization
    out = {
        "query": bundle.get("query", ""),
        "answer": bundle.get("answer", {}),
        "decisions": bundle.get("decisions", []),
        "clusters": bundle.get("clusters", []),
        "relations": bundle.get("relations", []),
        "provenance": bundle.get("provenance", {}),
    }
    return json.dumps(out, ensure_ascii=False, indent=2)


def _extract_decision_text(d: dict) -> str:
    """Extract the best available text from a decision dict."""
    for field in ("full_text", "regeste", "snippet", "title"):
        val = d.get(field)
        if val:
            return str(val)
    return ""


def _run_query_endpoint(query: str, top_n: int = 150, mode: str = "live") -> dict:
    """Run the initial query pipeline and return a map-ready bundle."""
    start = time.time()
    bundle = run_query_initial(query, top_n=top_n, mode=mode)
    annotate_content_state(bundle)
    # Cache the initial bundle for this query
    with _cache_lock:
        if len(_cache) >= _MAX_CACHE_SIZE:
            _cache.clear()
        _cache[query] = bundle
    logger.info(f"Initial query '{query}' in {time.time()-start:.3f}s, {len(bundle.get('decisions',[]))} decisions")
    return bundle


def _enrich_query_endpoint(bundle: dict, mode: str = "live", evidence_count: int = 12, max_cites: int = 8) -> dict:
    """Enrich the bundle with answer, counter-authority, and adversarial pass."""
    start = time.time()

    # Generate sourced answer
    ranked = sorted(bundle.get("decisions", []), key=lambda d: d.get("rank", 10**9))
    answer = build_answer(bundle.get("query", ""), ranked, max_cites=max_cites)

    # Counter-authority pass
    texts = {d["decision_id"]: _extract_decision_text(d) for d in ranked}
    hits, counter_info = counter_authority_pass(bundle.get("query", ""), ranked, texts)

    # Update decisions with counter status
    for d in ranked:
        hit = next((h for h in hits if h["decision_id"] == d["decision_id"]), None)
        if hit:
            d["counter_status"] = hit["counter_status"]
            d["counter_evidence"] = hit.get("counter_evidence", "")
            d["counter_markers"] = hit.get("counter_markers", [])
            d["counter_evidence_verified"] = hit.get("counter_evidence_verified", False)
        elif d["decision_id"] in answer.get("cited_decision_ids", []):
            d["counter_status"] = "cited"
            d["counter_evidence_verified"] = False
        else:
            d["counter_status"] = "none"
            d["counter_evidence_verified"] = False

    answer["counter_info"] = counter_info

    # Adversarial retrieval pass (independent counter-authority search)
    # In the MVP this runs after the answer exists
    from product.query.pipeline import adversarial_retrieval_pass
    try:
        bundle = adversarial_retrieval_pass(
            bundle,
            retrieval_mode=mode,
            max_new=20,
            hydrate_top=12,
        )
    except Exception as e:
        logger.warning(f"Adversarial retrieval pass failed: {e}")

    # Update answer with counter authority mentions
    # Mention material counter-authorities in the answer prose
    counter_rows = [h for h in hits if h["counter_status"] != "none"]
    if counter_rows:
        answer["material_counter_authorities"] = [
            {
                "decision_id": h["decision_id"],
                "counter_status": h["counter_status"],
                "evidence": h["counter_evidence"],
                "markers": h["counter_markers"],
            }
            for h in counter_rows[:3]  # top 3
        ]
    else:
        answer["material_counter_authorities"] = []

    bundle["answer"] = answer

    logger.info(f"Query enrichment in {time.time()-start:.3f}s, {len(counter_rows)} counter rows")
    return bundle


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    """Threading HTTP server with daemon threads."""
    daemon_threads = True
    allow_reuse_address = True


class SimpleHandler(BaseHTTPRequestHandler):
    """Request handler for the LexMachina product server."""

    def log_message(self, format, *args):
        logger.info(f"HTTP {args[0]}" if args else format % args)

    def do_GET(self):
        parsed = urlparse(self.path)

        # Health check
        if parsed.path == "/health":
            self._send_json(200, {"status": "ok", "mode": "query"})
            return

        # Root -> index page
        if parsed.path == "/" or parsed.path == "/index":
            self._serve_file("product/static/index.html")
            return

        # Query page
        if parsed.path == "/query" or parsed.path == "/query.html":
            self._serve_file("product/static/query.html")
            return

        # API endpoints
        if parsed.path == "/api/query/start":
            self._handle_start(parsed)
            return

        if parsed.path == "/api/query/enrich":
            self._handle_enrich(parsed)
            return

        if parsed.path == "/api/query/map":
            self._handle_map(parsed)
            return

        if parsed.path == "/api/query/answer":
            self._handle_answer(parsed)
            return

        # favicon
        if parsed.path in ("/favicon.ico", "/static/"):
            self._serve_file("product/static/index.html")
            return

        self._send_json(404, {"error": "not_found", "path": self.path})

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/query/start":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length) if content_length else b"{}"
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                data = {}
            self._handle_start_post(data)
            return

        self._send_json(404, {"error": "not_found", "path": self.path})

    def _send_json(self, status: int, body: dict) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).encode("utf-8"))

    def _serve_file(self, path: str) -> None:
        try:
            full_path = Path(__file__).resolve().parent / path
            if full_path.is_file():
                with open(full_path, "r") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(content.encode("utf-8"))
            else:
                self._send_json(404, {"error": "file_not_found", "path": path})
        except Exception as e:
            self._send_json(500, {"error": str(e)})

    def _handle_start(self, parsed: urlparse) -> None:
        """Handle /api/query/start GET query."""
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()
        top_n = int(params.get("n", ["150"])[0])

        if not query:
            self._send_json(400, {"error": "missing_query"})
            return

        # Rate limit
        client_ip = self.client_address[0] if self.client_address else "unknown"
        if not rate_limiter.allow(client_ip):
            self._send_json(429, {"error": "rate_limited"})
            return

        bundle = _run_query_endpoint(query, top_n=top_n, mode="live")
        self._send_json(200, _bundle_json(bundle))

    def _handle_start_post(self, data: dict) -> None:
        """Handle /api/query/start POST."""
        query = data.get("query", "").strip()
        top_n = data.get("top_n", 150)

        if not query:
            self._send_json(400, {"error": "missing_query"})
            return

        bundle = _run_query_endpoint(query, top_n=top_n, mode="live")
        self._send_json(200, _bundle_json(bundle))

    def _handle_enrich(self, parsed: urlparse) -> None:
        """Handle /api/query/enrich endpoint."""
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()

        if not query:
            self._send_json(400, {"error": "missing_query"})
            return

        # Get the cached bundle for this query
        with _cache_lock:
            bundle = _cache.get(query)
            if bundle is None:
                self._send_json(404, {"error": "bundle_not_cached"})
                return

        mode = params.get("mode", ["live"])[0]
        evidence_count = int(params.get("evidence_count", ["12"])[0])
        max_cites = int(params.get("max_cites", ["8"])[0])

        enriched = _enrich_query_endpoint(bundle, mode=mode, evidence_count=evidence_count, max_cites=max_cites)
        self._send_json(200, _bundle_json(enriched))

    def _handle_map(self, parsed: urlparse) -> None:
        """Handle /api/query/map endpoint."""
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()

        if not query:
            self._send_json(400, {"error": "missing_query"})
            return

        with _cache_lock:
            bundle = _cache.get(query)
            if bundle is None:
                self._send_json(404, {"error": "bundle_not_cached"})
                return

        map_data = build_map(bundle)
        self._send_json(200, {"map": map_data, "summary": bundle_summary(bundle)})

    def _handle_answer(self, parsed: urlparse) -> None:
        """Handle /api/query/answer endpoint."""
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()

        if not query:
            self._send_json(400, {"error": "missing_query"})
            return

        with _cache_lock:
            bundle = _cache.get(query)
            if bundle is None:
                self._send_json(404, {"error": "bundle_not_cached"})
                return

        answer = bundle.get("answer", {})
        self._send_json(200, answer)


def run_server(port: int = 8080, host: str = "127.0.0.1") -> None:
    """Start the product server."""
    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, SimpleHandler)
    logger.info(f"LexMachina product server starting on {host}:{port}")
    logger.info(f"Server start time: {time.time() - _server_start_time:.3f}s")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()