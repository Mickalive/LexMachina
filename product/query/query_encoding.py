"""Normalize double-encoded UTF-8 (Latin-1 mis-decoded) query text.

Why this exists
---------------
Snapshot 52695506124 committed 16 structurally valid OpenCaseLaw envelopes
whose ``params.query`` carried ``KÃ¼ndigung...`` / ``kã¼ndigung...`` instead of
``Kündigung...``.  Those double-encoded keys are inert for the canonical
pipeline, but any live request that carries such a query still emits
double-encoded upstream URLs and pollutes the content-addressed cache with
entries no clean query can ever read.

This module supplies ONE deterministic detector/normalizer shared by:

* :mod:`product.query_cache_delta_audit` (committed-delta encoding audit),
* :mod:`product.query.pipeline` (query entry point),
* :mod:`product.server` (HTTP query routes),
* :mod:`product.query.adversarial_retrieval` (answer-derived counter probes).

The rule is deliberately conservative: clean UTF-8 (including French and
Italian accents) is returned byte-identically, with ``None`` provenance, so
existing clean bundles and cache keys are unchanged.  Only a token that is
recoverable by ``latin-1 encode -> utf-8 decode`` (also after undoing the
lowercasing of a Latin-1 lead byte) is repaired.  Unrecoverable mojibake is
reported but never rewritten.
"""
from __future__ import annotations

import re
from typing import Any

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


def normalize_query(query: str) -> tuple[str, dict[str, Any] | None]:
    """Return ``(text_for_retrieval, provenance_or_None)``.

    Clean queries return the exact input and ``None`` so downstream cache keys,
    bundle bytes and frozen artifacts are unchanged.  Recoverable mojibake
    returns the repaired text plus a provenance record suitable for a bundle's
    ``provenance.query_encoding`` field.  Unrecoverable mojibake is left alone
    with an explicit ``unrepairable_mojibake`` provenance record.
    """
    if not isinstance(query, str) or not query:
        return query, None
    classification = classify_query(query)
    if classification["status"] != "mojibake":
        return query, None
    repaired = classification.get("repaired_query")
    if repaired is None:
        return query, {
            "normalized": False,
            "status": "unrepairable_mojibake",
            "markers": classification.get("markers") or [],
            "original": query,
        }
    return repaired, {
        "normalized": True,
        "encoding": "utf8_bytes_mis_decoded_as_latin1",
        "original": query,
        "repaired": repaired,
        "markers": classification.get("markers") or [],
    }


__all__ = [
    "MOJIBAKE_PAIR_RE",
    "MOJIBAKE_TOKEN_RE",
    "classify_query",
    "normalize_query",
    "repair_mojibake",
]
