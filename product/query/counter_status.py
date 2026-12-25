"""Counter authority status for the query_result_bundle.

Per-decision counter_status values (QUERY_MAP_MVP §6):
- none: no counter-authority signal
- cited: decision is cited in the sourced answer
- limiting: decision limits the provisional answer
- exception: decision creates an exception
- contradictory: decision contradicts the provisional answer

counter_evidence_verified: boolean written by the adversarial/generative stage
  (Master Prompt: never classify without evidence the label's own row can support).
  Absent = normalized to False.

counter_evidence: verbatim evidence sentence (may be empty when unverified).
  When empty and counter_evidence_verified is False, the map renders an
  unevidenced row (amber dashed ring, "non etayee conservee pour visibilite").
"""

from __future__ import annotations


def counter_authority_count(decisions: list[dict]) -> int:
    """Count decisions with a non-``none`` counter_status."""
    return len([d for d in decisions if d.get("counter_status", "none") != "none"])


def counter_status_bearing_count(decisions: list[dict]) -> int:
    """Count decisions whose counter_status field carries a value (not absent)."""
    return len([d for d in decisions if d.get("counter_status") is not None])


def counter_status_histogram(decisions: list[dict]) -> dict[str, int]:
    """Histogram of counter_status values across decisions."""
    hist: dict[str, int] = {"none": 0, "cited": 0, "limiting": 0, "exception": 0, "contradictory": 0}
    for d in decisions:
        cs = d.get("counter_status", "none")
        if cs in hist:
            hist[cs] += 1
        else:
            hist["none"] += 1
    return hist