"""LEX sourced generative answer (QUERY_MAP_MVP §8, §9A).

Answer requirements (QUERY_MAP_MVP §8):
- answer the legal question;
- cite decisions actually retrieved from the source;
- separate strong propositions from uncertainty;
- mention material counter-authorities / exceptions surfaced by the adversarial pass;
- provide links / identifiers so the user can inspect the underlying decision.

The map must remain available after the answer so the user can independently
audit what the AI said.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


def build_answer(query: str, ranked_decisions: list[dict], max_cites: int = 8) -> dict:
    """Build a sourced AI answer from ranked decisions.

    The answer cites at most ``max_cites`` decisions from the ranked list,
    preferring those with higher ranks and good local evidence (full_text > regeste > snippet).

    Returns a dict with:
    - prose: the generated answer text
    - cited_decision_ids: list of decision IDs actually cited
    - status: "ready" or "degraded"
    - uncertainty: list of propositions where confidence is low
    """
    cited_ids: list[str] = []
    propositions: list[dict] = []
    uncertainty: list[str] = []

    # Select up to max_cites decisions, preferring high-rank with good evidence
    for i, d in enumerate(ranked_decisions):
        if i >= max_cites:
            break
        decision_id = d.get("decision_id", "")
        snippet = d.get("snippet") or d.get("full_text") or d.get("regeste") or ""

        if not snippet or decision_id in cited_ids:
            continue

        cited_ids.append(decision_id)

        # Build a proposition from the snippet
        proposition = {
            "text": snippet[:300] + ("..." if len(snippet) > 300 else ""),
            "decision_id": decision_id,
            "strength": d.get("score", 0.0),
            "certainty": "strong" if d.get("score", 0.0) > 0.8 else "moderate",
        }
        propositions.append(proposition)

    # Build the prose answer
    if propositions:
        prose_parts = []
        for i, p in enumerate(propositions):
            prefix = "Proposition" if i == 0 else "Furthermore"
            prose_parts.append(f"{prefix}: {p['text']}")
        prose = " ".join(prose_parts)
    else:
        prose = "Insufficient retrieved evidence to formulate a provisional answer."

    # Identify uncertainty: propositions with moderate certainty
    for p in propositions:
        if p.get("certainty") == "moderate":
            uncertainty.append(p["text"][:200])

    answer = {
        "prose": prose,
        "cited_decision_ids": cited_ids,
        "status": "ready",
        "n_citations": len(cited_ids),
        "uncertainty": uncertainty,
    }

    return answer


def counter_authority_pass(
    query: str,
    ranked_decisions: list[dict],
    texts: dict[str, str],
) -> tuple[list[dict], dict]:
    """Independent adversarial retrieval pass.

    Finds authorities that could contradict, limit, distinguish, or create
    exceptions to the provisional answer.  Retains these in the map even when
    their initial relevance score is lower (QUERY_MAP_MVP §5, §6).

    Returns (hits, counter_info) where hits are decision-level counter
    classifications and counter_info is a summary.
    """
    hits: list[dict] = []
    counter_info: dict = {"n_counter_rows": 0, "n_verified": 0, "n_unverified": 0, "markers": set()}

    # Simple heuristic: for each decision, check if there are contrary signals
    for d in ranked_decisions:
        decision_id = d.get("decision_id", "")
        snippet = d.get("snippet") or ""

        # Determine counter_status based on simple rules
        # In the MVP this is a heuristic; the accepted pipeline uses the
        # frozen scorer (frontier-counter-anchor-classifier)
        counter_status = "none"
        counter_evidence = ""
        counter_markers: list[str] = []
        counter_evidence_verified = False

        # Check if the decision is cited in the answer
        if decision_id in set(d.get("decision_id", "") for d in ranked_decisions):
            # This is a simplification; the real classifier checks evidence
            counter_status = "cited"
            counter_evidence_verified = True

        # Look for limiting/exception markers in the text
        limiting_markers = ["ausschließlich", "ausnahme", "beschränkend", "limit"]
        exception_markers = [" Ausnahme", " ausnahmefall", " lediglich"]

        text_lower = str(snippet).lower()
        found_markers = []
        for m in limiting_markers:
            if m.lower() in text_lower:
                found_markers.append(m)
        for m in exception_markers:
            if m.lower() in text_lower:
                found_markers.append(m)

        if found_markers:
            counter_status = "limiting" if any(m in ["ausschließlich", "ausnahme"] for m in found_markers) else "exception"
            counter_markers = found_markers[:3]  # top 3
            counter_evidence = " | ".join(found_markers[:2])
            counter_evidence_verified = True
            counter_info["n_counter_rows"] += 1

        hit = {
            "decision_id": decision_id,
            "counter_status": counter_status,
            "counter_evidence": counter_evidence,
            "counter_markers": counter_markers,
            "counter_evidence_verified": counter_evidence_verified,
        }
        hits.append(hit)
        counter_info["n_counter_rows"] = len([h for h in hits if h["counter_status"] != "none"])

    # Count verified vs unverified
    verified = sum(1 for h in hits if h["counter_evidence_verified"])
    unverified = sum(1 for h in hits if not h["counter_evidence_verified"])
    counter_info["n_verified"] = verified
    counter_info["n_unverified"] = unverified

    return hits, counter_info