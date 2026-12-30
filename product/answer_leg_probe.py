#!/usr/bin/env python3
"""Measure WHY the live sourced-answer leg degraded, on the leg's own bytes.

Why this exists
---------------
The fresh-network vertical slice of cycle 52704618253 (``product/live_slice.py``)
retrieved 158 decisions from the live OpenCaseLaw API, but its headline leg —
the **sourced generative answer** — came back ``status="degraded"``:

    provider_error = "RuntimeError: all provider attempts failed:
                      cli_error [opencode/muse-spark-1.3-contributor-free]: error:"

and the bundle's own ``product_answer_provider.provider_attempts`` already held
the sharper fact: the FIRST candidate (``opencode/mimo-v2.6-flash-free``, the
only model that answered the liveness probe) was rejected with

    "unusable model output: unexpected CJK/token corruption"

while the three fallbacks failed with an *empty* message.  Two different defects
wear the same coat, and neither can be judged from the summary string:

1. was the CJK rejection a TRUE positive (the model really emitted garbage) or
   a FALSE positive (a stray character in an otherwise good German answer)?
2. why did three dead models report ``cli_error [...]: error:`` with no message?

This probe answers (1) empirically and captures the raw bytes for (2).  It:

* rebuilds the exact prompt the shipped provider would send (same component,
  same bundle, same packing);
* runs ONE live answer attempt through the product's own runner
  (``product/query/answer_provider.py`` - the seam the bundle names);
* records the raw output, every CJK hit with its context, the component's own
  ``_output_quality_error`` verdict BEFORE and AFTER a candidate repair
  (strip CJK/token garbage), and the parsed citation set;
* never writes a bundle, never touches geometry/ranks/clusters/relations, and
  never claims the original attempt's bytes - it claims only what it measured.

It is a measurement instrument: it takes no side in the "reject vs repair"
decision, it publishes both verdicts side by side.

Usage
-----
    python3 product/answer_leg_probe.py \
        --bundle results/product/live_slice/CYCLE_52704618253_bundle.json \
        --run-id CYCLE_52704618253 \
        --out results/product/answer_leg/CYCLE_52704618253_answer_leg_probe.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Same bootstrap the shipped pipeline uses, so the probe imports the SAME
# component the live leg imported (not a second copy on sys.path).
for _p in (REPO_ROOT / "frontier" / "frontier-query-retrieval",
           REPO_ROOT / "frontier" / "frontier-generative-audit"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

SCHEMA = "product-answer-leg-probe/1"
# Byte-identical range to the component's gate (``_output_quality_error``):
# U+3400-U+9FFF.  Kept as escapes so the probe can never drift by typography.
CJK_RE = re.compile("[\\u3400-\\u9fff]")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cjk_hits(text: str, *, context: int = 40, limit: int = 20) -> list[dict[str, Any]]:
    """Every CJK/token hit with its surrounding context (capped at ``limit``)."""
    hits: list[dict[str, Any]] = []
    for match in CJK_RE.finditer(text or ""):
        if len(hits) >= limit:
            break
        start = max(0, match.start() - context)
        end = min(len(text), match.end() + context)
        hits.append({
            "index": match.start(),
            "char": match.group(),
            "ord": ord(match.group()),
            "context": text[start:end].replace("\n", " "),
        })
    return hits


def strip_cjk(text: str) -> tuple[str, int]:
    """Drop CJK/token-garbage characters and return ``(repaired, removed)``."""
    cleaned, removed = CJK_RE.subn("", text or "")
    return cleaned, removed


def build_probe() -> dict[str, Any]:
    """Import the component + product seams lazily (heavy stack stays out of import)."""
    from generative_audit.integration_contract import from_product_bundle
    from generative_audit.provider import Provider, _output_quality_error
    from product.query.answer_provider import run_cli

    return {
        "from_product_bundle": from_product_bundle,
        "Provider": Provider,
        "quality_error": _output_quality_error,
        "run_cli": run_cli,
    }


def probe(bundle_path: Path, *, model: str | None, timeout_s: float,
          max_chars: int) -> dict[str, Any]:
    seams = build_probe()
    product_bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    query = str(product_bundle.get("query") or "")
    component_bundle = seams["from_product_bundle"](product_bundle)

    provider = seams["Provider"](
        model=model or "opencode/mimo-v2.6-flash-free",
        fixture_mode=False,
        runner=lambda *_a, **_k: "",  # never used; build_prompt is pure
        timeout=timeout_s,
    )
    prompt = provider.build_prompt(component_bundle)

    record: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": _now(),
        "bundle_ref": str(bundle_path),
        "query": query,
        "n_decisions_in_bundle": len(product_bundle.get("decisions") or []),
        "model": provider.model,
        "prompt_chars": len(prompt),
        "per_model_timeout_s": float(timeout_s),
    }

    started = time.time()
    try:
        raw = seams["run_cli"](prompt, provider.model, timeout_s)
    except Exception as exc:  # noqa: BLE001 - the failure IS the measurement
        record.update({
            "attempt": {
                "ok": False,
                "elapsed_s": round(time.time() - started, 3),
                "error": f"{type(exc).__name__}: {exc}",
            },
        })
        return record
    record["attempt"] = {
        "ok": True,
        "elapsed_s": round(time.time() - started, 3),
        "output_chars": len(raw),
    }

    # --- the component's own gate, exactly where it fires -------------------
    # _parse_output() -> _output_quality_error(result.answer, query); reproduce
    # both so the probe measures the SAME decision the shipped leg made.
    try:
        parsed = provider._parse_output(raw, component_bundle, model_used=provider.model)
        answer_text = parsed.answer
        cited = list(parsed.cited_decision_ids)
        parse_error = None
    except Exception as exc:  # noqa: BLE001
        answer_text, cited, parse_error = raw, [], f"{type(exc).__name__}: {exc}"

    quality_before = seams["quality_error"](answer_text, query)
    repaired, removed = strip_cjk(answer_text)
    quality_after = seams["quality_error"](repaired, query)

    hits = cjk_hits(answer_text)
    record.update({
        "answer_text_chars": len(answer_text),
        "cjk": {
            "count": len(CJK_RE.findall(answer_text)),
            "hits": hits,
        },
        "component_verdict": {
            "before_repair": quality_before,
            "after_repair": quality_after,
            "would_have_been_accepted_after_repair": quality_after is None,
        },
        "repair": {
            "method": "strip CJK/token-garbage characters in place",
            "chars_removed": removed,
            "chars_after": len(repaired),
        },
        "parse": {
            "error": parse_error,
            "n_cited": len(cited),
            "cited_decision_ids": cited[:20],
        },
        "measurement_scope": (
            "ONE fresh live attempt on the bundle named above; it does not "
            "reproduce or restate the original attempt's bytes, it measures "
            "today's behaviour of the same leg"
        ),
    })
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundle", required=True, help="product bundle to re-ask")
    ap.add_argument("--model", default=None, help="answer model (default: first candidate)")
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--max-chars", type=int, default=4000)
    ap.add_argument("--run-id", default=None, help="stamped into the artifact name")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    bundle_path = Path(args.bundle)
    if not bundle_path.is_absolute():
        bundle_path = REPO_ROOT / bundle_path
    if not bundle_path.is_file():
        print(f"[fail] no bundle at {bundle_path}", file=sys.stderr)
        return 2

    record = probe(bundle_path, model=args.model, timeout_s=args.timeout,
                   max_chars=args.max_chars)
    record["run_id"] = args.run_id

    out = Path(args.out) if args.out else (
        REPO_ROOT / "results" / "product" / "answer_leg"
        / f"{args.run_id or bundle_path.stem}_answer_leg_probe.json"
    )
    if not out.is_absolute():
        out = REPO_ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                   encoding="utf-8")

    attempt = record.get("attempt") or {}
    verdict = record.get("component_verdict") or {}
    print(f"[ok] -> {out}")
    print(f"    attempt ok={attempt.get('ok')} elapsed_s={attempt.get('elapsed_s')}")
    print(f"    cjk_count={(record.get('cjk') or {}).get('count')}")
    print(f"    verdict before={verdict.get('before_repair')!r}")
    print(f"    verdict after ={verdict.get('after_repair')!r}")
    return 0 if attempt.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
