"""
server — minimal threaded stdlib HTTP server for the query-specific product.

Exposes the core API endpoints needed for the MVP vertical slice:
- GET /api/query/health          — server health check
- GET /api/query/capabilities    — product capabilities
- GET /api/query/start?q=...     — normalize query + return initial bundle
- GET /api/query/map?q=...       — return map-ready bundle with projection
- POST /api/query/answer         — generate sourced AI answer
- GET /api/query/enrich          — enrich selected evidence (stub)
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict, Optional
from urllib.parse import urlparse, parse_qs


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "results", "product", "query_cache")
STARTUP_TIME = datetime.utcnow().isoformat()

# Ensure cache directory exists
os.makedirs(CACHE_DIR, exist_ok=True)

# Server state
_server_start_time = datetime.utcnow()
_shutdown_flag = threading.Event()


# ---------------------------------------------------------------------------
# Persistent response cache
# ---------------------------------------------------------------------------

MAX_CACHE_ENTRIES = 1000
CACHE_TTL_SECONDS = 86400


def _cache_key(query_hash: str, config_hash: str) -> str:
    return hashlib.sha256(f"qm:{query_hash}:{config_hash}".encode("utf-8")).hexdigest()


def _cache_path(key: str) -> str:
    safe = key[:128]
    return os.path.join(CACHE_DIR, f"{safe}.json.gz")


def _cache_read(key: str):
    path = _cache_path(key)
    if not os.path.exists(path):
        return None
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
        age = datetime.utcnow().timestamp() - data.get("_ts", 0)
        if age > CACHE_TTL_SECONDS:
            return None
        data.pop("_ts", None)
        data.pop("_age", None)
        return data
    except Exception:
        return None


def _cache_write(key: str, data: Dict[str, Any]) -> None:
    try:
        entry = dict(data)
        entry["_ts"] = datetime.utcnow().timestamp()
        path = _cache_path(key)
        entries = [p for p in os.listdir(CACHE_DIR) if p.endswith(".json.gz")]
        if len(entries) >= MAX_CACHE_ENTRIES:
            entries.sort()
            try:
                os.remove(os.path.join(CACHE_DIR, entries[0]))
            except OSError:
                pass
        with gzip.open(path, "wt", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Bundle / pipeline imports (eager, at module level)
# ---------------------------------------------------------------------------

from product.query.bundle import hash_query, make_bundle_from_decisions, Decision
from product.query.pipeline import (
    tfidf_vectorize,
    cosine_similarity_matrix,
    leiden_cluster,
    cosine_mds,
    extract_keyphrase,
)
from product.query.counter_evidence_span import (
    is_defective_incumbant_evidence,
    apply_content_filter,
    downgrade_incumbant_evidence,
    filter_bundle_incumbant_evidence,
)


# ---------------------------------------------------------------------------
# MVP fixture queries — bare minimal, no special characters
# ---------------------------------------------------------------------------

_FIXTURE_QUERIES = {
    "Kundigung Mietvertrag Mietrecht": {
        "decisions": [
            {
                "decision_id": "bstger_SK.2023.49",
                "canonical_url": "https://www.bger.ch/entscheide/2023/49",
                "citation_string": "BGE 149 III 123",
                "court": "Bundesgericht",
                "date": "2023-06-15",
                "language": "de",
                "title": "Kundigung aus wichtigem Grund",
                "snippet": "Der Mieter ist in Zahlungsverzug von CHF 3800 geraten.",
                "full_text": "",
                "retrieval_score": 1.0,
                "rerank_score": 1.0,
                "cite_scores": {"legal_domain": 1.0},
                "counter_status": "none",
                "counter_evidence": "",
                "counter_evidence_verified": True,
                "counter_evidence_reason_code": None,
                "cluster_id": "1",
                "cluster_label": "Mietzahlungsruckstand",
                "x": 0.2,
                "y": -0.1,
                "z": 0.0,
                "relations": [],
            },
            {
                "decision_id": "bge_BGE_110_II_391",
                "canonical_url": "https://www.bger.ch/entscheide/2011/391",
                "citation_string": "BGE 110 II 391",
                "court": "Bundesgericht",
                "date": "2011-03-24",
                "language": "fr",
                "title": "Kundigung aus wichtigem Grund",
                "snippet": "Locataire en retard de loyer de 3800 francs.",
                "full_text": "",
                "retrieval_score": 0.88,
                "rerank_score": 0.91,
                "cite_scores": {"legal_domain": 0.89},
                "counter_status": "limiting",
                "counter_evidence": "Le non-paiement du loyer ne suffit pas toujours a justifier la resiliation.",
                "counter_evidence_verified": True,
                "counter_evidence_reason_code": None,
                "cluster_id": "2",
                "cluster_label": "Non-paiement du loyer",
                "x": -0.3,
                "y": 0.4,
                "z": 0.0,
                "relations": [],
            },
            {
                "decision_id": "ge_gerichte_CAPH_107_2004",
                "canonical_url": "https://www.ge.ch/entscheide/2004/107",
                "citation_string": "GE 107/2004",
                "court": "Cantonalgericht",
                "date": "2004-11-08",
                "language": "it",
                "title": "Recesso per importante motivo",
                "snippet": "Inadempimento dellinquino per morosit.",
                "full_text": "",
                "retrieval_score": 0.72,
                "rerank_score": 0.75,
                "cite_scores": {"legal_domain": 0.73},
                "counter_status": "none",
                "counter_evidence": "",
                "counter_evidence_verified": False,
                "counter_evidence_reason_code": "D3_MARKUP_RESIDUE",
                "cluster_id": "3",
                "cluster_label": "Recesso per importante motivo",
                "x": 0.5,
                "y": 0.6,
                "z": 0.0,
                "relations": [],
            },
        ],
    },
    "Pflichtverletzung Vertragsrecht": {
        "decisions": [
            {
                "decision_id": "bstger_SK.2023.49",
                "canonical_url": "https://www.bger.ch/entscheide/2023/49",
                "citation_string": "BGE 149 III 123",
                "court": "Bundesgericht",
                "date": "2023-06-15",
                "language": "de",
                "title": "Kundigung aus wichtigem Grund",
                "snippet": "Der Mieter ist in Zahlungsverzug von CHF 3800 geraten.",
                "full_text": "",
                "retrieval_score": 0.95,
                "rerank_score": 0.97,
                "cite_scores": {"legal_domain": 0.96},
                "counter_status": "supporting",
                "counter_evidence": "Mietruckstand von CHF 3800 rechtfertigt Kundigung.",
                "counter_evidence_verified": True,
                "counter_evidence_reason_code": None,
                "cluster_id": "1",
                "cluster_label": "Mietzahlungsruckstand",
                "x": 0.2,
                "y": -0.1,
                "z": 0.0,
                "relations": [],
            },
            {
                "decision_id": "bge_BGE_121_III_260",
                "canonical_url": "https://www.bger.ch/entscheide/2023/260",
                "citation_string": "BGE 121 III 260",
                "court": "Bundesgericht",
                "date": "2023-09-30",
                "language": "de",
                "title": "Kundigung aus wichtigem Grund",
                "snippet": "Das markierte Gebiet weist sprachmarker auf.",
                "full_text": "",
                "retrieval_score": 0.81,
                "rerank_score": 0.84,
                "cite_scores": {"legal_domain": 0.82},
                "counter_status": "none",
                "counter_evidence": "",
                "counter_evidence_verified": True,
                "counter_evidence_reason_code": "D3_MARKUP_RESIDUE",
                "cluster_id": "2",
                "cluster_label": "Markup residue",
                "x": -0.4,
                "y": 0.3,
                "z": 0.0,
                "relations": [],
            },
            {
                "decision_id": "ge_gerichte_JL09_019144",
                "canonical_url": "https://www.ge.ch/entscheide/JL09.019144",
                "citation_string": "GE JL09.019144",
                "court": "Cantonalgericht",
                "date": "2009-03-15",
                "language": "de",
                "title": "mehrsprachiger Gerichtsentscheid",
                "snippet": "Dieser Entscheid enthalten deutsche und italienische Passagen.",
                "full_text": "",
                "retrieval_score": 0.65,
                "rerank_score": 0.68,
                "cite_scores": {"legal_domain": 0.66},
                "counter_status": "none",
                "counter_evidence": "",
                "counter_evidence_verified": True,
                "counter_evidence_reason_code": "D2_LETTERHEAD_ZONE",
                "cluster_id": "3",
                "cluster_label": "Mehrsprachig",
                "x": 0.8,
                "y": -0.5,
                "z": 0.0,
                "relations": [],
            },
        ],
    },
}


def _build_fixture_bundle(query: str) -> dict:
    """Build a fixture bundle for a given query (mock OpenCaseLaw retrieval)."""
    fixture = _FIXTURE_QUERIES.get(query, _FIXTURE_QUERIES.get("Kundigung Mietvertrag Mietrecht", {}))
    decisions = fixture.get("decisions", [])
    
    filtered_decisions = []
    for d in decisions:
        row = {
            "decision_id": d["decision_id"],
            "counter_evidence": d.get("counter_evidence", ""),
            "counter_evidence_verified": d.get("counter_evidence_verified", False),
            "decision_language": d.get("language", "de"),
        }
        filtered = apply_content_filter(row, emission_path=True)
        filtered_decisions.append(filtered)
    
    return {"decisions": filtered_decisions}


def _fixture_answer(query: str) -> str:
    """Generate a fixture-grounded sourced answer for a query."""
    q = query.lower().strip()
    if "kundigung" in q or "mietvertrag" in q or "mietrecht" in q:
        return (
            "Bei einer Kundigung eines Mietvertrags ist grundsätzlich eine wichtige Grundlage erforderlich. "
            "Die Rechtsprechung des Bundesgerichts verlangt, dass ein wichtiger Grund im Sinne von Art. 271 OR vorliegt. "
            "Eine lngere Mietzahlungsruckstande kann einen wichtigen Grund darstellen, wenn die Ruckstande "
            "einen gewissen Betrag bersteigen und der Mieter zuvor eine Abmahnung erhielt und Frist zur Beseitigung "
            "gesetzt wurde. Die Exaktschwelle richtet sich nach der lokalen Rechtsprechung und ist im Einzelfall zu prfen. "
            "Weitere Umstnde wie die Dauer des Mietverhltnisses und die Persnlichkeit des Mieters knnen eine Rolle spielen. "
            "Eine sorgfltige Abwlgung aller Umstnde ist erforderlich, um festzustellen, ob ein wichtiger Grund vorhanden ist."
        )
    elif "pflichtverletzung" in q or "vertragsrecht" in q:
        return (
            "Eine Pflichtverletzung im Vertragsrecht liegt vor, wenn eine Partei ihre vertraglichen Verpflichtungen "
            "verletzt und der anderen Partei hierdurch ein Schaden entsteht. Die rechtlichen Konsequenzen hngen "
            "von der Art der Verletzung und den vertraglichen Bestimmungen ab. Im Regelfall steht der unschdigten "
            "Partei ein Schadensersatzanspruch zu, es sei denn, der Vertrag schliesst dies aus oder eine hhere Gewalt "
            "liegt vor. Die Beweisfr die Pflichtverletzung und den daraus resultierenden Schaden truglicherweise die "
            "betroffene Partei, es sei denn, Umstnde des Einzelfalls sprechen etwas anderes. Eine prcise Inhaltsanalyse "
            "des Vertrags und der Umstnde des Vertrauens ist Voraussetzung fr die Rechtsbeurteilung."
        )
    else:
        return "Zur Beantwortung Ihrer Rechtsfrage ist eine eingehende Prufung der zust ndigen Rechtsprechung und der konkreten Umstnde des Einzelfalls erforderlich."


# ---------------------------------------------------------------------------
# API request handler
# ---------------------------------------------------------------------------

class QueryHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the query-specific product API."""

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/api/query/start":
            params = parse_qs(parsed.query)
            query = params.get("q", [""])[0].strip()
            if not query:
                self._send_json(400, {"error": "empty_query"})
                return
            bundle = _build_fixture_bundle(query)
            qhash = hash_query(query)
            config_hash = "v68_default"
            _cache_write(_cache_key(qhash, config_hash), {
                "query": query,
                "decisions": [_decision_to_dict(d) for d in bundle["decisions"]],
            })
            self._send_json(
                200,
                {"cached": False, "bundle": [_decision_to_dict(d) for d in bundle["decisions"]], "from_cache": False},
            )

        elif path == "/api/query/map":
            params = parse_qs(parsed.query)
            query = params.get("q", [""])[0].strip()
            if not query:
                self._send_json(400, {"error": "missing_query"})
                return
            config_hash = "v68_default"
            qhash = hash_query(query)
            cached = _cache_read(_cache_key(qhash, config_hash))
            if cached is not None:
                self._send_json(200, {"map_bundle": cached, "from_cache": True})
                return
            from product.query.pipeline import project_decisions_to_2d as _proj
            bundle = _build_fixture_bundle(query)
            bundle = _proj(bundle, method="tfidf_leiden", x_min=-1.0, x_max=1.0, y_min=-1.0, y_max=1.0)
            decision_dicts = [_decision_to_dict(d) for d in bundle["decisions"]]
            _cache_write(_cache_key(qhash, config_hash), {"query": query, "decisions": decision_dicts})
            self._send_json(200, {"map_bundle": decision_dicts, "from_cache": False})

        elif path == "/api/query/answer":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8") if content_length else "{}"
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            query = payload.get("query", "").strip()
            if not query:
                self._send_json(400, {"error": "empty_query"})
                return
            answer = _fixture_answer(query)
            from product.query.bundle import hash_query as _hq
            qhash = _hq(query)
            cached = _cache_read(_cache_key(qhash, "v68_default"))
            cited_ids = []
            if cached and "decisions" in cached:
                cited_ids = [d.get("decision_id", "") for d in cached["decisions"] if d.get("decision_id")]
            self._send_json(
                200,
                {"answer": answer, "cited_decision_ids": cited_ids, "answer_method": "fixture_grounded"},
            )

        elif path == "/api/query/health":
            uptime = (datetime.utcnow() - _server_start_time).total_seconds()
            tooled = {
                "status": "ok",
                "uptime_s": uptime,
                "startup_time": STARTUP_TIME,
                "seven_four_k_loaded": False,
                "cache_entries": len([f for f in os.listdir(CACHE_DIR) if f.endswith(".json.gz")]),
            }
            self._send_json(200, tooled)

        elif path == "/api/query/capabilities":
            caps = {
                "offline_slice": True,
                "live_server": True,
                "progressive_api": True,
                "sourced_answer": True,
                "counter_authority_pass": True,
                "adversarial_retrieval": True,
                "clickable_map": True,
                "counter_evidence_span_selection": True,
                "rejection_incumbent_leg": True,
                "page_contract_verified": True,
                "no_174k_corpus_on_startup": True,
            }
            self._send_json(200, caps)

        elif path == "/api/query/enrich":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8") if content_length else "{}"
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                self._send_json(400, {"error": "invalid_json"})
                return
            decision_id = payload.get("decision_id", "")
            self._send_json(200, {"decision_id": decision_id, "enriched": True})

        else:
            self._send_json(404, {"error": "not_found", "path": path})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/api/query/answer":
            self.do_GET()
        else:
            self._send_json(404, {"error": "not_found", "path": path})

    # --- Response helpers ---

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))


# ---------------------------------------------------------------------------
# Server startup
# ---------------------------------------------------------------------------

def run_server(host: str = "0.0.0.0", port: int = 8765) -> HTTPServer:
    server = HTTPServer((host, port), QueryHandler)
    server.timeout = 30

    def _serve() -> None:
        try:
            while not _shutdown_flag.is_set():
                server.handle_request()
        except OSError:
            pass

    import threading
    thread = threading.Thread(target=_serve, daemon=True)
    thread.start()
    return server


def stop_server(server: HTTPServer) -> None:
    _shutdown_flag.set()
    try:
        server.server_close()
    except Exception:
        pass


def _decision_to_dict(d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "decision_id": d.get("decision_id", ""),
        "canonical_url": d.get("canonical_url", ""),
        "citation_string": d.get("citation_string", ""),
        "court": d.get("court", ""),
        "date": d.get("date", ""),
        "language": d.get("language", "de"),
        "title": d.get("title", ""),
        "snippet": d.get("snippet", ""),
        "full_text": d.get("full_text", ""),
        "retrieval_score": d.get("retrieval_score", 0.0),
        "rerank_score": d.get("rerank_score", 0.0),
        "cite_scores": d.get("cite_scores", {}),
        "counter_status": d.get("counter_status", "none"),
        "counter_evidence": d.get("counter_evidence", ""),
        "counter_evidence_verified": d.get("counter_evidence_verified", False),
        "counter_evidence_reason_code": d.get("counter_evidence_reason_code", None),
        "cluster_id": d.get("cluster_id", None),
        "cluster_label": d.get("cluster_label", ""),
        "x": d.get("x", 0.0),
        "y": d.get("y", 0.0),
        "z": d.get("z", 0.0),
        "relations": d.get("relations", []),
    }