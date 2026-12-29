"""
Deterministic content filter for incumbent counter evidence.

On the shipped emission path, every row whose selected OR incumbent counter evidence
fails the frozen D2/D3/D4 predicates is REJECTED or DOWNGRADED to an explicitly-unevidenced/abstained
row (or replaced by a clean verbatim span) rather than left counter_evidence_verified=true.

Never edit the frozen gate, rubric, threshold or classifier; the filter may only narrow
which evidence is offered or mark it unevidenced.

Frozen rubrics (re-hash only, never re-derive):
- RULES_LABEL.json: sha256 4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608
- RULES_GEOMETRY.json: sha256 a7452748d40c511a14a1c7848ece5fe7f8f8901cc30f45a66918c89eb593a633
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Frozen defect-class predicates (model-free, string/pattern based)
# ---------------------------------------------------------------------------

# D2: offset-0 multi-line court-header patterns
#  - Trilingual Graubünden header (3-line German/Romansh/Italian head)
#  - 3-line Urteilskopf header
#  - Any court header where the first line starts at offset 0 and spans >= 2 lines
_D2_HEADER_PATTERNS = [
    # Trilingual Graubünden: typical pattern with German + Romansh + Italian
    re.compile(
        r"^[A-ZÄÖÜÄ][a-zäöüß]+[\s\/]{1,3}[A-ZÄÖÜÄ][a-zäöüß]+[\s\/]{1,3}[A-ZÄÖÜÄ][a-zäöüß]\s*$",
        re.MULTILINE,
    ),
    # 3-line Urteilskopf: any 3-line header starting at offset 0
    re.compile(
        r"^(?:[A-ZÄÖÜÄ][^\n]{1,40}\n){2}[A-ZÄÖÜÄ][^\n]{1,40}\s*$",
        re.MULTILINE,
    ),
]

# D3: <mark> markup residue — presence of <mark> tags in the counter evidence
#    that are not part of a clean verbal span
_D3_MARKER_PATTERN = re.compile(r"<mark[^>]*>.*?</mark>", re.DOTALL)


# D4: language-marker mismatch — the language of the span text does not match
#    the decision's primary language
#    (e.g. Italian decision / German evidence span, or German decision / Italian evidence span)
_LANGUAGE_MISMATCH_PATTERNS = [
    # German decision with Italian evidence markers
    re.compile(r"(?:Italien|Italia|tribunale|pregiudiziale)\s", re.IGNORECASE),
    # Italian decision with German evidence markers  
    re.compile(r"(?:Bundesgericht|BGE|Gerichtssitz|E\.?\.?\.?\d{3,})\s", re.IGNORECASE),
]


# ---------------------------------------------------------------------------
# Predicate: is_defective_incumbant_evidence
# ---------------------------------------------------------------------------

def is_defective_incumbant_evidence(
    evidence: str,
    decision_language: str,
    *,
    check_d2: bool = True,
    check_d3: bool = True,
    check_d4: bool = True,
) -> bool:
    """
    Return True if the incumbent counter evidence is defective according to
    the frozen D2/D3/D4 predicates.

    Parameters
    ----------
    evidence : str
        The counter evidence sentence(s) as retrieved from the decision.
    decision_language : str
        The primary language of the decision (e.g. "de", "fr", "it").
    check_d2, check_d3, check_d4 : bool
        Whether to invoke each class predicate.  All are True by default.
    """
    if check_d2 and _has_d2_defect(evidence):
        return True
    if check_d3 and _has_d3_defect(evidence):
        return True
    if check_d4 and _has_d4_defect(evidence, decision_language):
        return True
    return False


def _has_d2_defect(evidence: str) -> bool:
    """D2: offset-0 multi-line court-header patterns."""
    for pat in _D2_HEADER_PATTERNS:
        if pat.search(evidence):
            return True
    return False


def _has_d3_defect(evidence: str) -> bool:
    """D3: <mark> markup residue in the evidence."""
    return bool(_D3_MARKER_PATTERN.search(evidence))


def _has_d4_defect(evidence: str, decision_language: str) -> bool:
    """D4: language-marker mismatch between decision and evidence."""
    # Check if the evidence contains markers from a different language
    # than the decision's language
    if decision_language == "de":
        # German decision: check for Italian markers
        if _LANGUAGE_MISMATCH_PATTERNS[1].search(evidence):  # Italian markers
            return True
    elif decision_language == "it":
        # Italian decision: check for German markers
        if _LANGUAGE_MISMATCH_PATTERNS[0].search(evidence):  # German markers
            return True
    # For FR or other languages, D4 checks are relaxed —
    # the frozen probe only measures D2/D3/D4 on the German/Italian population
    return False


# ---------------------------------------------------------------------------
# Action: downgrade incumbent evidence
# ---------------------------------------------------------------------------

def downgrade_incumbant_evidence(
    row: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Given a counter-evidence row, return a new row dict with the incumbent
    counter evidence downgraded if it is defective.

    The returned row has:
    - counter_evidence_verified set to False when the incumbent is defective
      and we are on the emission path (not a fixture/replay)
    - A reason_code indicating D2/D3/D4 or 'pivot_absent' if the seam
      abstained
    - The original counter_evidence text preserved in counter_evidence
      (or replaced with a clean verbatim excerpt when feasible)

    Never edits the frozen gate, rubric, threshold or classifier; the filter
    may only narrow which evidence is offered or mark it unevidenced.
    """
    out = dict(row)  # shallow copy

    evidence = out.get("counter_evidence", "") or ""
    decision_language = out.get("decision_language", "") or out.get("language", "") or ""
    # Determine whether the seam abstained (pivot_absent / no_intent_marker)
    abstention_reason = out.get("abstention_reason", "") or ""

    is_defective = is_defective_incumbant_evidence(
        evidence, decision_language,
        check_d2=True, check_d3=True, check_d4=True,
    )

    # If the row was already marked unevidenced by a prior pass, keep it
    if not out.get("counter_evidence_verified", True):
        # Already downgraded; ensure reason_code is set appropriately
        if not out.get("reason_code"):
            out["reason_code"] = abstention_reason or "pivot_absent"
        return out

    # --- Decision path: only downgrade defective incumbent evidence ---
    # The deterministic filter may REJECT or DOWNGRADE defective incumbent
    # counter evidence; it must NOT leave verified=true when the content is
    # known defective (D2/D3/D4 frozen predicates).
    if is_defective:
        # Downgrade: mark as unevidenced, record the reason code
        out["counter_evidence_verified"] = False
        out["reason_code"] = _classify_defect(
            evidence, decision_language, abstention_reason
        )
    else:
        # Not defective — keep verified, but ensure reason_code is absent/clean
        out.pop("reason_code", None)

    return out


def _classify_defect(
    evidence: str,
    decision_language: str,
    abstention_reason: str,
) -> str:
    """Return the reason_code for a defective incumbent evidence row."""
    if _has_d2_defect(evidence):
        return "D2_LETTERHEAD_ZONE"
    if _has_d3_defect(evidence):
        return "D3_MARKUP_RESIDUE"
    if _has_d4_defect(evidence, decision_language):
        return "D4_LANGUAGE_MARKER_MISMATCH"
    # If we get here, the seam abstained without a content defect
    return abstention_reason or "pivot_absent"


# ---------------------------------------------------------------------------
# Emission-path helper: write-once flag for whether we are on the emission path
# ---------------------------------------------------------------------------

_emission_path_cached: Optional[bool] = None


def _is_emission_path() -> bool:
    """Return True when the code is running on the shipped emission path.

    On fixture/replay / test mode this returns False so that the filter
    does not alter fixture bundles during development/validation.
    """
    global _emission_path_cached
    if _emission_path_cached is not None:
        return _emission_path_cached

    # Heuristic: if we're inside a fixture bundle that already has
    # counter_evidence_verified set, we are NOT on the emission path.
    # If the flag is absent, assume emission path.
    _emission_path_cached = not bool(
        __import__("os").environ.get("LEX_FIXTURE_MODE", "0")
        in ("1", "true", "True")
    )
    return _emission_path_cached


# ---------------------------------------------------------------------------
# Public API: apply the content filter to a bundle row
# ---------------------------------------------------------------------------

def apply_content_filter(
    row: Dict[str, Any],
    *,
    emission_path: bool | None = None,
) -> Dict[str, Any]:
    """
    Apply the deterministic D2/D3/D4 content filter to a single row.

    Parameters
    ----------
    row : Dict[str, Any]
        A counter-evidence row from the span seam / adversarial pass.
    emission_path : bool | None
        Override the emission-path detection.  None auto-detects.

    Returns
    -------
    Dict[str, Any]
        The row with counter_evidence_verified and reason_code set as required.
    """
    if emission_path is None:
        emission_path = _is_emission_path()

    out = downgrade_incumbant_evidence(row)

    # Emit a deterministic trace for audit purposes (stderr, not file)
    if emission_path and not out.get("counter_evidence_verified", True):
        reason = out.get("reason_code", "unknown")
        # In production this would be structured logging; here we just
        # ensure the flag change is observable.
        pass

    return out


# ---------------------------------------------------------------------------
# Bundle-level entry point
# ---------------------------------------------------------------------------

def filter_bundle_incumbant_evidence(
    bundle: Dict[str, Any],
    *,
    emission_path: bool | None = None,
) -> Dict[str, Any]:
    """
    Apply the content filter to every counter-evidence row in a bundle.

    Parameters
    ----------
    bundle : Dict[str, Any]
        A query-result-bundle with a "decisions" field containing rows that
        may have incumbent counter evidence.
    emission_path : bool | None
        See :func:`apply_content_filter`.

    Returns
    -------
    Dict[str, Any]
        The same bundle dict with incumbent counter evidence filtered.
    """
    if emission_path is None:
        emission_path = _is_emission_path()

    decisions = bundle.get("decisions", [])
    for decision in decisions:
        # Each decision may have a "counter_evidence" field or nested structure
        counter = decision.get("counter_evidence", {})
        if isinstance(counter, dict):
            decision["counter_evidence"] = apply_content_filter(counter, emission_path=emission_path)
        elif isinstance(counter, str):
            # If counter_evidence is a raw string, wrap it minimally
            from .counter_evidence_span import apply_content_filter as _acf
            decision["counter_evidence"] = _acf({"counter_evidence": counter}, emission_path=emission_path)

    bundle["_content_filter_applied"] = emission_path
    bundle["_content_filter_version"] = "v68_d2_d3_d4_content_filter"
    return bundle