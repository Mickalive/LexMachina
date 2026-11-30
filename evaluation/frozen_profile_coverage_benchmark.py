#!/usr/bin/env python3
"""Frozen-anchor profile coverage over the SHIPPED query set (FAST-MVP benchmark).

WHAT THIS IS
------------
A freeze-first, dependency-free instrument that closes two evaluation-owned gaps
in factory direction v68 in one executable record:

1. ORDERED ITEM (2) PRECONDITION re-adjudication at the CURRENT accepted product
   head.  Only the precondition half runs: ``precondition_gate`` is imported BY
   VALUE from the accepted byte-pinned instrument
   ``evaluation.post_repair_family_ca_falsifier`` and called with this run's
   hypothesis.  The scoring/falsification half of that instrument is NOT
   executed and the standing falsification is NOT re-run (ordered item (5)).

2. THE FROZEN-RULES PROFILE COVERAGE GAP, transferred to this lane by Core
   Product's ACCEPTED reports as "evaluation-lane freeze scope".  The prose
   disclosure becomes an executable measurement: for every shipped query the
   committed ``resolve_anchor_profile`` is re-run on the committed inputs, the
   outcome is compared as a SET RELATION with the profile already recorded in the
   bundles' own provenance, the coverage-hole class is computed by a mechanical
   token-overlap test declared in the frozen hypothesis, and the counter-authority
   span-selection cost of each hole is read from committed provenance.

WHAT IT DELIBERATELY DOES NOT DO
--------------------------------
* It never decides which anchor profile a query SHOULD have.  Legal correctness
  of a profile assignment is not measured here and no such claim is made.
* It never edits, re-derives, re-tunes or "clarifies" the frozen rubric, a bar,
  a threshold, a predicate, a tokeniser, a stoplist or a verdict contract.
* It never asserts that any decision IS supporting, contrary or limiting.
* It never re-runs the standing falsification or scores packet-of-record
  39319405429, and it issues no serve verdict.
* No network call of any kind is made.  No universal-174k benchmark is rerun.

REUSE-FIRST (hash-verified import, no re-implementation)
--------------------------------------------------------
* ``product.query.counter_anchor.resolve_anchor_profile`` / ``load_frozen_rules``
  / ``_normalize_query``  - loaded from the ACCEPTED product mount by file path
  (the package ``__init__`` pulls numpy, so the module is loaded directly and the
  resulting behaviour is byte-identical to Product's own call).
* ``evaluation.post_repair_family_ca_falsifier.precondition_gate`` - the accepted
  item-(2) set-relation adjudicator, imported by value.
* ``evaluation.frozen_bars.RULES_LABEL.json`` (sha 4457e971...) - read for its
  ``question_anchors`` INPUT block and its ``rubric.scored_statuses`` vocabulary.

Exit codes (frozen in the hypothesis)
-------------------------------------
  0  PROFILE_COVERAGE_NO_GAP_DETECTED / PARTIAL_OR_UNEXPECTED
  1  PROFILE_COVERAGE_GAP_CONFIRMED / RESOLUTION_NOT_REPRODUCIBLE
  2  NOT_MEASURED_VACUOUS (pin drift, control failure, unreadable population)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import post_repair_family_ca_falsifier as PRF  # noqa: E402

SCHEMA = "lex-evaluation-frozen-profile-coverage-benchmark/1"

#: Disclosed post-execution instrument patch. The freeze record binds the
#: hypothesis digest, not the instrument digest, and this repository's rule is
#: that a discovered instrument DEFECT is repaired transparently rather than
#: reported as a measurement of the product. Nothing in the frozen spec changed.
INSTRUMENT_PATCH_1 = (
    "PATCH 1 (discovered AFTER freeze-first execution began, disclosed verbatim): the "
    "first execution of this instrument returned NOT_MEASURED_VACUOUS with exactly one "
    "failing pin check, 'repo:repo:evaluation/frozen_bars/RULES_LABEL.json -> actual "
    "None'. The defect was in the pin VERIFIER's path construction only: keys of the "
    "form 'repo:<relpath>' were joined to REPO_ROOT with the 'repo:' prefix still "
    "attached, so the file was never found and could never match. Controls C1-C5, which "
    "compute the same two rubric digests through independent correct paths, all held in "
    "that same execution (C1 observed repo==mount==4457e971...). The repair strips the "
    "prefix. NO expected digest, threshold, predicate, control, population member, "
    "family member, success rule, verdict vocabulary, precedence or verdict mapping was "
    "edited; no frozen file was edited; the hypothesis digest bound by the freeze record "
    "is unchanged. The pre-patch NOT_MEASURED_VACUOUS record is preserved at "
    "results/evaluation/frozen_profile_coverage_benchmark/46351043072.attempt1_vacuous.json "
    "and is reported as a negative result about the instrument, not about the product.")
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/frozen_profile_coverage_benchmark"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_VACUOUS = 2

MOUNT_COUNTER_ANCHOR = Path("product/query/counter_anchor.py")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mount_head(mount: Path) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(mount), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30)
        return p.stdout.strip() or None
    except Exception:
        return None


def numeric_environment() -> dict:
    env = {"python": platform.python_version(), "platform": platform.platform()}
    for mod in ("numpy", "scipy", "sklearn"):
        try:
            m = __import__(mod)
            env[mod] = getattr(m, "__version__", "unknown")
        except Exception:
            env[mod] = "NOT_IMPORTABLE"
    env["pytest"] = "PRESENT" if _has_pytest() else "ABSENT"
    env["thread_env"] = {k: os.environ.get(k) for k in
                         ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    return env


def _has_pytest() -> bool:
    import importlib.util
    return importlib.util.find_spec("pytest") is not None


def load_frozen(hypothesis_relpath: str, freeze_relpath: str) -> tuple[dict, dict, dict]:
    hyp = json.loads((REPO_ROOT / hypothesis_relpath).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / freeze_relpath).read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])
    return hyp, freeze, {"scored_statuses": scored, "rules_doc": rules}


def verify_pins(hyp: dict, freeze: dict | None = None) -> dict:
    """Re-hash every frozen input, the mount head and every population member."""
    rows: list[dict] = []
    ok = True
    pop = hyp["profile_population_FROZEN"]
    mount = Path(pop["product_mount"])

    def check(label: str, path: Path, expected: str) -> None:
        nonlocal ok
        actual = sha256_file(path) if path.is_file() else None
        match = actual == expected
        ok = ok and match
        rows.append({"input": label, "path": str(path), "expected": expected,
                     "actual": actual, "match": match})

    for rel, expected in (hyp.get("frozen_inputs_REPORTED_ONLY") or {}).items():
        if rel.startswith("mount:"):
            check(f"mount:{rel[6:]}", mount / rel[6:], expected)
        elif rel.startswith("repo:"):
            # NOTE (defect PATCH 1, post-execution, disclosed): the pre-patch
            # version of this branch passed the FULL key ("repo:evaluation/...")
            # as a filesystem path, so the repo rubric pin could never match and
            # every run was forced to NOT_MEASURED_VACUOUS. Only path handling
            # changed; the expected digest, the control predicate C1 and every
            # frozen value are untouched.
            check(f"repo:{rel[5:]}", REPO_ROOT / rel[5:], expected)
        else:
            check(f"repo:{rel}", REPO_ROOT / rel, expected)

    head = mount_head(mount)
    head_ok = head == pop["expected_product_mount_head"]
    ok = ok and head_ok
    rows.append({"input": "mount_head", "path": str(mount),
                 "expected": pop["expected_product_mount_head"],
                 "actual": head, "match": head_ok})

    for b in pop["bundles"]:
        check(f"population_bundle:{b['label'] if 'label' in b else b['path']}",
              mount / b["path"], b["sha256"])

    # item-(2) baseline flagship family must be byte-unchanged (append-only)
    for rel, expected in ((hyp.get("frozen_probe_family_FROZEN") or {})
                          .get("members_sha256") or {}).items():
        check(f"baseline_family:{rel}", mount / rel, expected)

    # the two claim sources quoted verbatim in the hypothesis, pinned at freeze
    for rel, expected in ((freeze or {}).get("expected_pins_before_execution") or {}).items():
        if rel.startswith("mount:/") or rel == "repo:evaluation/frozen_bars/RULES_LABEL.json":
            continue  # covered above (head / rubric)
        if rel.startswith("mount:"):
            check(f"freeze_pin:{rel[6:]}", mount / rel[6:], expected)

    return {"all_match": ok, "checks": rows}


# --------------------------------------------------------------------------- #
# product resolver, loaded by file path from the accepted mount
# --------------------------------------------------------------------------- #
def load_product_resolver(mount: Path) -> dict:
    """Load product.query.counter_anchor WITHOUT importing the package __init__.

    ``product/query/__init__.py`` imports the numpy-backed pipeline; loading the
    module file directly keeps this benchmark stdlib-only while executing
    byte-identical Product code (REPO_ROOT inside the module resolves to the
    mount, so its own frozen-rules path and re-hash gate still apply).
    """
    path = mount / MOUNT_COUNTER_ANCHOR
    name = "lex_mount_counter_anchor"
    if name in sys.modules:
        mod = sys.modules[name]
        if Path(getattr(mod, "__file__", "")) == path:
            return _resolver_api(mod, path)
    spec = __import__("importlib.util").util.spec_from_file_location(name, path)
    mod = __import__("importlib.util").util.module_from_spec(spec)
    sys.modules[name] = mod
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return _resolver_api(mod, path)


def _resolver_api(mod: types.ModuleType, path: Path) -> dict:
    return {
        "module": mod,
        "path": path,
        "sha256": sha256_file(path),
        "load_frozen_rules": mod.load_frozen_rules,
        "resolve_anchor_profile": mod.resolve_anchor_profile,
        "normalize": mod._normalize_query,
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(hyp: dict, rules: Any, api: dict, mount: Path) -> dict:
    scored: list[dict] = []
    rules_sha_repo = sha256_file(REPO_ROOT / RULES_LABEL_RELPATH)
    rules_sha_mount = sha256_file(mount / "product/frozen/RULES_LABEL.json")
    expected = "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"
    scored.append({
        "control": "C1_frozen_rubric_sha",
        "holds": rules_sha_repo == expected and rules_sha_mount == expected,
        "observed": {"repo": rules_sha_repo, "mount": rules_sha_mount,
                     "expected": expected}})

    r2 = api["resolve_anchor_profile"](rules, qid="fr-bail-entretien")
    scored.append({"control": "C2_resolver_is_non_vacuous_on_a_frozen_key",
                   "holds": r2 is not None,
                   "observed": {"resolved": bool(r2)}})

    r3 = api["resolve_anchor_profile"](rules, query="quantum chromodynamics xyzzy")
    scored.append({"control": "C3_resolver_never_invents_a_profile",
                   "holds": r3 is None,
                   "observed": {"resolved": bool(r3)}})

    triple = (None, "Un accident de travail selon l'art. 320 CO ?", "fr")
    a = api["resolve_anchor_profile"](rules, qid=triple[0], query=triple[1], language=triple[2])
    b = api["resolve_anchor_profile"](rules, qid=triple[0], query=triple[1], language=triple[2])
    scored.append({"control": "C4_resolution_is_deterministic",
                   "holds": a is b or (a is None and b is None) or a == b,
                   "observed": {"run1": a is not None, "run2": b is not None,
                                "identical": (a is None and b is None) or a == b}})

    unreadable = [e["path"] for e in hyp["profile_population_FROZEN"]["bundles"]
                  if not (mount / e["path"]).is_file()]
    scored.append({"control": "C5_shipped_queries_are_read_from_bytes_not_typed",
                   "holds": not unreadable,
                   "observed": {"n_bundles": len(hyp["profile_population_FROZEN"]["bundles"]),
                                "unreadable": unreadable}})

    return {"battery": scored, "all_hold": all(c["holds"] for c in scored)}


# --------------------------------------------------------------------------- #
# half 1: profile coverage over the shipped query set
# --------------------------------------------------------------------------- #
def _role_slug(path: str) -> str:
    return path.split("/")[-1].replace(".bundle.json", "")


def profile_coverage(hyp: dict, api: dict, rules: Any, mount: Path) -> dict:
    pop = hyp["profile_population_FROZEN"]
    frozen_queries = pop["queries_FROZEN"]
    legal_areas = pop["frozen_anchor_legal_area_FROZEN"]

    # group the population by slug, reading query + recorded provenance from BYTES
    by_slug: dict[str, list[dict]] = {}
    for entry in pop["bundles"]:
        # grouping key is the FROZEN slug field, cross-checked against the path
        slug = entry.get("slug") or _role_slug(entry["path"])
        assert slug == _role_slug(entry["path"]), (
            f"population entry {entry['path']} disagrees with its frozen slug {slug}")
        doc = json.loads((mount / entry["path"]).read_text(encoding="utf-8"))
        ces = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
        by_slug.setdefault(slug, []).append({
            "path": entry["path"],
            "sha256": entry["sha256"],
            "query": doc.get("query"),
            "qid": doc.get("qid") or doc.get("query_id"),
            "recorded_anchor_profile": ces.get("anchor_profile"),
            "recorded_reason": ces.get("reason"),
            "recorded_content_filter_leg": ces.get("content_filter_leg"),
            "n_candidates": ces.get("n_candidates"),
            "n_selected": ces.get("n_selected"),
            "n_downgraded": ces.get("n_downgraded"),
            "n_incumbent_downgraded": ces.get("n_incumbent_downgraded"),
            "n_abstained": ces.get("n_abstained"),
            "n_decisions": len(doc.get("decisions") or []),
            "n_scored_counter_rows_observed": sum(
                1 for d in (doc.get("decisions") or [])
                if str(d.get("counter_status") or "") in _scored(hyp)),
        })

    per_slug: list[dict] = []
    query_disagreements: list[dict] = []
    for slug in sorted(by_slug):
        rows = by_slug[slug]
        queries = {r["query"] for r in rows}
        qids = {r["qid"] for r in rows}
        if len(queries) != 1:
            query_disagreements.append({"slug": slug, "queries": sorted(str(q) for q in queries)})
            continue
        query = next(iter(queries))
        frozen_query = frozen_queries.get(slug)
        if query != frozen_query:
            query_disagreements.append({"slug": slug, "frozen_query": frozen_query,
                                        "observed_query": query})
            continue

        qid = next(iter(qids))
        resolved = api["resolve_anchor_profile"](rules, qid=qid, query=str(query))
        prof_key = None
        if resolved is not None:
            anchors = getattr(rules, "anchors", {}) or {}
            prof_key = next((k for k, v in anchors.items() if v is resolved), None)

        recorded = sorted({str(r["recorded_anchor_profile"]) for r in rows})
        recomputed = [prof_key] if prof_key is not None else [None]
        agree = recorded == [str(x) if x is not None else "None" for x in recomputed]

        q_tokens = set(api["normalize"](str(query)))
        if resolved is None:
            class_id = "UNRESOLVED"
            legal_area = None
            legal_tokens: list[str] = []
            legal_overlap = 0
            domain_overlap = 0
        else:
            legal_area = str(resolved.get("legal_area") or "")
            legal_tokens = sorted(set(api["normalize"](legal_area)))
            legal_overlap = len(q_tokens & set(legal_tokens))
            dom_tokens: set[str] = set()
            for anchor in (resolved.get("domain") or []):
                dom_tokens.update(api["normalize"](str(anchor)))
            domain_overlap = len(q_tokens & dom_tokens)
            if not legal_area.strip():
                class_id = "INDETERMINATE_NO_LEGAL_AREA"
            elif legal_overlap == 0:
                class_id = "ZERO_LEGAL_AREA_OVERLAP"
            else:
                class_id = "COVERED"

        reasons = sorted({str(r["recorded_reason"]) for r in rows if r["recorded_reason"]})
        legs = sorted({str(r["recorded_content_filter_leg"])
                       for r in rows if r["recorded_content_filter_leg"]})
        per_slug.append({
            "slug": slug,
            "n_bundles": len(rows),
            "query": query,
            "qid": qid,
            "recomputed_anchor_profile": prof_key,
            "recorded_anchor_profiles": recorded,
            "resolution_reproduces_recorded_provenance": agree,
            "coverage_class": class_id,
            "is_coverage_hole": class_id in ("UNRESOLVED", "ZERO_LEGAL_AREA_OVERLAP"),
            "resolved_profile_declared_legal_area": legal_area,
            "resolved_profile_legal_area_tokens": legal_tokens,
            "legal_area_token_overlap": legal_overlap,
            "domain_token_overlap": domain_overlap,
            "recorded_reasons": reasons,
            "recorded_content_filter_legs": legs,
            "downstream_cost_REPORT_ONLY": {
                "n_candidates_total": sum(r["n_candidates"] or 0 for r in rows),
                "n_selected_total": sum(r["n_selected"] or 0 for r in rows),
                "n_downgraded_total": sum(r["n_downgraded"] or 0 for r in rows),
                "n_incumbent_downgraded_total": sum(
                    r["n_incumbent_downgraded"] or 0 for r in rows),
                "n_abstained_total": sum(r["n_abstained"] or 0 for r in rows),
                "n_scored_counter_rows_observed": sum(
                    r["n_scored_counter_rows_observed"] for r in rows),
                "span_selection_never_ran": (
                    "no_frozen_anchor_profile_for_query" in reasons
                    and all((r["n_candidates"] or 0) == 0 for r in rows)),
            },
            "bundles": rows,
        })

    observed_holes = sorted(s["slug"] for s in per_slug if s["is_coverage_hole"])
    disclosed = sorted(hyp["product_profile_gap_claim_FROZEN"].get("disclosed_hole_set")
                       or ["business-judgment-rule", "petty-theft-dismissal"])
    hole_minus_disclosed = sorted(set(observed_holes) - set(disclosed))
    disclosed_minus_hole = sorted(set(disclosed) - set(observed_holes))

    unresolved = [s["slug"] for s in per_slug if s["coverage_class"] == "UNRESOLVED"]
    zero_overlap = [s["slug"] for s in per_slug
                    if s["coverage_class"] == "ZERO_LEGAL_AREA_OVERLAP"]
    indeterminate = [s["slug"] for s in per_slug
                     if s["coverage_class"] == "INDETERMINATE_NO_LEGAL_AREA"]
    covered = [s["slug"] for s in per_slug if s["coverage_class"] == "COVERED"]

    h1 = all(s["resolution_reproduces_recorded_provenance"] for s in per_slug) \
        and not query_disagreements
    h2 = not unresolved
    h3 = not hole_minus_disclosed and not disclosed_minus_hole
    h4 = all(s["downstream_cost_REPORT_ONLY"]["span_selection_never_ran"]
             for s in per_slug if s["coverage_class"] == "UNRESOLVED")

    return {
        "frozen_query_set": frozen_queries,
        "frozen_anchor_keys": pop["frozen_anchor_keys_FROZEN"],
        "frozen_anchor_legal_area": legal_areas,
        "frozen_anchor_expected_languages": pop["frozen_anchor_expected_languages_FROZEN"],
        "per_slug": per_slug,
        "query_disagreements": query_disagreements,
        "set_relations_REQUIREMENT_16": {
            "n_shipped_queries": len(per_slug),
            "n_frozen_anchor_keys": len(pop["frozen_anchor_keys_FROZEN"]),
            "shipped_slug_set": sorted(by_slug),
            "frozen_anchor_key_set": pop["frozen_anchor_keys_FROZEN"],
            "slug_equals_anchor_key_intersection": sorted(
                set(by_slug) & set(pop["frozen_anchor_keys_FROZEN"])),
            "shipped_only": sorted(set(by_slug) - set(pop["frozen_anchor_keys_FROZEN"])),
            "anchors_only": sorted(set(pop["frozen_anchor_keys_FROZEN"]) - set(by_slug)),
            "coverage_class_partition": {
                "COVERED": covered,
                "INDETERMINATE_NO_LEGAL_AREA": indeterminate,
                "ZERO_LEGAL_AREA_OVERLAP": zero_overlap,
                "UNRESOLVED": unresolved,
            },
            "never_cardinality_only": (
                "every slug is published with its query, its recomputed resolution, its recorded "
                "resolution, its coverage class and its overlap counts; class lists, not counts, "
                "decide H2/H3"),
        },
        "disclosed_hole_set_PRODUCT": disclosed,
        "observed_hole_set_THIS_RUN": observed_holes,
        "hole_minus_disclosed": hole_minus_disclosed,
        "disclosed_minus_hole": disclosed_minus_hole,
        "hypothesis_checks": {
            "H1_recomputed_resolution_reproduces_recorded_provenance": h1,
            "H2_every_shipped_query_resolves_to_a_frozen_profile": h2,
            "H3_the_coverage_hole_is_exactly_the_disclosed_two": h3,
            "H4_coverage_hole_has_a_measured_counter_authority_cost": h4,
        },
    }


def _scored(hyp: dict) -> set[str]:
    # vocabulary read from the frozen rubric by load_frozen; kept here as a
    # module-level cache so the observed-row count uses the FROZEN statuses only
    return _SCORED


_SCORED: set[str] = set()


# --------------------------------------------------------------------------- #
# assembly
# --------------------------------------------------------------------------- #
def evaluate(run_id: str, hypothesis_relpath: str, freeze_relpath: str) -> dict:
    global _SCORED
    hyp, freeze, bundle = load_frozen(hypothesis_relpath, freeze_relpath)
    _SCORED = {str(s).strip().lower() for s in bundle["scored_statuses"]}
    hpath = REPO_ROOT / hypothesis_relpath
    fpath = REPO_ROOT / freeze_relpath
    hyp_sha = sha256_file(hpath)
    freeze_sha = sha256_file(fpath)
    mount = Path(hyp["profile_population_FROZEN"]["product_mount"])

    consistency = {
        "hypothesis_sha_matches_freeze_record":
            hyp_sha == freeze.get("hypothesis_sha256_at_freeze"),
        "frozen_rubric_sha_matches_hypothesis":
            sha256_file(REPO_ROOT / RULES_LABEL_RELPATH)
            == hyp["frozen_inputs_REPORTED_ONLY"]["repo:evaluation/frozen_bars/RULES_LABEL.json"],
    }

    api = load_product_resolver(mount)
    rules, rules_sha = api["load_frozen_rules"]()
    rules_digest_ok = rules_sha == "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608"

    pins_before = verify_pins(hyp, freeze)
    ctrl = controls(hyp, rules, api, mount)

    # half 1: profile coverage (the evaluation-owned transferred item)
    coverage = profile_coverage(hyp, api, rules, mount)

    # half 2: ordered item (2) PRECONDITION only (accepted instrument, by value)
    precondition = PRF.precondition_gate(hyp, mount)

    pins_after = verify_pins(hyp, freeze)

    vacuous_reasons: list[str] = []
    if not all(consistency.values()):
        vacuous_reasons.append("freeze/predicate digest inconsistency")
    if not rules_digest_ok:
        vacuous_reasons.append("component re-hash of the frozen rubric mismatch")
    if not pins_before["all_match"]:
        vacuous_reasons.append("input pin drift before execution")
    if not pins_after["all_match"]:
        vacuous_reasons.append("input pin drift after execution")
    if not ctrl["all_hold"]:
        vacuous_reasons.append("control failure")
    if coverage["query_disagreements"]:
        vacuous_reasons.append("a shipped slug's bundles disagree on the query string")

    h = coverage["hypothesis_checks"]
    if vacuous_reasons:
        verdict, code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    elif not h["H1_recomputed_resolution_reproduces_recorded_provenance"]:
        verdict, code = "RESOLUTION_NOT_REPRODUCIBLE", EXIT_FALSIFIED
    elif (coverage["observed_hole_set_THIS_RUN"]):
        verdict, code = "PROFILE_COVERAGE_GAP_CONFIRMED", EXIT_FALSIFIED
    elif all(s["coverage_class"] == "COVERED" for s in coverage["per_slug"]):
        verdict, code = "PROFILE_COVERAGE_NO_GAP_DETECTED", EXIT_OK
    else:
        verdict, code = "PARTIAL_OR_UNEXPECTED", EXIT_OK

    success = hyp["success_rule_FROZEN_REPORT_ONLY"]
    success_measured = {
        "coverage_complete": all(
            s["coverage_class"] == "COVERED" for s in coverage["per_slug"]),
        "no_zero_yield_from_missing_profile": all(
            s["downstream_cost_REPORT_ONLY"]["n_candidates_total"] > 0
            or s["coverage_class"] != "UNRESOLVED"
            for s in coverage["per_slug"]),
        "per_slug_coverage_class": {
            s["slug"]: s["coverage_class"] for s in coverage["per_slug"]},
        "note": success["note"],
    }

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": run_id,
        "direction_version": hyp["direction_version"],
        "fast_mvp_directive": hyp["fast_mvp_directive"],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entry_point": hyp["entry_point"],
        "verdict": verdict,
        "exit_code": code,
        "vacuous_reasons": vacuous_reasons,
        "hypothesis": {"path": hypothesis_relpath, "sha256": hyp_sha},
        "freeze_record": {"path": freeze_relpath, "sha256": freeze_sha},
        "instrument": {"path": "evaluation/frozen_profile_coverage_benchmark.py",
                       "sha256": sha256_file(Path(__file__))},
        "consistency": consistency,
        "product_mount": str(mount),
        "product_mount_head": mount_head(mount),
        "product_accepted_cycle": hyp["profile_population_FROZEN"][
            "expected_product_accepted_cycle"],
        "product_acceptance_both_halves": hyp["product_claim_FROZEN"][
            "both_halves_of_requirement_4_at_freeze"],
        "product_state_pointer_lag": hyp["population_FROZEN"][
            "expected_product_accepted_cycle_note"],
        "product_resolver": {
            "loaded_from": str(api["path"]),
            "sha256": api["sha256"],
            "frozen_rules_sha256": rules_sha,
            "frozen_anchor_keys": sorted((getattr(rules, "anchors", {}) or {}).keys()),
            "load_method": "importlib file-path load (product/query/__init__.py imports numpy)",
        },
        "hypothesis_checks": {**h, "H5_controls_all_hold": ctrl["all_hold"],
                              "H6_pins_identical_before_after":
                                  pins_before["all_match"] and pins_after["all_match"]},
        "profile_coverage": coverage,
        "item_2_precondition": precondition,
        "item_2_status": precondition["item_2_full_protocol_status"],
        "item_2_leg_status": precondition["item_2_leg_status"],
        "success_criteria_REPORT_ONLY": success_measured,
        "product_profile_gap_claim_TESTED": hyp["product_profile_gap_claim_FROZEN"],
        "controls": ctrl,
        "pins_before_execution": pins_before,
        "pins_after_execution": pins_after,
        "item_2_baselines_REFERENCE": hyp["item_2_baselines_REFERENCE"],
        "claim_ceiling": hyp["claim_ceiling"],
        "ordered_work_status": {
            "item_1_correction_of_record": (
                "DISCHARGED (accepted cycle 40133253347); not re-run, not touched"),
            "item_2_conditional_remeasure": precondition["item_2_full_protocol_status"],
            "item_2_leg_half": precondition["item_2_leg_status"],
            "item_3_standing_falsification_record": (
                "UNCHANGED; benchmark of record PRODUCT_FALSIFIED on packet-of-record "
                "39319405429 still stands; NOT re-run by this instrument"),
            "item_4_non_blocking_required_fixes_of_CYCLE_39965089504": (
                "reported wherever this lane quotes those counts, never silently"),
            "item_5_no_zero_delta_rederivation": (
                "this cycle is NOT a re-derivation: the population, head and claim sources are "
                "NEW (mount head 7be4480ed / accepted cycle 40284658455) and the profile-coverage "
                "measurement has never been executed in this lane before"),
            "item_6_product_transferred_profile_gap": (
                "MEASURED HERE - the frozen-rules profile coverage gap Core Product marked "
                "'evaluation-lane freeze scope' is now an executable frozen measurement with "
                "controls, a verdict vocabulary and a committed result"),
        },
        "packet_admitted": False,
        "machine_gate_ready": False,
        "human_gate_ready": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "no_new_thresholds": True,
        "no_174k_benchmark_rerun": True,
        "instrument_defect_and_patch_VERBATIM": INSTRUMENT_PATCH_1,
        "attempt_1_record": "results/evaluation/frozen_profile_coverage_benchmark/"
                             "46351043072.attempt1_vacuous.json (NOT_MEASURED_VACUOUS, exit 2, "
                             "cause: the repo-pin path-label defect described in "
                             "instrument_defect_and_patch_VERBATIM) - PRESERVED as a negative "
                             "result, never deleted or overwritten",
        "no_network_calls": True,
        "standing_falsification_untouched": True,
        "packet_of_record_not_scored": "39319405429",
        "numeric_environment": numeric_environment(),
    }


def write_report(rec: dict, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    p = report_dir / f"FROZEN_PROFILE_COVERAGE_BENCHMARK_{rec['run_id']}.md"
    cov = rec["profile_coverage"]
    sr = cov["set_relations_REQUIREMENT_16"]
    lines = [
        f"# Frozen-anchor profile coverage benchmark — run {rec['run_id']}",
        "",
        f"- Verdict: **{rec['verdict']}** (exit {rec['exit_code']})",
        f"- Direction: v{rec['direction_version']} (evaluation), FAST MVP MODE",
        f"- Product mount head: `{rec['product_mount_head']}` "
        f"(accepted cycle {rec['product_accepted_cycle']})",
        f"- {rec['product_acceptance_both_halves']}",
        f"- Ordered item (2) precondition: **{rec['item_2_status']}**",
        f"- Ordered item (2) leg half: **{rec['item_2_leg_status']}**",
        "",
        "## 1. Profile coverage over the shipped query set",
        "",
        "Claim under test (verbatim, Core Product's own disclosure):",
        "",
        f"> {rec['product_profile_gap_claim_TESTED']['claim_string']}",
        "",
        f"Source: {rec['product_profile_gap_claim_TESTED']['claim_source']}",
        "",
        "Transfer: "
        f"\"{rec['product_profile_gap_claim_TESTED']['transfer_sentence']}\"",
        "",
        "| slug | n bundles | recomputed profile | recorded profile | reproduces | "
        "coverage class | legal_area overlap | domain overlap |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in cov["per_slug"]:
        lines.append(
            f"| {s['slug']} | {s['n_bundles']} | `{s['recomputed_anchor_profile']}` | "
            f"`{s['recorded_anchor_profiles']}` | {s['resolution_reproduces_recorded_provenance']} | "
            f"**{s['coverage_class']}** | {s['legal_area_token_overlap']} | "
            f"{s['domain_token_overlap']} |")
    lines += [
        "",
        f"- Observed hole set (this run): `{cov['observed_hole_set_THIS_RUN']}`",
        f"- Disclosed hole set (Product): `{cov['disclosed_hole_set_PRODUCT']}`",
        f"- hole minus disclosed: `{cov['hole_minus_disclosed']}`; "
        f"disclosed minus hole: `{cov['disclosed_minus_hole']}`",
        f"- Coverage classes: `{json.dumps(sr['coverage_class_partition'], sort_keys=True)}`",
        f"- Shipped slug set `{sr['shipped_slug_set']}` vs frozen anchor keys "
        f"`{sr['frozen_anchor_key_set']}`; intersection by key: "
        f"`{sr['slug_equals_anchor_key_intersection']}` (the shipped set and the anchor keys are "
        "different namespaces, so resolution runs through the query fallback path)",
        "",
        "## 2. Downstream counter-authority cost (read from committed provenance)",
        "",
        "| slug | reason(s) | content_filter leg | n_candidates | n_selected | "
        "n_downgraded | n_abstained | span selection never ran |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in cov["per_slug"]:
        d = s["downstream_cost_REPORT_ONLY"]
        lines.append(
            f"| {s['slug']} | `{s['recorded_reasons']}` | `{s['recorded_content_filter_legs']}` | "
            f"{d['n_candidates_total']} | {d['n_selected_total']} | {d['n_downgraded_total']} | "
            f"{d['n_abstained_total']} | {d['span_selection_never_ran']} |")
    lines += [
        "",
        "Legal correctness of a profile assignment is NOT measured here; no such claim is made.",
        "",
        "## 3. Ordered item (2) precondition (SET RELATION, requirement 16)",
        "",
    ]
    rel = rec["item_2_precondition"]["set_relations_REQUIREMENT_16"]
    lines += [
        f"- Frozen probe family members: {rel['frozen_probe_family_n']}",
        f"- Post-repair bundles found: {rel['post_repair_n']}",
        f"- Member-for-member regeneration: "
        f"{rel['member_for_member_matching']['matched_members']}/"
        f"{rel['member_for_member_matching']['of']} "
        f"(`{json.dumps(rel['member_for_member_matching']['matched_per_role'], sort_keys=True)}`)",
        f"- Every frozen role has a post-repair bundle: "
        f"{rel['role_covered_every_frozen_role_has_a_post_repair_bundle']}; "
        f"per-role multiplicity parity: {rel['per_role_multiplicity_parity']}",
        f"- Roles frozen family: `{json.dumps(rel['roles_frozen_family'], sort_keys=True)}`",
        f"- Roles post-repair: `{json.dumps(rel['roles_post_repair'], sort_keys=True)}`",
        f"- Item (2) full protocol: **{rec['item_2_status']}**",
        "",
        "The scoring/falsification half of the accepted post-repair instrument was NOT executed; "
        "the standing falsification was NOT re-run (ordered item (5)).",
        "",
        "## 4. Hypothesis checks, controls and pins",
        "",
    ]
    for k, v in rec["hypothesis_checks"].items():
        lines.append(f"- {k}: **{v}**")
    lines += [""]
    for c in rec["controls"]["battery"]:
        lines.append(f"- {c['control']}: holds={c['holds']} observed=`{json.dumps(c['observed'], sort_keys=True)}`")
    lines += [
        f"- pins before: {rec['pins_before_execution']['all_match']} "
        f"({len(rec['pins_before_execution']['checks'])} checks); "
        f"pins after: {rec['pins_after_execution']['all_match']} "
        f"({len(rec['pins_after_execution']['checks'])} checks)",
        f"- resolver loaded from `{rec['product_resolver']['loaded_from']}` sha256 "
        f"`{rec['product_resolver']['sha256']}`; frozen rules sha256 "
        f"`{rec['product_resolver']['frozen_rules_sha256']}`",
        f"- numeric environment: `{json.dumps(rec['numeric_environment'], sort_keys=True)}`",
        "",
        "## 5. Product-facing success criteria (REPORT-ONLY, never a frozen bar)",
        "",
    ]
    for k, v in rec["success_criteria_REPORT_ONLY"].items():
        lines.append(f"- {k}: **{v}**")
    lines += ["", "## 6. Ordered-work status and claim ceiling", ""]
    for k, v in rec["ordered_work_status"].items():
        lines.append(f"- {k}: {v}")
    lines += ["", rec["claim_ceiling"], "",
              "- Posture: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, "
              "ready_for_owner_session=false, owner_decision_required=false.", ""]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--report-dir", default=None)
    ap.add_argument("--hypothesis", required=True)
    ap.add_argument("--freeze", required=True)
    args = ap.parse_args(argv)
    run_id = args.run_id or os.environ.get("GITHUB_RUN_ID", "local")
    out_dir = Path(args.out_dir) if args.out_dir else DEFAULT_OUT_DIR
    report_dir = Path(args.report_dir) if args.report_dir else DEFAULT_REPORT_DIR

    rec = evaluate(run_id, hypothesis_relpath=args.hypothesis, freeze_relpath=args.freeze)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{run_id}.json"
    out.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = write_report(rec, report_dir)

    print(json.dumps({
        "verdict": rec["verdict"],
        "exit_code": rec["exit_code"],
        "coverage_classes": {
            s["slug"]: s["coverage_class"] for s in rec["profile_coverage"]["per_slug"]},
        "observed_hole_set": rec["profile_coverage"]["observed_hole_set_THIS_RUN"],
        "disclosed_hole_set": rec["profile_coverage"]["disclosed_hole_set_PRODUCT"],
        "hole_minus_disclosed": rec["profile_coverage"]["hole_minus_disclosed"],
        "disclosed_minus_hole": rec["profile_coverage"]["disclosed_minus_hole"],
        "hypothesis_checks": rec["hypothesis_checks"],
        "item_2_status": rec["item_2_status"],
        "controls_all_hold": rec["controls"]["all_hold"],
        "pins_all_match": (rec["pins_before_execution"]["all_match"]
                           and rec["pins_after_execution"]["all_match"]),
        "record": str(out),
        "report": str(report),
    }, indent=1))
    return rec["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
