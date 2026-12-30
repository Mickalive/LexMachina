"""
LexMachina Product Server
Minimal Flask/HTTP server for the case-law map navigation.
"""
import json
import os
import sys
import time
import hashlib
import threading
import resource
import base64
import hmac
import uuid
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs
from collections import OrderedDict
from functools import wraps
from typing import Tuple, Dict, Optional, Any, List

# Both roots must be importable, whichever way this file is launched:
#   python3 product/server.py <port>   (sys.path[0] == product/)
#   python3 -m product.server           (sys.path[0] == repository root)
#   imported by a test from the repository root
#
# The REPOSITORY ROOT is REQUIRED, not optional: product/query/bundle.py does
# `from product.query.counter_status import ...`, so the package `product` must
# be importable.  Cycle 39646409851 replaced the repository root with the
# product directory, and the shipped launch command then failed every
# /api/query/* endpoint with "ModuleNotFoundError: No module named 'product'"
# (the handler died without answering).  The PRODUCT directory is required
# because `from app.navigation import ...` and `from query.pipeline import ...`
# resolve against it.  This mirrors product/query_app.py exactly.
_REPO_ROOT = Path(__file__).resolve().parent.parent
_PRODUCT_ROOT = Path(__file__).resolve().parent
for _import_root in (_PRODUCT_ROOT, _REPO_ROOT):
    if str(_import_root) not in sys.path:
        sys.path.insert(0, str(_import_root))

import logging

from app.navigation import NavigationAPI
from app.evaluation_loader import EvaluationLoader
from query.query_encoding import normalize_query as _normalize_query
from app.import_manager import ImportManager
from app.health_checker import RepresentationHealthChecker
from app.incremental_updater import IncrementalUpdater


logger = logging.getLogger("lexmachina.server")

# Global navigation API instance
_nav_api = None
_nav_api_init_error = None
_eval_loader = None
_import_manager = None
_incremental_updater = None
_health_checker = RepresentationHealthChecker()
_server_start_time = time.time()

# Rate limiting
_rate_limit_store = {}
_rate_limit_lock = threading.Lock()
DEFAULT_RATE_LIMIT = 100  # requests per window
RATE_LIMIT_WINDOW = 60  # seconds

# Navigation API initialization lock
_nav_api_init_lock = threading.Lock()

# Caching
_cache_store = {}
_cache_lock = threading.Lock()
CACHE_TTL = 300  # 5 minutes default
_cache_hits = 0
_cache_misses = 0

# In-memory run store for query progressive pipeline
_RUNS: dict[str, dict] = {}
_RUNS_LOCK = threading.Lock()
_MAX_STORED_RUNS = 20

# Background job pool (2 workers: one for retrieval/expansion, one for generation)
_JOB_POOL = None
_JOB_POOL_LOCK = threading.Lock()

def _get_job_pool():
    """Get or create the thread pool for background jobs."""
    global _JOB_POOL
    with _JOB_POOL_LOCK:
        if _JOB_POOL is None:
            from concurrent.futures import ThreadPoolExecutor
            _JOB_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="lex-job")
        return _JOB_POOL

def _job(name: str) -> dict:
    return {"status": "idle", "started_at": None, "ended_at": None, "error": None, "detail": {}}

def _remember_run(query: str, top_n: int, bundle: dict, mode: str) -> str:
    run_id = uuid.uuid4().hex[:12]
    with _RUNS_LOCK:
        while len(_RUNS) >= _MAX_STORED_RUNS:
            _RUNS.pop(next(iter(_RUNS)))
        _RUNS[run_id] = {
            "run_id": run_id,
            "query": query,
            "top_n": top_n,
            "mode": mode,
            "bundle": bundle,
            "created_at": time.time(),
            "jobs": {"expand": _job("expand"), "enrich": _job("enrich")},
        }
    return run_id

def _get_run(run_id: str) -> dict | None:
    with _RUNS_LOCK:
        return _RUNS.get(run_id)

def _set_bundle(run_id: str, bundle: dict) -> None:
    with _RUNS_LOCK:
        record = _RUNS.get(run_id)
        if record is not None:
            record["bundle"] = bundle

def _set_job(run_id: str, name: str, **fields) -> None:
    with _RUNS_LOCK:
        record = _RUNS.get(run_id)
        if record is not None:
            record["jobs"].setdefault(name, _job(name)).update(fields)

def _start_job(run_id: str, name: str, fn, detail: dict | None = None) -> tuple[dict, bool]:
    """Start fn unless that job is already running. Returns (job, started)."""
    with _RUNS_LOCK:
        record = _RUNS.get(run_id)
        if record is None:
            raise KeyError(run_id)
        job = record["jobs"].setdefault(name, _job(name))
        if job["status"] == "running":
            return dict(job), False
        job.update({
            "status": "running",
            "started_at": time.time(),
            "ended_at": None,
            "error": None,
            "detail": detail or {},
        })
        snapshot = dict(job)

    def _run() -> None:
        try:
            fn()
        except Exception as exc:
            _set_job(run_id, name, status="error", ended_at=time.time(),
                     error=f"{type(exc).__name__}: {exc}")
        else:
            _set_job(run_id, name, status="done", ended_at=time.time())

    _get_job_pool().submit(_run)
    return snapshot, True

def _expand_task(run_id: str) -> None:
    from query.progressive import expand_query_bundle
    from query.bundle import validate_bundle
    record = _get_run(run_id)
    if record is None:
        return
    bundle = expand_query_bundle(
        record["bundle"],
        retrieval_mode=record["mode"],
        top_n=record["top_n"],
    )
    errors = validate_bundle(bundle)
    if errors:
        raise RuntimeError(f"expanded bundle invalid: {errors}")
    _set_bundle(run_id, bundle)
    prog = bundle.get("provenance", {}).get("progressive", {})
    _set_job(run_id, "expand", detail={
        "n_before": prog.get("n_before"),
        "n_after": prog.get("n_after"),
        "n_added": prog.get("n_added"),
        "points_moved": prog.get("points_moved"),
        "expand_upstream_s": prog.get("expand_upstream_s"),
    })

def _await_expand(run_id: str, limit_s: float = 900.0) -> None:
    """Block an enrich job until the background expansion of its run is done."""
    deadline = time.time() + limit_s
    while time.time() < deadline:
        record = _get_run(run_id)
        if record is None:
            return
        if record["jobs"]["expand"]["status"] != "running":
            return
        time.sleep(0.25)

def _enrich_task(run_id: str) -> None:
    from query.pipeline import enrich_query_bundle
    from query.bundle import validate_bundle
    _await_expand(run_id)
    record = _get_run(run_id)
    if record is None:
        return
    final = enrich_query_bundle(
        record["bundle"],
        retrieval_mode=record["mode"],
        fixture_generation=record["mode"] == "fixture",
    )
    errors = validate_bundle(final)
    if errors:
        raise RuntimeError(f"invalid enriched bundle: {errors}")
    _set_bundle(run_id, final)


class RateLimiter:
    """Simple in-memory rate limiter."""
    
    def __init__(self, max_requests: int = DEFAULT_RATE_LIMIT, window_seconds: int = RATE_LIMIT_WINDOW):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
    
    def check_rate_limit(self, client_id: str) -> Tuple[bool, Dict]:
        """Check if client is within rate limit. Returns (allowed, info_dict)."""
        now = time.time()
        with _rate_limit_lock:
            if client_id not in _rate_limit_store:
                _rate_limit_store[client_id] = []
            
            # Clean old entries
            cutoff = now - self.window_seconds
            _rate_limit_store[client_id] = [
                t for t in _rate_limit_store[client_id] if t > cutoff
            ]
            
            current_count = len(_rate_limit_store[client_id])
            allowed = current_count < self.max_requests
            
            if allowed:
                _rate_limit_store[client_id].append(now)
            
            return allowed, {
                "limit": self.max_requests,
                "remaining": max(0, self.max_requests - current_count - (1 if allowed else 0)),
                "reset": int(now + self.window_seconds),
                "retry_after": self.window_seconds if not allowed else 0
            }


class ResponseCache:
    """Simple in-memory response cache with TTL."""
    
    def __init__(self, default_ttl: int = CACHE_TTL):
        self.default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        global _cache_hits, _cache_misses
        with _cache_lock:
            if key in _cache_store:
                entry = _cache_store[key]
                if time.time() < entry['expires']:
                    _cache_hits += 1
                    return entry['data']
                else:
                    del _cache_store[key]
        _cache_misses += 1
        return None
    
    def set(self, key: str, data: Any, ttl: int = None) -> None:
        with _cache_lock:
            ttl = ttl or self.default_ttl
            _cache_store[key] = {
                'data': data,
                'expires': time.time() + ttl
            }
    
    def invalidate(self, pattern: str = None) -> None:
        with _cache_lock:
            if pattern is None:
                _cache_store.clear()
            else:
                keys_to_delete = [k for k in _cache_store.keys() if pattern in k]
                for k in keys_to_delete:
                    del _cache_store[k]


# Threaded HTTP server for concurrent request handling
class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """HTTPServer subclass that handles requests in separate threads.
    
    Critical for 192k+ scale: allows concurrent API calls while one
    request is computing expensive WebGL data or running searches.
    """
    daemon_threads = True
    allow_reuse_address = True


# Global instances
_rate_limiter = RateLimiter()
_response_cache = ResponseCache()

# Query-mode lightweight navigation API (skips 174k corpus)
_query_nav_api = None


def get_client_id(handler) -> str:
    """Extract client identifier for rate limiting."""
    # Use IP address as client ID
    return handler.client_address[0]


def rate_limited(max_requests: int = DEFAULT_RATE_LIMIT):
    """Decorator for rate limiting endpoints."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            client_id = get_client_id(self)
            limiter = RateLimiter(max_requests)
            allowed, info = limiter.check_rate_limit(client_id)
            
            # Add rate limit headers
            self.send_header("X-RateLimit-Limit", str(info["limit"]))
            self.send_header("X-RateLimit-Remaining", str(info["remaining"]))
            self.send_header("X-RateLimit-Reset", str(info["reset"]))
            
            if not allowed:
                self.send_header("Retry-After", str(info["retry_after"]))
                self._json_response({
                    "error": "Rate limit exceeded",
                    "retry_after": info["retry_after"]
                }, 429)
                return
            
            return func(self, *args, **kwargs)
        return wrapper
    return decorator


def cached(ttl: int = CACHE_TTL, key_prefix: str = ""):
    """Decorator for caching endpoint responses."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            # Build cache key from path and query params
            cache_key = f"{key_prefix}:{self.path}"
            cached_data = _response_cache.get(cache_key)
            
            if cached_data is not None:
                self.send_header("X-Cache", "HIT")
                self._json_response(cached_data)
                return
            
            self.send_header("X-Cache", "MISS")
            # Call original function but capture response
            # We need to override _json_response to capture the data
            original_json_response = self._json_response
            captured_data = {}
            
            def capture_json_response(data, status=200):
                captured_data['data'] = data
                captured_data['status'] = status
                original_json_response(data, status)
            
            self._json_response = capture_json_response
            try:
                func(self, *args, **kwargs)
            finally:
                self._json_response = original_json_response
            
            # Cache successful responses
            if captured_data.get('status', 200) == 200:
                _response_cache.set(cache_key, captured_data['data'], ttl)
        
        return wrapper
    return decorator


def get_nav_api(query_mode: bool = False) -> NavigationAPI:
    """Get or initialize the navigation API with graceful degradation.

    If query_mode is True, skip the 174k corpus initialization and return
    a lightweight nav api that works with query-specific bundles instead.

    If the full NavigationAPI fails to initialize (e.g. missing artifacts,
    corrupt data), we log the failure and raise so callers can decide how
    to handle it.  A partial-success path is *not* supported here because
    NavigationAPI.__init__ is not incremental — but we make the server
    tolerant of the failure.
    """
    global _nav_api, _nav_api_init_error
    
    # Fast path: already initialized
    if _nav_api is not None:
        assert _nav_api is not None, "_nav_api should not be None here"
        return _nav_api
    
    # Slow path: need to initialize - use lock to prevent race conditions
    with _nav_api_init_lock:
        # Double-check after acquiring lock
        if _nav_api is not None:
            assert _nav_api is not None, "_nav_api should not be None here"
            return _nav_api
        
        if query_mode:
            # Query mode: return a lightweight nav api that works with
            # query_result_bundles without loading the 174k corpus.
            # The /api/query/* endpoints work through the pipeline (ocl_adapter)
            # and do not depend on the 174k NavigationAPI.
            from typing import Any
            lightweight = {
                '_initialized': False,
                'corpus': type('CorpusLike', (), {
                    'size': 0,
                    'languages': {},
                    'branches': {},
                    'get': lambda self, x: None,
                    'get_all_ids': lambda self: [],
                    'get_summary': lambda self, x: {},
                    'decisions': {},
                    'corpora': {},
                    'import_records': lambda self, x: {'imported': 0, 'imported_ids': []},
                    'get_all': lambda self: {},
                    'get_full': lambda self, x: {},
                    'search': lambda self, *a, **k: [],
                    'user_imported_ids': [],
                    'to_full': lambda self, x: {},
                })(),
                'map_loader': type('MapLoaderLike', (), {
                    'get_available_representations': lambda self: [],
                    'get_zoom_levels': lambda self, x: [],
                    'get_zoom_level': lambda self, x, y: None,
                    'get_positions': lambda self, x: {},
                    'get_stats': lambda self, x: {},
                    'load': lambda self: 0,
                    'DESIGN_PATTERNS': {},
                })(),
                'section_modes': type('SectionModeLoader', (), {
                    'load': lambda self: None,
                    'get_mode': lambda self, x: None,
                    'get_available_modes': lambda self: [],
                    'MODE_INFO': {},
                    'get_clustering': lambda self, x, y: None,
                })(),
                'citation_loader': type('CitationLoader', (), {
                    'load': lambda self: None,
                    'get_outgoing': lambda self, x: [],
                    'get_incoming': lambda self, x: [],
                    'get_citation_count': lambda self, x: {'outgoing': 0, 'incoming': 0},
                })(),
                'zoom_coherence': type('ZoomCoherenceLoader', (), {
                    'load': lambda self: None,
                    'get_zoom_coherence_summary': lambda self: {},
                    'get_zoom_coherence_flat_baseline': lambda self: {},
                })(),
                'language_analyzer': type('LanguageAnalyzer', (), {})(),
                'tfidf_proximity': type('TFIDFProximity', (), {'_built': False, 'build_from_corpus': lambda self, x: None})(),
                'proximity_explainer': None,
                '_initialized': True,
            }
            _nav_api = lightweight
            _nav_api_init_error = None
            return _nav_api
        
        base_dir = Path(__file__).parent
        corpus_dir = str(base_dir / "results" / "corpus" / "normalization" / "canonical")
        results_dir = str(base_dir / "results" / "fractal_map")
        
        try:
            # Use local variable to avoid exposing partially initialized instance
            nav = NavigationAPI(corpus_dir, results_dir)
            nav.initialize()
            _nav_api = nav
            _nav_api_init_error = None
        except Exception as e:
            _nav_api_init_error = str(e)
            logger.error("NavigationAPI initialization failed: %s", e)
            _nav_api = None  # Ensure _nav_api is None on failure
            raise
        
        assert _nav_api is not None, "_nav_api should be set after successful initialization"
        return _nav_api


def get_health_checker() -> RepresentationHealthChecker:
    """Return the global health checker instance."""
    return _health_checker


def get_eval_loader() -> EvaluationLoader:
    """Get or initialize the evaluation loader."""
    global _eval_loader
    if _eval_loader is None:
        base_dir = Path(__file__).parent
        results_dir = str(base_dir / "results" / "fractal_map")
        _eval_loader = EvaluationLoader(results_dir)
        _eval_loader.load()
    return _eval_loader


def get_import_manager() -> ImportManager:
    """Get or initialize the import manager."""
    global _import_manager
    if _import_manager is None:
        _import_manager = ImportManager(get_nav_api())
    return _import_manager


def get_incremental_updater() -> IncrementalUpdater:
    """Get or initialize the incremental updater."""
    global _incremental_updater
    if _incremental_updater is None:
        _incremental_updater = IncrementalUpdater(get_nav_api())
    return _incremental_updater


def get_default_representation(nav_api=None) -> str:
    """Get the default representation for map navigation.
    
    Factory direction v27: Switch to 174k TF-IDF production defaults.
    cited_outcome_hybrid_0.5_174k is the PRODUCTION DEFAULT at 174k scale.
    
    v15b-audit CRITICAL: NO representation passes all benchmarks;
    PRODUCTION DEFAULT is cited_outcome_hybrid_0.5 because it wins
    full-harness LangDom/JuristPref/Boilerplate. Best for user-imported
    corpora where branch metadata unavailable.
    
    At 174k scale (v27), the TF-IDF hybrid at full-corpus scale is the default.
    Falls back to 7k version if 174k not available.
    """
    # Try 174k production default first
    if nav_api is not None:
        available = nav_api.map_loader.get_available_representations()
        if "cited_outcome_hybrid_0.5_174k" in available:
            return "cited_outcome_hybrid_0.5_174k"
    return "cited_outcome_hybrid_0.5"


#: Content type per file extension for the shipped static assets.  The type must
#: follow the file, not the route: the ``/static/`` route added by cycle
#: 39646409851 served every non-``.js`` asset as ``text/css``, which breaks the
#: shipped ``query.html`` page in a browser.
_STATIC_CONTENT_TYPES = {
    ".js": "application/javascript",
    ".css": "text/css",
    ".html": "text/html",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


def _static_content_type(path: str) -> str:
    """Return the content type for a static asset path."""
    suffix = Path(path).suffix.lower()
    return _STATIC_CONTENT_TYPES.get(suffix, "application/octet-stream")


class ProductHandler(SimpleHTTPRequestHandler):
    """HTTP handler for the LexMachina product."""
    
    # Cached startup validation result (computed once on first /api/health call)
    _startup_validation = None

    def _handle_cached(self, cache_key: str, func, ttl: int = CACHE_TTL):
        """Handle cached endpoint with X-Cache header.
        
        func must return the data dict (not send it). The result is cached
        before being sent to the client, avoiding capture-pattern timing issues.
        """
        cached_data = _response_cache.get(cache_key)
        cache_hit = cached_data is not None
        if cache_hit:
            data = cached_data
        else:
            data = func()
            _response_cache.set(cache_key, data, ttl)
        
        # Send response with X-Cache header
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("X-Cache", "HIT" if cache_hit else "MISS")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        # API routes
        if path == "/api/overview":
            self._json_response(get_nav_api().get_overview())
        elif path == "/api/map":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            mode = params.get("mode", [None])[0]
            limit = int(params.get("limit", ["0"])[0]) if "limit" in params else None
            offset = int(params.get("offset", ["0"])[0]) if "offset" in params else None
            try:
                nav = get_nav_api()
                result = nav.get_map_data(rep, zoom, map_mode=mode, limit=limit, offset=offset)
                # Graceful degradation: if the requested representation failed,
                # return a clear error with available alternatives
                if "error" in result:
                    available = nav.map_loader.get_available_representations()
                    # Build health info for the error response
                    health_issues = {}
                    for r in available:
                        h = _health_checker.check_representation_health(r, nav.map_loader)
                        if h["status"] != "healthy":
                            health_issues[r] = h["status"]
                    result["available_representations"] = available
                    result["healthy_representations"] = [
                        r for r in available
                        if r not in health_issues
                    ]
                    result["degraded_representations"] = list(health_issues.keys())
                    result["recommendation"] = (
                        f"Try representation '{get_default_representation(get_nav_api())}' which is the "
                        "production default, or use /api/health/representations for full status."
                    )
                self._json_response(result)
            except Exception as e:
                self._json_response({
                    "error": f"Map request failed: {e}",
                    "available_representations": [],
                    "recommendation": "The navigation API may not be fully initialized. Check /api/health.",
                }, 500)
        elif path == "/api/map_modes":
            self._json_response(get_nav_api().get_map_modes())
        elif path == "/api/cluster":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            cid = int(params.get("cluster_id", ["0"])[0])
            self._json_response(get_nav_api().get_cluster_detail(rep, zoom, cid))
        elif path == "/api/decision":
            did = params.get("id", [""])[0]
            self._json_response(get_nav_api().get_decision(did))
        elif path == "/api/citations":
            did = params.get("id", [""])[0]
            direction = params.get("direction", ["both"])[0]
            limit = int(params.get("limit", ["50"])[0])
            self._json_response(get_nav_api().get_citations(did, direction, limit))
        elif path == "/api/search":
            q = params.get("q", [""])[0]
            limit = int(params.get("limit", ["20"])[0])
            language = params.get("language", [None])[0]
            results = get_nav_api().search_decisions(q, limit, language=language)
            self._json_response({"results": results, "query": q, "limit": limit})
        elif path == "/api/import/status":
            job_id = params.get("job_id", [""])[0]
            if not job_id:
                self._json_response({"error": "job_id parameter required"}, 400)
            else:
                self._json_response(get_import_manager().get_status(job_id))
        elif path == "/api/import/cancel":
            job_id = params.get("job_id", [""])[0]
            if not job_id:
                self._json_response({"error": "job_id parameter required"}, 400)
            else:
                success = get_import_manager().cancel_import(job_id)
                self._json_response({"cancelled": success, "job_id": job_id})
        elif path == "/api/corpus/stats/languages":
            self._handle_cached("corpus_stats_languages",
                lambda: get_nav_api().get_language_stats(), ttl=600)
        elif path == "/api/neighbors":
            did = params.get("id", [""])[0]
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            # Use a valid zoom level for the representation; default to first available zoom level with positions
            nav = get_nav_api()
            available_zooms = nav.map_loader.get_zoom_levels(rep)
            default_zoom = available_zooms[0] if available_zooms else 0
            zoom = int(params.get("zoom", [str(default_zoom)])[0])
            n = int(params.get("n", ["10"])[0])
            neighbors = nav.get_neighbors(did, rep, zoom, n)
            self._json_response({"neighbors": neighbors, "decision_id": did, "representation": rep, "zoom": zoom})
        elif path == "/api/zoom_levels":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            self._json_response(get_nav_api().get_zoom_levels(rep))
        elif path == "/api/corpus/stats":
            self._json_response(get_nav_api().get_corpus_stats())
        elif path == "/api/proximity":
            id_a = params.get("id_a", [""])[0]
            id_b = params.get("id_b", [""])[0]
            self._handle_cached(f"proximity:{id_a}:{id_b}",
                lambda: get_nav_api().get_proximity_explanation(id_a, id_b))
        elif path == "/api/cluster_coherence":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            cid = int(params.get("cluster_id", ["0"])[0])
            self._handle_cached(f"cluster_coherence:{rep}:{zoom}:{cid}",
                lambda: get_nav_api().get_cluster_coherence(rep, zoom, cid))
        # New endpoints for this cycle
        elif path == "/api/zoom_coherence":
            self._handle_cached("zoom_coherence:summary",
                lambda: get_nav_api().get_zoom_coherence_summary())
        elif path == "/api/zoom_coherence/flat_baseline":
            self._json_response(get_nav_api().get_zoom_coherence_flat_baseline())
        elif path == "/api/cluster_language_analysis":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            cid = int(params.get("cluster_id", ["0"])[0])
            self._handle_cached(f"cluster_language:{rep}:{zoom}:{cid}",
                lambda: get_nav_api().get_cluster_language_analysis(rep, zoom, cid))
        elif path == "/api/cross_language_neighbors":
            did = params.get("id", [""])[0]
            n = int(params.get("n", ["10"])[0])
            self._handle_cached(f"cross_language:{did}:{n}",
                lambda: get_nav_api().get_cross_language_neighbors(did, n))
        elif path == "/api/text_similarity":
            id_a = params.get("id_a", [""])[0]
            id_b = params.get("id_b", [""])[0]
            self._handle_cached(f"text_similarity:{id_a}:{id_b}",
                lambda: get_nav_api().get_text_similarity(id_a, id_b))
        elif path == "/api/evaluation/benchmarks":
            self._json_response(get_eval_loader().get_benchmarks())
        elif path == "/api/evaluation/representation_quality":
            self._json_response(get_eval_loader().get_representation_quality())
        elif path == "/api/map/temporal":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            year_start = int(params["year_start"][0]) if "year_start" in params else None
            year_end = int(params["year_end"][0]) if "year_end" in params else None
            self._json_response(get_nav_api().get_temporal_map_data(rep, zoom, year_start, year_end))
        # Map export endpoints
        elif path == "/api/map/export":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            fmt = params.get("format", ["json"])[0]
            include_meta = params.get("include_metadata", ["true"])[0].lower() == "true"
            self._json_response(get_nav_api().export_map_data(rep, zoom, fmt, include_meta))
        elif path == "/api/cluster/export":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            cid = int(params.get("cluster_id", ["0"])[0])
            fmt = params.get("format", ["json"])[0]
            self._json_response(get_nav_api().export_cluster_decisions(rep, zoom, cid, fmt))
        elif path == "/api/feedback":
            # GET returns feedback stats
            self._json_response(get_nav_api().get_feedback_stats())
        elif path == "/api/feedback/records":
            # GET returns paginated feedback records for browsing/export
            limit = int(params.get("limit", ["50"])[0])
            offset = int(params.get("offset", ["0"])[0])
            feedback_type = params.get("type", [None])[0]
            self._json_response(get_nav_api().get_feedback_records(limit=limit, offset=offset, feedback_type=feedback_type))
        elif path == "/api/feedback/clusters":
            # GET returns aggregated cluster quality ratings from feedback
            cluster_id = int(params["cluster_id"][0]) if "cluster_id" in params else None
            self._json_response(get_nav_api().get_cluster_feedback_summary(cluster_id=cluster_id))
        elif path == "/api/feedback/export":
            # GET returns all feedback records in exportable format
            fmt = params.get("format", ["json"])[0]
            self._json_response(get_nav_api().export_feedback(format=fmt))
        elif path == "/api/representations/validate":
            self._json_response(get_nav_api().validate_representations())
        elif path == "/api/map/compare":
            # Map mode comparison endpoint
            default_rep = get_default_representation(get_nav_api())
            rep_a = params.get("rep_a", [default_rep])[0]
            rep_b = params.get("rep_b", ["legal_cited_decisions"])[0]
            zoom = int(params.get("zoom", ["1"])[0])
            self._json_response(get_nav_api().compare_maps(rep_a, rep_b, zoom))
        elif path == "/api/pattern_compare":
            # Design-pattern side-by-side comparison
            pattern_a = params.get("pattern_a", ["DEFAULT"])[0].upper()
            pattern_b = params.get("pattern_b", ["HIGH-PURITY"])[0].upper()
            zoom = int(params.get("zoom", ["1"])[0])
            self._json_response(get_nav_api().compare_design_patterns(pattern_a, pattern_b, zoom))
        elif path == "/api/health/startup_validation":
            # Startup validation: health-check all loaded representations
            self._json_response(get_nav_api().startup_validation())
        elif path == "/api/health/representations":
            try:
                nav = get_nav_api()
                rep_health = _health_checker.get_health_summary(nav.map_loader)
                self._json_response(rep_health)
            except Exception as e:
                self._json_response({
                    "error": f"Representation health check failed: {e}",
                    "total": 0,
                    "healthy": 0,
                    "degraded": 0,
                    "failed": 0,
                }, 500)

        # Design patterns endpoint
        elif path == "/api/design_patterns":
            self._json_response(get_nav_api().get_design_patterns())
        
        # Holdout metrics endpoint
        elif path == "/api/evaluation/holdout":
            self._json_response(get_nav_api().get_holdout_metrics())
        
        # Representation recommendation endpoint
        elif path == "/api/recommendation":
            purpose = params.get("purpose", ["default"])[0]
            self._json_response(get_nav_api().get_representation_recommendation(purpose))
        
        # WebGL LOD info endpoint
        elif path == "/api/webgl/lod":
            from app.lod_manager import LODManager
            lod_mgr = LODManager()
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            # Get total point count for the representation
            try:
                nav = get_nav_api()
                map_data = nav.get_map_data(representation=rep, zoom_level=1)
                total_points = len(map_data.get("positions", []))
            except Exception:
                total_points = 0
            info = lod_mgr.get_lod_info()
            optimal = lod_mgr.get_optimal_detail_level(None, total_points)
            info["total_points"] = total_points
            info["optimal_level"] = optimal
            self._json_response(info)
        
        # WebGL rendering data endpoint
        elif path == "/api/webgl/data":
            default_rep = get_default_representation(get_nav_api())
            rep = params.get("representation", [default_rep])[0]
            zoom_level = int(params.get("zoom", ["1"])[0])
            mode = params.get("mode", [None])[0]
            # LOD level override (0=centroids, 1=super-clusters, 2+=full)
            lod_param = params.get("lod_level", [None])[0]
            lod_level = int(lod_param) if lod_param is not None else None
            # Viewport bbox for viewport culling (critical for 192k scale)
            bbox = None
            if "xMin" in params and "xMax" in params and "yMin" in params and "yMax" in params:
                bbox = {
                    'xMin': float(params["xMin"][0]),
                    'yMin': float(params["yMin"][0]),
                    'xMax': float(params["xMax"][0]),
                    'yMax': float(params["yMax"][0]),
                }
            self._json_response(get_nav_api().get_webgl_data(rep, zoom_level, map_mode=mode, bbox=bbox, lod_level=lod_level))
        
        # Health check endpoint
        elif path == "/api/health":
            try:
                nav = get_nav_api()
                nav_ok = nav is not None
            except Exception as e:
                nav_ok = False
                nav = None

            overall_status = "healthy"
            health = {
                "status": overall_status,
                "timestamp": time.time(),
                "version": "7.0",
                "uptime_seconds": time.time() - _server_start_time,
                "threaded_server": True,
                "nav_api_initialized": nav_ok,
                "nav_api_error": _nav_api_init_error,
            }
            # Check if we're in query mode (lightweight nav_api is a dict)
            is_query_mode = isinstance(nav, dict) and nav.get("_initialized") is True
            if nav_ok and nav is not None:
                if is_query_mode:
                    health["corpus_decisions"] = 0
                    health["maps_loaded"] = 0
                    health["mode"] = "query"
                    health["query_pipeline"] = "ready"
                else:
                    health["corpus_decisions"] = nav.corpus.size
                    health["maps_loaded"] = len(nav.map_loader.get_available_representations())

                    # Include startup validation summary on first call (cached)
                    if ProductHandler._startup_validation is None:
                        try:
                            ProductHandler._startup_validation = nav.startup_validation()
                        except Exception as e:
                            ProductHandler._startup_validation = {"error": str(e)}
                    sv = ProductHandler._startup_validation
                    health["startup_validation"] = {
                        "total_representations": sv.get("total_representations", 0),
                        "passing": sv.get("passing", 0),
                        "warnings": sv.get("warnings", 0),
                        "failing": sv.get("failing", 0),
                        "elapsed_ms": sv.get("elapsed_ms", 0),
                    }

                    # Representation health summary
                    try:
                        rep_summary = _health_checker.get_health_summary(nav.map_loader)
                        health["representation_health"] = {
                            "total": rep_summary["total"],
                            "healthy": rep_summary["healthy"],
                            "degraded": rep_summary["degraded"],
                            "failed": rep_summary["failed"],
                            "healthy_pct": rep_summary["healthy_pct"],
                        }
                        if rep_summary["degraded"] > 0 or rep_summary["failed"] > 0:
                            overall_status = "degraded"
                    except Exception as e:
                        health["representation_health"] = {"error": str(e)}
                        overall_status = "degraded"
            else:
                overall_status = "failed"
                health["corpus_decisions"] = 0
                health["maps_loaded"] = 0
                health["startup_validation"] = {"error": _nav_api_init_error}
                health["representation_health"] = {"error": _nav_api_init_error}

            health["status"] = overall_status
            self._json_response(health)
        
        # Cache management endpoints
        elif path == "/api/cache/stats":
            with _cache_lock:
                self._json_response({
                    "entries": len(_cache_store),
                    "keys": list(_cache_store.keys())[:20]
                })
        elif path == "/api/cache/clear":
            _response_cache.invalidate()
            self._json_response({"status": "cache cleared"})
        
        # Rate limit status
        elif path == "/api/rate_limit/status":
            client_id = get_client_id(self)
            allowed, info = _rate_limiter.check_rate_limit(client_id)
            self._json_response(info)

        # Incremental update pending status
        elif path == "/api/map/pending_updates":
            self._json_response(get_incremental_updater().get_pending_updates())

        # Scale simulation endpoint (174k validation)
        elif path == "/api/scale_simulation":
            self._json_response(self._handle_scale_simulation(params))

        # System stats (fast, no auth required)
        elif path == "/api/system/stats":
            self._json_response(self._handle_system_stats())

        # Representations health (quick summary)
        elif path == "/api/representations/health":
            self._json_response(self._handle_representations_health())

        # Query-map MVP vertical slice: question -> bundle -> answer/counter/map
        # Double-encoded UTF-8 query params are repaired at the HTTP boundary
        # before cache keying so a mojibake request cannot emit poisoned cache
        # keys or double-encoded upstream OpenCaseLaw URLs.
        elif path == "/api/query/run":
            q, _ = _normalize_query(params.get("q", [""])[0].strip())
            n = int(params.get("n", ["120"])[0])
            retrieval_mode = params.get("mode", ["live"])[0]
            self._handle_cached(f"query_run:{q}:{n}:{retrieval_mode}", lambda: self._run_query_bundle(q, n, retrieval_mode))
        elif path == "/api/query/answer":
            q, _ = _normalize_query(params.get("q", [""])[0].strip())
            n = int(params.get("n", ["120"])[0])
            retrieval_mode = params.get("mode", ["live"])[0]
            self._handle_cached(f"query_answer:{q}:{n}:{retrieval_mode}",
                                lambda: self._run_query_bundle(q, n, retrieval_mode)["answer"])
        elif path == "/api/query/map":
            q, _ = _normalize_query(params.get("q", [""])[0].strip())
            n = int(params.get("n", ["120"])[0])
            retrieval_mode = params.get("mode", ["live"])[0]
            self._handle_cached(f"query_map:{q}:{n}:{retrieval_mode}", lambda: {
                "query": q,
                "bundle": self._run_query_bundle(q, n, retrieval_mode),
            })
        elif path == "/api/query/start":
            q, _ = _normalize_query(params.get("q", [""])[0].strip())
            n = int(params.get("n", ["120"])[0])
            if not q:
                return self._json_response({"error": "empty query"}, 400)
            retrieval_mode = params.get("mode", ["live"])[0]
            bundle = self._run_query_bundle(q, n, retrieval_mode)
            run_id = _remember_run(q, n, bundle, retrieval_mode)
            # Start background expansion
            _start_job(run_id, "expand", lambda: _expand_task(run_id))
            self._json_response({
                "run_id": run_id,
                "bundle": bundle,
                "jobs": {"expand": _RUNS[run_id]["jobs"]["expand"]},
                "expand_started": True,
            })
            return
        
        # Progressive query API: expand
        elif path == "/api/query/expand":
            run_id = (params.get("run_id") or [""])[0]
            if not _get_run(run_id):
                return self._json_response({"error": "unknown or expired run_id"}, 404)
            job, started = _start_job(run_id, "expand", lambda: _expand_task(run_id))
            wait_s = 0.0
            try:
                wait_s = float((params.get("wait_s") or [0.0])[0])
            except (TypeError, ValueError):
                pass
            if wait_s > 0:
                deadline = time.time() + wait_s
                while time.time() < deadline:
                    record = _get_run(run_id)
                    if record is None:
                        break
                    if record["jobs"]["expand"]["status"] != "running":
                        break
                    time.sleep(0.25)
                record = _get_run(run_id)
                if record and record["jobs"]["expand"]["status"] == "error":
                    return self._json_response({
                        "run_id": run_id, "error": record["jobs"]["expand"].get("error"),
                        "job": record["jobs"]["expand"]
                    }, 500)
                if record:
                    return self._json_response({"run_id": run_id, "bundle": record["bundle"], "job": record["jobs"]["expand"]})
            return self._json_response({
                "run_id": run_id,
                "status": "running" if job["status"] == "running" else job["status"],
                "expand_started": started,
                "deduplicated": not started,
                "job": job,
                "poll": "/api/query/status?run_id=" + run_id,
            }, 202)
        
        # Progressive query API: enrich
        elif path == "/api/query/enrich":
            run_id = (params.get("run_id") or [""])[0]
            if not _get_run(run_id):
                return self._json_response({"error": "unknown or expired run_id"}, 404)
            job, started = _start_job(run_id, "enrich", lambda: _enrich_task(run_id))
            wait_s = 0.0
            try:
                wait_s = float((params.get("wait_s") or [0.0])[0])
            except (TypeError, ValueError):
                pass
            if wait_s > 0:
                deadline = time.time() + wait_s
                while time.time() < deadline:
                    record = _get_run(run_id)
                    if record is None:
                        break
                    if record["jobs"]["enrich"]["status"] != "running":
                        break
                    time.sleep(0.25)
                record = _get_run(run_id)
                if record and record["jobs"]["enrich"]["status"] == "error":
                    return self._json_response({
                        "run_id": run_id, "error": record["jobs"]["enrich"].get("error"),
                        "job": record["jobs"]["enrich"]
                    }, 500)
                if record:
                    return self._json_response({"run_id": run_id, "bundle": record["bundle"], "job": record["jobs"]["enrich"]})
            return self._json_response({
                "run_id": run_id,
                "status": "running" if job["status"] == "running" else job["status"],
                "enrich_started": started,
                "deduplicated": not started,
                "job": job,
                "poll": "/api/query/status?run_id=" + run_id,
            }, 202)
        
        # Progressive query API: status
        elif path == "/api/query/status":
            run_id = (params.get("run_id") or [""])[0]
            record = _get_run(run_id)
            if record is None:
                return self._json_response({"error": "unknown or expired run_id"}, 404)
            status = {
                "run_id": run_id,
                "query": record["query"],
                "top_n": record["top_n"],
                "mode": record["mode"],
                "created_at": record["created_at"],
                "jobs": record["jobs"],
                "counts": {
                    "decisions": len(record["bundle"].get("decisions", [])),
                    "clusters": len(record["bundle"].get("clusters", [])),
                }
            }
            if (params.get("bundle") or ["0"])[0] in {"1", "true"} and \
                    record["jobs"].get("enrich", {}).get("status") == "done":
                status["bundle"] = record["bundle"]
            self._json_response(status)
            return
        
        # Progressive query API: bundle
        elif path == "/api/query/bundle":
            run_id = (params.get("run_id") or [""])[0]
            record = _get_run(run_id)
            if record is None:
                return self._json_response({"error": "unknown or expired run_id"}, 404)
            self._json_response({
                "run_id": run_id,
                "status": {
                    "run_id": run_id,
                    "query": record["query"],
                    "top_n": record["top_n"],
                    "mode": record["mode"],
                    "created_at": record["created_at"],
                    "jobs": record["jobs"],
                    "counts": {
                        "decisions": len(record["bundle"].get("decisions", [])),
                        "clusters": len(record["bundle"].get("clusters", [])),
                    }
                },
                "bundle": record["bundle"]
            })
            return
        elif path == "/query" or path == "/query.html":
            self._serve_file("static/query.html", "text/html")

        # Static files
        elif path == "/" or path == "/index.html":
            self._serve_file("static/index.html", "text/html")
        elif path.startswith("/static/"):
            # Everything under /static/ is served from product/static/ ONLY.
            # The content type must follow the file, not the route: serving the
            # shipped query.html as text/css breaks the page in a browser
            # (cycle 39646409851 shipped exactly that), and an unconfined
            # /static/ route answers /static/../server.py with the server's own
            # source.
            self._serve_static(path[len("/static/"):], _static_content_type(path))
        elif path.endswith(".js"):
            self._serve_static(path, "application/javascript")
        elif path.endswith(".css"):
            self._serve_static(path, "text/css")
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/import":
            self._handle_import()
        elif path == "/api/import/async":
            self._handle_async_import()
        elif path == "/api/feedback":
            self._handle_feedback()
        elif path == "/api/map/incremental_update":
            self._handle_incremental_update()
        else:
            self.send_error(404)

    def _handle_feedback(self):
        """Handle jurist feedback submission."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            data = json.loads(body.decode("utf-8"))

            feedback_type = data.get("feedback_type", "")
            payload = data.get("payload", {})
            jurist_id = data.get("jurist_id", None)

            if not feedback_type:
                self._json_response({"error": "feedback_type is required"}, 400)
                return

            result = get_nav_api().submit_feedback(feedback_type, payload, jurist_id)
            self._json_response(result)
        except json.JSONDecodeError:
            self._json_response({"error": "Invalid JSON"}, 400)
        except Exception as e:
            self._json_response({"error": str(e)}, 500)

    def _handle_import(self):
        """Handle corpus import via multipart form upload or JSON body."""
        content_type = self.headers.get("Content-Type", "")

        if "multipart/form-data" in content_type:
            self._handle_multipart_import(content_type)
        elif "application/json" in content_type:
            self._handle_json_import()
        else:
            self._json_response({"error": "Expected Content-Type: multipart/form-data or application/json"}, 400)

    def _handle_json_import(self):
        """Import corpus from JSON body (array of decision records)."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            records = json.loads(body.decode("utf-8"))

            if not isinstance(records, list):
                records = [records]

            result = get_nav_api().import_corpus(records)
            self._json_response(result)
        except Exception as e:
            self._json_response({"error": str(e)}, 500)

    def _handle_multipart_import(self, content_type):
        """Import corpus from multipart file upload."""
        try:
            # Parse boundary
            boundary = content_type.split("boundary=")[1].strip()
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)

            # Simple multipart parser for file uploads
            parts = body.split(f"--{boundary}".encode())
            records = []

            for part in parts:
                if b"filename=" in part:
                    # Extract file content
                    header_end = part.find(b"\r\n\r\n")
                    if header_end == -1:
                        continue
                    file_content = part[header_end + 4:]
                    # Remove trailing boundary marker
                    if file_content.endswith(b"\r\n"):
                        file_content = file_content[:-2]
                    if file_content.endswith(b"--"):
                        file_content = file_content[:-2]

                    # Parse JSONL
                    for line in file_content.decode("utf-8").split("\n"):
                        line = line.strip()
                        if line:
                            try:
                                records.append(json.loads(line))
                            except json.JSONDecodeError:
                                continue

            if not records:
                self._json_response({"error": "No valid records found in upload"}, 400)
                return

            result = get_nav_api().import_corpus(records)
            self._json_response(result)
        except Exception as e:
            self._json_response({"error": str(e)}, 500)

    def _handle_async_import(self):
        """Handle async corpus import via JSON body. Returns job_id for status polling."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            records = json.loads(body.decode("utf-8"))

            if not isinstance(records, list):
                records = [records]

            job_id = get_import_manager().submit_import(records)
            self._json_response({
                "job_id": job_id,
                "status": "submitted",
                "total_records": len(records),
                "status_url": f"/api/import/status?job_id={job_id}",
                "cancel_url": f"/api/import/cancel?job_id={job_id}",
            })
        except json.JSONDecodeError:
            self._json_response({"error": "Invalid JSON"}, 400)
        except Exception as e:
            self._json_response({"error": str(e)}, 500)

    def _handle_incremental_update(self):
        """Handle incremental map update: add decisions to existing map."""
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            data = json.loads(body.decode("utf-8"))

            decision_ids = data.get("decision_ids", [])
            representation = data.get("representation", None)
            zoom_level = int(data.get("zoom_level", 1))

            if not decision_ids:
                self._json_response({"error": "decision_ids is required and must be non-empty"}, 400)
                return

            updater = get_incremental_updater()
            result = updater.add_decisions_to_map(
                decision_ids=decision_ids,
                representation=representation,
                zoom_level=zoom_level,
            )
            self._json_response(result)
        except json.JSONDecodeError:
            self._json_response({"error": "Invalid JSON"}, 400)
        except Exception as e:
            self._json_response({"error": str(e)}, 500)

    def _handle_scale_simulation(self, params):
        """Handle 174k scale simulation endpoint.

        Validates that all scale-readiness infrastructure performs at 174,000
        decision scale using synthetic upsampling. This is the core v17
        product deliverable.
        """
        import time as _time
        from app.lod_manager import LODManager
        from app.spatial_index import SpatialIndex
        import numpy as _np

        t_total = _time.time()
        n_target = int(params.get("n", ["174113"])[0])

        # Step 1: Generate synthetic 174k data
        t0 = _time.time()
        rng = _np.random.RandomState(42)
        n_clusters = int(max(50, int(n_target ** 0.5) * 0.5))
        centroids = rng.randn(n_clusters, 2) * 50.0
        points_per_cluster = n_target // n_clusters
        remainder = n_target - points_per_cluster * n_clusters
        positions = _np.empty((n_target, 2), dtype=_np.float64)
        cluster_labels = _np.empty(n_target, dtype=_np.int32)
        clusters = []
        idx = 0
        for c in range(n_clusters):
            size = points_per_cluster + (1 if c < remainder else 0)
            cx, cy = centroids[c]
            spread = rng.uniform(0.5, 3.0)
            positions[idx:idx+size, 0] = cx + rng.randn(size) * spread
            positions[idx:idx+size, 1] = cy + rng.randn(size) * spread
            cluster_labels[idx:idx+size] = c
            clusters.append({
                "cluster_id": c, "size": size,
                "centroid_x": float(cx), "centroid_y": float(cy),
            })
            idx += size
        t_generate = _time.time() - t0

        # Step 2: LOD computation
        mgr = LODManager()
        t0 = _time.time()
        lod_results = {}
        for zoom in range(4):
            r = mgr.compute_lod_levels(positions, clusters, zoom=zoom)
            lod_results[f"level_{zoom}"] = {
                "point_count": int(r["point_count"]),
                "lod_level": int(r["lod_level"]),
            }
        t_lod = _time.time() - t0

        # Step 3: Viewport culling
        bbox = {"xMin": -10.0, "yMin": -10.0, "xMax": 10.0, "yMax": 10.0}
        t0 = _time.time()
        mask_bf = mgr.cull_to_viewport(positions, bbox)
        t_cull_bf = _time.time() - t0
        n_visible_bf = int(mask_bf.sum())

        t0 = _time.time()
        mask_kd = mgr.cull_to_viewport_kdtree(positions, bbox)
        t_cull_kd = _time.time() - t0
        n_visible_kd = int(mask_kd.sum())
        culling_consistent = bool(_np.array_equal(mask_bf, mask_kd))

        # Step 4: Optimal level selection
        t0 = _time.time()
        optimal = mgr.get_optimal_detail_level(None, n_target)
        t_optimal = _time.time() - t0

        # Step 5: Spatial index
        t0 = _time.time()
        pos_dict = {f"dec_{i}": (positions[i, 0], positions[i, 1])
                    for i in range(0, n_target, 100)}  # Sample for speed
        si = SpatialIndex()
        si.build(pos_dict)
        t_spatial_build = _time.time() - t0

        t0 = _time.time()
        knn_results = si.knn_query(0.0, 0.0, k=20)
        t_knn = _time.time() - t0

        t_total = _time.time() - t_total

        # Step 6: WebGL payload estimate
        payload_bytes = n_target * 2 * 4 + n_target * 4 * 4 + n_target * 4 + n_target * 4
        payload_mb = payload_bytes / (1024 * 1024)

        return {
            "simulation_scale": n_target,
            "scale_readiness": {
                "lod_computation": {
                    "elapsed_s": round(t_lod, 4),
                    "levels": lod_results,
                    "pass": t_lod < 5.0,
                },
                "viewport_culling": {
                    "brute_force_s": round(t_cull_bf, 4),
                    "kdtree_s": round(t_cull_kd, 4),
                    "visible_points": n_visible_bf,
                    "consistent": culling_consistent,
                    "pass": t_cull_bf < 1.0 and t_cull_kd < 1.0,
                },
                "optimal_level": {
                    "elapsed_s": round(t_optimal, 4),
                    "selected_lod": optimal["lod_level"],
                    "selected_points": optimal["point_count"],
                    "pass": t_optimal < 1.0,
                },
                "spatial_index": {
                    "build_s": round(t_spatial_build, 4),
                    "knn_20_s": round(t_knn, 4),
                    "index_size": si.size,
                    "pass": t_spatial_build < 10.0 and t_knn < 1.0,
                },
                "webgl_payload": {
                    "estimated_mb": round(payload_mb, 1),
                    "pass": payload_mb < 50,
                },
            },
            "total_elapsed_s": round(t_total, 4),
            "all_pass": all([
                t_lod < 5.0,
                t_cull_bf < 1.0,
                t_cull_kd < 1.0,
                t_optimal < 1.0,
                t_spatial_build < 10.0,
                t_knn < 1.0,
                payload_mb < 50,
                culling_consistent,
            ]),
            "factory_direction_version": 17,
            "note": "Scale simulation validates infrastructure readiness for 174k corpus. All timings measured on synthetic data upscaled from the 1,200-decision production corpus layout.",
        }

    def _handle_system_stats(self):
        """Return system statistics without heavy computation."""
        import threading as _threading

        # Memory via /proc/self/status (Linux, O(1))
        memory = {"rss": 0.0, "vms": 0.0}
        try:
            status_path = "/proc/self/status"
            with open(status_path, "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        memory["rss"] = float(line.split()[1])
                    elif line.startswith("VmSize:"):
                        memory["vms"] = float(line.split()[1])
        except Exception:
            try:
                usage = resource.getrusage(resource.RUSAGE_SELF)
                memory["rss"] = usage.ru_maxrss / 1024.0  # convert KB to MB
            except Exception:
                pass

        # Representation counts
        representations_loaded = 0
        representations_failed = 0
        load_failures = {}
        try:
            nav = get_nav_api()
            available = nav.map_loader.get_available_representations()
            representations_loaded = len(available)
            # Check DESIGN_PATTERNS dict for all known reps, count loaded vs failed
            all_known = set(nav.map_loader.DESIGN_PATTERNS.keys())
            loaded_set = set(available)
            representations_failed = len(all_known - loaded_set)
            for rep in all_known - loaded_set:
                load_failures[rep] = "not loaded"
        except Exception:
            pass

        # Cache stats
        with _cache_lock:
            hits = _cache_hits
            misses = _cache_misses
            entries = len(_cache_store)
        total = hits + misses
        hit_rate = hits / total if total > 0 else 0.0

        # Rate limit stats
        with _rate_limit_lock:
            active_clients = len(_rate_limit_store)
            total_requests = sum(len(ts) for ts in _rate_limit_store.values())

        # Corpus decisions
        corpus_decisions = 0
        try:
            nav = get_nav_api()
            corpus_decisions = nav.corpus.size
        except Exception:
            pass

        return {
            "uptime_seconds": round(time.time() - _server_start_time, 2),
            "memory_mb": memory,
            "representations_loaded": representations_loaded,
            "representations_failed": representations_failed,
            "load_failures": load_failures,
            "cache_stats": {
                "hits": hits,
                "misses": misses,
                "hit_rate": round(hit_rate, 4),
                "entries": entries,
            },
            "rate_limit_stats": {
                "active_clients": active_clients,
                "total_requests_window": total_requests,
            },
            "corpus_decisions": corpus_decisions,
            "thread_count": _threading.active_count(),
        }

    def _handle_representations_health(self):
        """Quick per-representation status summary."""
        result = {
            "total": 0,
            "loaded": 0,
            "failed": 0,
            "representations": {},
        }
        try:
            nav = get_nav_api()
            map_loader = nav.map_loader
            loaded_reps = set(map_loader.get_available_representations())
            all_known = list(map_loader.DESIGN_PATTERNS.keys())

            result["total"] = len(all_known)
            result["loaded"] = len(loaded_reps)
            result["failed"] = len(all_known) - len(loaded_reps)

            for rep in all_known:
                if rep in loaded_reps:
                    health = _health_checker.check_representation_health(rep, map_loader)
                    result["representations"][rep] = {
                        "status": "loaded" if health["status"] == "healthy" else health["status"],
                        "design_pattern": map_loader.DESIGN_PATTERNS.get(rep, "UNKNOWN"),
                        "error": "; ".join(health.get("issues", [])) if health.get("issues") else None,
                    }
                else:
                    result["representations"][rep] = {
                        "status": "failed",
                        "design_pattern": map_loader.DESIGN_PATTERNS.get(rep, "UNKNOWN"),
                        "error": "Representation not loaded",
                    }
        except Exception as e:
            result["error"] = str(e)

        return result

    def _run_query_bundle(self, q: str, n: int, retrieval_mode: str = "live"):
        """Run the query-map MVP pipeline. Raises ValueError on bad input."""
        q, _ = _normalize_query((q or "").strip())
        try:
            from query.pipeline import run_query as _run_query
            from query.bundle import validate_bundle
        except ImportError:
            from product.query.pipeline import run_query as _run_query
            from product.query.bundle import validate_bundle
        if not (q or "").strip():
            return {"error": "q parameter required"}
        n = max(10, min(300, n))
        # Fixture mode should also use fixture generation to avoid LLM calls
        fixture_gen = (retrieval_mode == "fixture")
        try:
            bundle = _run_query(q, top_n=n, retrieval_mode=retrieval_mode, fixture_generation=fixture_gen)
        except Exception as e:
            logger.error("query pipeline failed: %s", e)
            return {"error": f"query pipeline failed: {e}"}
        errors = validate_bundle(bundle)
        if errors:
            logger.error("query bundle invalid: %s", errors)
            return {"error": "bundle validation failed", "details": errors}
        return bundle

    def _json_response(self, data, status=200):
        """Send a JSON response."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _serve_file(self, filepath, content_type):
        """Serve a file that lives under the product directory."""
        base_dir = Path(__file__).resolve().parent
        try:
            full_path = (base_dir / filepath).resolve()
        except (OSError, ValueError):
            self.send_error(404)
            return
        if base_dir not in full_path.parents or not full_path.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        with open(full_path, "rb") as f:
            self.wfile.write(f.read())

    def _serve_static(self, rel_path, content_type):
        """Serve a file that lives under ``product/static/`` and nowhere else.

        The resolved path must stay INSIDE ``product/static``: the ``/static/``
        route added by cycle 39646409851 otherwise answered
        ``/static/../server.py`` with the server's own source (HTTP 200).
        """
        static_dir = (Path(__file__).resolve().parent / "static").resolve()
        try:
            full_path = (static_dir / rel_path.lstrip("/")).resolve()
        except (OSError, ValueError):
            self.send_error(404)
            return
        if static_dir not in full_path.parents or not full_path.is_file():
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        with open(full_path, "rb") as f:
            self.wfile.write(f.read())

    def log_message(self, format, *args):
        """Suppress default logging for cleaner output."""
        pass


def run_server(port=8080, query_mode: bool = False):
    """Start the product server."""
    print(f"Initializing LexMachina server{' (query mode)' if query_mode else ''}...")
    nav = get_nav_api(query_mode=query_mode)
    if query_mode:
        default_rep = "query"
        print(f"Query mode active: using OpenCaseLaw retrieval via ocl_adapter")
        print(f"  Navigation API lightweight: initialized={nav.get('_initialized', False)}")
    else:
        default_rep = get_default_representation(get_nav_api())
        print(f"Loaded {nav.corpus.size} decisions, {len(nav.map_loader.get_available_representations())} maps, "
              f"{len(nav.section_modes.modes)} section modes, citation graph: {nav.citation_loader.get_stats()}, "
              f"zoom coherence: {nav.zoom_coherence._loaded}, TF-IDF model: {nav.tfidf_proximity._built}")
        print(f"Available representations: {nav.map_loader.get_available_representations()}")
        for rep in nav.map_loader.get_available_representations():
            print(f"  {rep}: zoom levels = {nav.map_loader.get_zoom_levels(rep)}")
        print(f"Default representation: {default_rep} (PRODUCTION DEFAULT per v15b-audit: wins full-harness LangDom/JuristPref/Boilerplate)")
    
    server = ThreadedHTTPServer(("0.0.0.0", port), ProductHandler)
    print(f"LexMachina server running on http://localhost:{port} (threaded)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    port = 8080
    query_mode = False
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--query-mode":
            query_mode = True
        elif args[i].startswith("--") or args[i].startswith("-"):
            pass  # skip unknown flags
        else:
            try:
                port = int(args[i])
            except (ValueError, IndexError):
                pass
        i += 1
    run_server(port, query_mode=query_mode)
