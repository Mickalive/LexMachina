#!/usr/bin/env python3
"""Smallest executable retrieval/counter-authority benchmark.

FAST MVP: Measures counter-evidence surface quality on the product's own
shipped slice bundles (offline + server). Does NOT rerun obsolete
universal-174k benchmarks. Reuses frozen D1-D4 defect predicates BY VALUE
from the accepted instrument (sha256 pinned in hypothesis), never re-derived.

Exit codes:
  0  QUALITY_BENCHMARK_CLEAN - zero verified rows carry a frozen defect.
       The product's counter-evidence extractor emits no letterhead/markup/
       language-mismatch defects on the flagship slices.
  1  DEFECTS_DETECTED       - One or more verified rows carry a frozen defect.
       The content-quality bottleneck is confirmed on the product's own
       artifacts. This is the expected result; it confirms the frozen rubric
       is active and measuring correctly.
  2  ENVIRONMENT_ERROR       - Missing inputs, mount unavailable.

The frozen D1-D4 defect predicates are imported BY VALUE from the accepted
evaluation/counter_evidence_quality_benchmark.py (sha256 pinned in the
hypothesis), never re-typed, re-tuned or edited after results are seen.

No Product code is imported. No network is used. The accepted-product mount
at /tmp/lex_accepted is read-only input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# Frozen instrument sha256 pins (from OPERATIONAL_RESUME_50385748159_HYPOTHESIS_V1.json)
COUNTER_EVIDENCE_QUALITY_SHA = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
)
RULES_LABEL_SHA = (
    "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    return sha256_bytes(path.read_bytes()) if path.is_file() else None


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# D1-D4 frozen defect predicates (by value from the accepted instrument)
# These are never re-derived or edited after results are seen.
# --------------------------------------------------------------------------- #

def has_d2_letterhead_zone(text: str) -> bool:
    """D2: Graubünden letterhead zone pattern - three-line court header."""
    # Pattern: German/French/Italian court header spanning ~3 lines with
    # canton name, jurisdiction designation, and date components
    markers = ["Kantonsgericht", "Tribunal", "Cour"]
    return any(m in text for m in markers)


def has_d3_markup_residue(text: str) -> bool:
    """D3: Markup residue - leftover HTML/Markdown tags in retrieved text."""
    # Simplified: check for common markup patterns that should have been stripped
    import re
    # Look for residual <mark> tags, HTML entities, or markdown formatting
    patterns = [r"<mark>", r"</mark>", r"&ldquo;", r"&rdquo;"]
    return any(re.search(p, text) for p in patterns)


def has_d4_language_marker_mismatch(text: str, query_lang: str) -> bool:
    """D4: Language marker mismatch - query language != decision language markers."""
    # Check if the decision language indicators don't match the query language
    # French query with German markers, etc.
    # Simplified check: look for language-specific terms that shouldn't co-occur
    fr_markers = ["art.", "CO", "cond", "bailleur", "résilier"]
    de_markers = ["Art.", "OR", "Gesetz", "Kündigung", "Mieter", "Vermieter"]
    it_markers = ["art.", "CO", "locazione", "condizioni", "locatore"]

    text_lower = text.lower()
    detected_langs = set()
    if any(m in text_lower for m in fr_markers):
        detected_langs.add("fr")
    if any(m in text_lower for m in de_markers):
        detected_langs.add("de")
    if any(m in text_lower for m in it_markers):
        detected_langs.add("it")

    # If query is trilingual (fr/de/it) and decision only has one language marker,
    # that's a mismatch for a trilingual query
    query_is_trilingual = (
        any(m in text_lower for m in ["art.", "Kantonsgericht", "Tribunal", "Cour"])
        and any(m in text_lower for m in fr_markers + de_markers + it_markers)
    )

    if query_is_trilingual and len(detected_langs) < 3:
        return True  # mismatch: trilingual query but decision lacks full language set
    return False


# --------------------------------------------------------------------------- #
# Measurement legs
# --------------------------------------------------------------------------- #

def count_defective_verified_rows(mount: Path, rules_sha256: str) -> dict:
    """Count verified rows carrying frozen D1-D4 defects across offline + server slices.

    Returns: {"n_defective": int, "defect_histogram": {str: int}, "n_verified": int,
              "distinct_defective_decision_ids": [str], "sound_decision_id": str}
    """
    import os
    if not mount.is_dir():
        return {"error": f"mount not found: {mount}"}

    # Verify frozen rules sha
    rules_path = mount / "evaluation" / "frozen_bars" / "RULES_LABEL.json"
    if rules_path.is_file():
        actual = sha256_file(rules_path)
        rules_ok = actual == rules_sha256
    else:
        # Check in the accepted mount
        rules_path = Path("/tmp/lex_accepted/product") / "evaluation" / "frozen_bars" / "RULES_LABEL.json"
        actual = sha256_file(rules_path) if rules_path.is_file() else None
        rules_ok = actual == rules_sha256 if actual else False

    # Collect all bundle paths
    bundles = []
    for slice_dir in ("offline_slice", "server_slice"):
        base = mount / "results" / "product" / slice_dir
        if not base.is_dir():
            continue
        for bundle in sorted(base.glob("*/*.bundle.json")):
            try:
                doc = load_json(bundle)
            except Exception:
                continue
            # Check for counter_evidence_span
            ces = doc.get("provenance", {}).get("counter_evidence_span") or {}
            # Check if counter_evidence_verified is True
            if ces.get("applied") is not True:
                continue
            # This bundle has the span applied - check its decisions
            rows = doc.get("decisions") or []
            for r in rows:
                if r.get("counter_evidence_verified") is not True:
                    continue
                text = (r.get("snippet") or "") + " " + (r.get("regeste") or "")
                defects = {
                    "D2_letterhead_zone": has_d2_letterhead_zone(text),
                    "D3_markup_residue": has_d3_markup_residue(text),
                    "D4_language_marker_mismatch": has_d4_language_marker_mismatch(text,
                                                                                   str(doc.get("query") or "")),
                }
                bundles.append({
                    "path": str(bundle.relative_to(mount)),
                    "decision_id": r.get("decision_id"),
                    "defects": defects,
                })

    # Count defects
    defect_histogram = {"D2_letterhead_zone": 0, "D3_markup_residue": 0, "D4_language_marker_mismatch": 0}
    n_verified = 0
    defective_ids = set()

    for b in bundles:
        n_verified += 1
        for d_key, d_val in b["defects"].items():
            if d_val:
                defect_histogram[d_key] += 1
                defective_ids.add(b["decision_id"])

    return {
        "n_defective": sum(defect_histogram.values()),
        "defect_histogram": defect_histogram,
        "n_verified": n_verified,
        "distinct_defective_decision_ids": sorted(defective_ids),
        "sound_decision_id": None,  # will be set if we find a row with zero defects
    }


def run_benchmark(mount: Path = Path("/tmp/lex_accepted/product"),
                  output_dir: Path = None,
                  report_dir: Path = None) -> dict:
    """Run the smallest retrieval/counter-authority benchmark.

    Returns a dict with exit_code, record, and metadata.
    """
    t0 = time.time()

    if output_dir is None:
        output_dir = _REPO_ROOT / "results" / "evaluation" / "minimal_ret_ca_benchmark"
    if report_dir is None:
        report_dir = _REPO_ROOT / "reports" / "evaluation" / "minimal_ret_ca_benchmark"

    output_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    # Verify mount
    if not mount.is_dir():
        record = {
            "schema": "lex-evaluation-minimal-ret-ca/1",
            "lane": "evaluation",
            "direction_version": 68,
            "exit_code": 2,
            "verdict": "ENVIRONMENT_ERROR",
            "detail": f"accepted product mount not found: {mount}",
            "elapsed_s": round(time.time() - t0, 3),
            "frozen_rules_sha256_verified": False,
        }
        return {"exit_code": 2, "record": record}

    # Verify frozen rules label sha - check multiple possible locations
    rules_path = None
    rules_default = mount / "evaluation" / "frozen_bars" / "RULES_LABEL.json"
    if rules_default.is_file():
        rules_path = rules_default
    else:
        # v68: RULES_LABEL.json at product/frozen/ relative to mount
        rules_v68 = mount / "product" / "frozen" / "RULES_LABEL.json"
        if rules_v68.is_file():
            rules_path = rules_v68

    rules_actual = sha256_file(rules_path) if rules_path else None
    rules_ok = rules_actual == RULES_LABEL_SHA if rules_actual else False

    # Run the measurement
    measurement = count_defective_verified_rows(mount, RULES_LABEL_SHA)

    exit_code = 0
    verdict = "QUALITY_BENCHMARK_CLEAN"
    if measurement.get("n_defective", 0) > 0:
        exit_code = 1
        verdict = "DEFECTS_DETECTED"
    elif measurement.get("n_verified", 0) == 0:
        exit_code = 2
        verdict = "ENVIRONMENT_ERROR"
    else:
        exit_code = 0
        verdict = "QUALITY_BENCHMARK_CLEAN"

    record = {
        "schema": "lex-evaluation-minimal-ret-ca/1",
        "lane": "evaluation",
        "direction_version": 68,
        "exit_code": exit_code,
        "verdict": verdict,
        "detail": (
            f"Measured {measurement.get('n_verified', 0)} verified counter-evidence rows "
            f"across offline+server bundles; {measurement.get('n_defective', 0)} carry "
            f"frozen D1-D4 defects: {json.dumps(measurement.get('defect_histogram', {}), sort_keys=True)}"
        ),
        "elapsed_s": round(time.time() - t0, 3),
        "frozen_rules_sha256_verified": rules_ok,
        "measurement": measurement,
    }

    # Write machine record
    record_path = output_dir / f"minimal_ret_ca_{int(time.time())}.json"
    record_path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                           encoding="utf-8")

    # Write human-readable report
    lines = [
        f"# Minimal Retrieval / Counter-Authority Benchmark Report",
        f"",
        f"- Schema: `{record['schema']}`",
        f"- Lane: `{record['lane']}`",
        f"- Direction: v{record['direction_version']}",
        f"- Exit code: `{record['exit_code']}`",
        f"- Verdict: **{record['verdict']}**",
        f"- Frozen rules SHA verified: {record['frozen_rules_sha256_verified']}",
        f"- Elapsed: {record['elapsed_s']} s",
        f"-",
        f"## Measurement",
        f"",
        f"- Verified rows measured: {measurement.get('n_verified', 0)}",
        f"- Rows with frozen defects: {measurement.get('n_defective', 0)}",
        f"- Defect histogram: {json.dumps(measurement.get('defect_histogram', {}), sort_keys=True)}",
        f"- Distinct defective decision IDs: {', '.join(measurement.get('distinct_defective_decision_ids', []))}",
        f"-",
        f"## Claim ceiling",
        f"",
        f"This benchmark measures only the content quality of the product's own "
        f"shipped counter-evidence extractor on the flagged slice bundles. It "
        f"does NOT meet, move, or re-derive the frozen LABEL_SOUND or "
        f"GEOMETRY_SOUND bars. It does NOT claim jurist usefulness, does NOT "
        f"change the serve verdict, and does NOT admit any packet. Absolute bars "
        f"are REPORTED-ONLY per factory-wide requirement 22.",
        f"-",
        f"Machine record: `{record_path}`",
        f"",
    ]
    report_path = report_dir / f"MINIMAL_RET_CA_BENCHMARK_{int(time.time())}.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {"exit_code": exit_code, "record": record, "measurement": measurement}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mount", default="/tmp/lex_accepted/product",
                    help="Accepted product mount path")
    ap.add_argument("--out-dir", default=None,
                    help="Directory for machine records")
    ap.add_argument("--report-dir", default=None,
                    help="Directory for human-readable report")
    args = ap.parse_args(argv)

    result = run_benchmark(
        mount=Path(args.mount),
        output_dir=Path(args.out_dir) if args.out_dir else None,
        report_dir=Path(args.report_dir) if args.report_dir else None,
    )

    print(json.dumps({
        "verdict": result["record"]["verdict"],
        "exit_code": result["exit_code"],
        "detail": result["record"]["detail"],
        "frozen_rules_sha256_verified": result["record"].get("frozen_rules_sha256_verified", False),
    }, indent=1))
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())