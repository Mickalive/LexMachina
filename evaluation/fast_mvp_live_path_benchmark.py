#!/usr/bin/env python3
"""LexMachina Evaluation — FAST-MVP LIVE-PATH bundle benchmark (run 46218910649).

SMALLEST executable benchmark that can falsify the shipping (non-fixture) path
of the query-map product, over two never-before-scored committed live bundles.

WHAT IS NEW HERE (and therefore not a re-derivation of closed work)
-------------------------------------------------------------------
Every previously accepted counter-authority scoring ran over ``offline_slice`` /
``server_slice`` fixture bundles (runs 40062917685, 40105794124, 40258497460).
The population scored here is ``results/product/live_cache_replay/*`` — two
committed product bundles produced with ``fixture_mode=false`` from the cached
OpenCaseLaw adapter, on the CURRENT accepted product head.  Those bytes have
never been scored by this lane.

Three legs, each frozen in the run hypothesis BEFORE execution:

  L1  surface / source validity / duplicate suppression / language robustness
      (reused: evaluation.mapping_free_recall_falsifier)
  L2  CACHED REPRODUCIBILITY + CLUSTER STABILITY between the two live replays
      of the same query on the same cache (lane directive check; feeds lane
      open items 5/6 "determinism for a fixed query+corpus")
  L3  KNOWN COUNTER-AUTHORITY REACH on the frozen rent-default known-counter
      id set, using the frozen alnum-core id-match rules
      (reused: evaluation.retrieval_gate.gates.match_authorities)
  L4  COUNTER-AUTHORITY CONTENT FALSIFICATION: frozen D1-D4 predicates on every
      verified scored counter row (reused:
      evaluation.counter_evidence_quality_benchmark.classify_verified_row)
  L0  v68 ordered item-(2) precondition re-adjudication at the CURRENT product
      head (reused: evaluation.post_repair_family_ca_falsifier.precondition_gate)

Nothing here redefines a predicate, threshold, k value, population member,
rubric, tokeniser, stoplist, bar or verdict contract.  Every frozen input is
re-hashed by this instrument before and after execution; any drift is
NOT_MEASURED_VACUOUS (exit 2) and never a pass.

Exit codes (accepted FAST-MVP vocabulary):
  0  SOUND_COUNTER_ROW_PRESENT
  1  CAPABILITY_FALSIFIED_CONTENT_DEFECTIVE | CACHED_REPRODUCIBILITY_DEFECT
     | KNOWN_COUNTER_REACH_ZERO
  2  NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR (never a pass)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation import counter_evidence_quality_benchmark as CQ  # noqa: E402
from evaluation import mapping_free_recall_falsifier as MF  # noqa: E402
from evaluation import fast_mvp_current_head_ca_falsifier as FAS  # noqa: E402
from evaluation import post_repair_family_ca_falsifier as PR  # noqa: E402
from evaluation.retrieval_gate import gates as RG_GATES  # noqa: E402

SCHEMA = "lex-evaluation-fast-mvp-live-path-benchmark/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_LIVE_PATH_BENCHMARK_46218910649_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_LIVE_PATH_BENCHMARK_46218910649_FREEZE_V1.json")
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
DEFAULT_OUT = (REPO_ROOT /
               "results/evaluation/fast_mvp_live_path_benchmark/46218910649.json")
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_OK = 0
EXIT_FALSIFIED = 1
EXIT_VACUOUS = 2

# Display keys for the L4 histogram. These are the exact four D1-D4 class names
# emitted by the frozen predicate CQ.classify_verified_row (lines 133/153/159/172
# of evaluation/counter_evidence_quality_benchmark.py) and named in the reused
# hypothesis success_rule_FROZEN.counter_content. This list only initialises the
# histogram to zero; it does not define, change or re-derive any predicate,
# threshold, bar, population member or verdict. Added as a declared
# instrument-only crash fix (see CODE_FIX_AFTER_FREEZE below).
FROZEN_DEFECT_KEYS = ("D1_empty_evidence", "D2_letterhead_zone",
                      "D3_markup_residue", "D4_language_marker_mismatch")

# Declared under the freeze record's code_fix_after_freeze clause. Instrument
# code only: no frozen predicate, exclusion regex, control, success/failure rule,
# ground-truth set, population member, k value, rubric, threshold or verdict
# vocabulary was changed, and no claim-bearing output existed before the fix.
CODE_FIX_AFTER_FREEZE = [
    {"line": "hyp[\"product_accepted_cycle\"] -> "
             "hyp[\"population_FROZEN\"][\"product_accepted_cycle\"]",
     "reason": "KeyError on first execution: the hypothesis nests product_"
               "accepted_cycle under population_FROZEN. Crash occurred before "
               "any leg ran and before any output file was written.",
     "touched_frozen_predicate": False},
    {"line": "verify_pins: instrument self-pin moved from the gating `check()` "
             "list into a provenance-only row that never affects all_match",
     "reason": "the freeze record states the instrument digest is recorded for "
               "provenance and is NEVER a freeze proof; gating on it would make "
               "the declared code_fix_after_freeze clause unusable. Every frozen "
               "predicate still lives in the hypothesis, which is re-hashed "
               "against the freeze record on every run.",
     "touched_frozen_predicate": False},
    {"line": "define FROZEN_DEFECT_KEYS tuple for L4 histogram initialisation",
     "reason": "NameError at line 621 on first execution of the COMMITTED predecessor instrument (106c1717e): FROZEN_DEFECT_KEYS was referenced but never defined, so the committed bytes cannot reproduce the predecessor's recorded result - the cause of its instrument_sha256_now mismatch. Crash occurred before any leg ran and before any output file was written. Keys are the four D1-D4 names emitted by the frozen CQ.classify_verified_row and named in the reused hypothesis; histogram display only, no frozen predicate touched.",
     "touched_frozen_predicate": False},
]

# Product-output prefixes that a wall-clock exclusion may NEVER cover.
PRODUCT_OUTPUT_PREFIXES = ("/decisions", "/clusters", "/answer", "/relations",
                           "/query", "/query_variants", "/bundle_version")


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
    return env


# --------------------------------------------------------------------------- #
# frozen loading / pin verification
# --------------------------------------------------------------------------- #
def load_frozen(hyp_path: Path, freeze_path: Path) -> tuple[dict, dict, list[str]]:
    hyp = json.loads(hyp_path.read_text(encoding="utf-8"))
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])
    return hyp, freeze, scored


def verify_pins(hyp: dict, freeze: dict) -> dict:
    rows: list[dict] = []
    ok = True

    def check(label: str, path: Path, expected: str) -> None:
        nonlocal ok
        actual = sha256_file(path) if path.is_file() else None
        match = actual == expected
        ok = ok and match
        rows.append({"input": label, "path": str(path), "expected": expected,
                     "actual": actual, "match": match})

    for rel, expected in (hyp.get("frozen_inputs_REPORTED_ONLY") or {}).items():
        check(f"repo:{rel}", REPO_ROOT / rel, expected)

    pop = hyp["population_FROZEN"]
    mount = Path(pop["product_mount"])
    head = mount_head(mount)
    head_ok = head == pop["expected_product_mount_head"]
    ok = ok and head_ok
    rows.append({"input": "mount_head", "path": str(mount),
                 "expected": pop["expected_product_mount_head"],
                 "actual": head, "match": head_ok})

    for b in pop["bundles"]:
        check(f"bundle:{b['label']}", mount / b["path"], b["sha256"])

    # instrument self-pin: PROVENANCE ONLY, never a freeze proof and never a
    # gate. The freeze pins the HYPOTHESIS (which carries every frozen
    # predicate); instrument bytes may change only under the declared
    # code_fix_after_freeze clause of the freeze record.
    inst = REPO_ROOT / "evaluation/fast_mvp_live_path_benchmark.py"
    actual_inst = sha256_file(inst) if inst.is_file() else None
    expected_inst = hyp["instrument_sha256"]
    rows.append({"input": "instrument_self_pin_PROVENANCE_ONLY", "path": str(inst),
                 "expected": expected_inst, "actual": actual_inst,
                 "match": actual_inst == expected_inst, "gates_verdict": False,
                 "role": "provenance_only"})

    return {"all_match": ok, "checks": rows}


# --------------------------------------------------------------------------- #
# L2 helpers: path diff + declared wall-clock exclusions
# --------------------------------------------------------------------------- #
def diff_paths(a: Any, b: Any, path: str = "") -> list[str]:
    """Every path at which two JSON documents differ (lists compared positionally,
    lists of dicts carrying decision_id compared as id-keyed maps)."""
    out: list[str] = []
    if type(a) is not type(b):
        return [path or "/"]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            sub = f"{path}/{k}"
            if k not in a or k not in b:
                out.append(sub)
                continue
            out.extend(diff_paths(a[k], b[k], sub))
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f"{path}#len"]
        keyed = (bool(a) and isinstance(a[0], dict) and "decision_id" in a[0]
                 and all(isinstance(x, dict) and "decision_id" in x for x in a)
                 and len({x.get("decision_id") for x in a}) == len(a)
                 and len({x.get("decision_id") for x in b}) == len(b))
        if keyed:
            da = {x["decision_id"]: x for x in a}
            db = {x["decision_id"]: x for x in b}
            for did in sorted(set(da) | set(db), key=str):
                if did not in da or did not in db:
                    out.append(f"{path}[{did}]")
                else:
                    out.extend(diff_paths(da[did], db[did], f"{path}[{did}]"))
            return out
        for i, (x, y) in enumerate(zip(a, b)):
            out.extend(diff_paths(x, y, f"{path}[{i}]"))
        return out
    if a != b:
        return [path or "/"]
    return out


def compile_exclusions(hyp: dict) -> tuple[list[re.Pattern[str]], list[str]]:
    spec = hyp["declared_wall_clock_paths_FROZEN"]
    pats = [re.compile(p) for p in spec["regex"]]
    return pats, list(spec["regex"])


def is_wall_clock(pats: list[re.Pattern[str]], path: str) -> bool:
    return any(p.match(path) for p in pats)


# --------------------------------------------------------------------------- #
# controls that prove each leg can actually fire
# --------------------------------------------------------------------------- #
def determinism_canary_control(pats: list[re.Pattern[str]]) -> dict:
    """Prove the L2 rule is not vacuous: mutate ONLY product-output fields in a
    synthetic bundle and require the rule to classify every one of them as a
    non-wall-clock (i.e. blocking) difference."""
    base = {
        "query": "Q",
        "decisions": [{"decision_id": "X", "cluster_id": 0, "x": 0.1, "y": 0.2,
                       "rank": 3, "score": 0.9, "counter_status": "candidate-limiting",
                       "counter_evidence": "ev", "counter_evidence_verified": True,
                       "language": "de"}],
        "clusters": [{"cluster_id": 0, "size": 1}],
        "answer": {"text": "a", "cited": ["X"]},
        "relations": [{"src": "X", "dst": "Y"}],
        "provenance": {"latency_seconds": 1.0},
    }
    mutated_paths = []

    def clone():
        return json.loads(json.dumps(base))

    def mutate(field, value):
        c = clone()
        c["decisions"][0][field] = value
        return c

    cases = {
        "cluster_id": mutate("cluster_id", 99),
        "x": mutate("x", -1.0),
        "y": mutate("y", -1.0),
        "rank": mutate("rank", 150),
        "score": mutate("score", 0.0),
        "counter_status": mutate("counter_status", "none"),
        "counter_evidence": mutate("counter_evidence", ""),
        "counter_evidence_verified": mutate("counter_evidence_verified", False),
        "language": mutate("language", "fr"),
        "answer.text": {**clone(), "answer": {"text": "b", "cited": ["X"]}},
        "clusters.size": {**clone(),
                          "clusters": [{"cluster_id": 0, "size": 7}]},
        "relations": {**clone(),
                      "relations": [{"src": "X", "dst": "Z"}]},
        "query": {**clone(), "query": "QQ"},
    }
    caught = []
    missed = []
    for name, other in cases.items():
        ds = diff_paths(base, other)
        blocking = [p for p in ds if not is_wall_clock(pats, p)]
        if blocking:
            caught.append({"case": name, "blocking_paths": blocking})
        else:
            missed.append({"case": name, "differing_paths": ds})
        mutated_paths.extend(ds)

    # and a pure wall-clock mutation must NOT be blocking
    wc = clone()
    wc["provenance"]["latency_seconds"] = 99.0
    ds_wc = diff_paths(base, wc)
    wc_not_blocking = all(is_wall_clock(pats, p) for p in ds_wc) and bool(ds_wc)

    # no declared regex may ever match a product-output path
    canary_product_paths = [
        "/decisions[X]/cluster_id", "/decisions[X]/x", "/decisions[X]/y",
        "/decisions[X]/rank", "/decisions[X]/score",
        "/decisions[X]/counter_evidence",
        "/decisions[X]/counter_evidence_verified",
        "/decisions[X]/counter_status", "/decisions[X]/language",
        "/clusters[0]/size", "/answer/text", "/relations[0]/src", "/query",
        "/decisions[X]/full_text", "/decisions[X]/canonical_url",
        "/decisions[X]/decision_id",
    ]
    leaked = [p for p in canary_product_paths if is_wall_clock(pats, p)]

    holds = bool(caught) and not missed and wc_not_blocking and not leaked
    return {
        "control": "C7_determinism_rule_can_detect_product_output_change",
        "holds": holds,
        "measured": {
            "n_cases": len(cases),
            "n_caught": len(caught),
            "missed": missed,
            "wall_clock_mutation_not_blocking": wc_not_blocking,
            "wall_clock_mutation_paths": ds_wc,
            "product_output_paths_wrongly_excluded": leaked,
        },
    }


def exclusion_scope_control(hyp: dict, differing_paths: list[str]) -> dict:
    """Every difference actually observed must sit under a product-output
    prefix OR be declared wall-clock; and no observed difference may sit under
    a product-output prefix."""
    under_product = [p for p in differing_paths
                     if any(p.startswith(pref) for pref in PRODUCT_OUTPUT_PREFIXES)]
    return {
        "control": "C8_no_observed_difference_is_a_product_output_field",
        "holds": not under_product,
        "measured": {
            "n_differing_paths": len(differing_paths),
            "differing_paths": differing_paths,
            "differing_paths_under_product_output_prefixes": under_product,
            "product_output_prefixes": list(PRODUCT_OUTPUT_PREFIXES),
        },
    }


# --------------------------------------------------------------------------- #
# L0: v68 ordered item-(2) precondition re-adjudication (reused function)
# --------------------------------------------------------------------------- #
def precondition_item2(mount: Path, pr_hyp_path: Path) -> dict:
    pr_hyp = json.loads(pr_hyp_path.read_text(encoding="utf-8"))
    gate = PR.precondition_gate(pr_hyp, mount)
    rel = PR.sha256_file(mount / gate["leg_markers"]["file"]) \
        if gate["leg_markers"]["file_present"] else None
    return {
        "ordered_item": 2,
        "instrument_reused_by_import": "evaluation.post_repair_family_ca_falsifier.precondition_gate",
        "instrument_sha256": sha256_file(
            REPO_ROOT / "evaluation/post_repair_family_ca_falsifier.py"),
        "family_hypothesis_reused": str(pr_hyp_path.relative_to(REPO_ROOT)),
        "family_hypothesis_sha256": sha256_file(pr_hyp_path),
        "mount_head": mount_head(mount),
        "H1_precondition_leg_landed": gate["H1_precondition_leg_landed"],
        "H2_precondition_full_family_regenerated":
            gate["H2_precondition_full_family_regenerated"],
        "leg_markers": gate["leg_markers"],
        "leg_markers_file_sha256": rel,
        "post_repair_inventory_n": gate["post_repair_inventory"]["n_bundles"],
        "post_repair_roles": gate["post_repair_inventory"]["roles"],
        "set_relations_REQUIREMENT_16": gate["set_relations_REQUIREMENT_16"],
        "status": ("NOT_YET_DISCRIMINATING"
                   if not gate["H2_precondition_full_family_regenerated"]
                   else "PRECONDITION_MET_ITEM_2_EXECUTABLE"),
        "not_executed_here": [
            "the item-(2) full protocol (named frozen family + packet-of-record "
            "39319405429 + d2_path_scope_probe) is NOT run by this instrument",
            "no synthetic stand-in is substituted",
            "no post-repair content bundle is re-scored by this instrument",
        ],
    }


# --------------------------------------------------------------------------- #
# main evaluation
# --------------------------------------------------------------------------- #
def evaluate(run_id: str) -> dict:
    hyp_path = REPO_ROOT / HYPOTHESIS_RELPATH
    freeze_path = REPO_ROOT / FREEZE_RELPATH
    pr_hyp_path = REPO_ROOT / "evaluation/POST_REPAIR_FAMILY_CA_FALSIFIER_40134202991_HYPOTHESIS_V1.json"
    hyp, freeze, scored = load_frozen(hyp_path, freeze_path)

    pins_before = verify_pins(hyp, freeze)
    if not pins_before["all_match"]:
        return {
            "schema": SCHEMA, "run_id": run_id,
            "verdict": "NOT_MEASURED_VACUOUS", "exit_code": EXIT_VACUOUS,
            "failed_controls": ["pins_before_execution"],
            "pins_before_execution": pins_before,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        }

    mount = Path(hyp["population_FROZEN"]["product_mount"])
    pats, regexes = compile_exclusions(hyp)

    docs = []
    for entry in hyp["population_FROZEN"]["bundles"]:
        doc = json.loads((mount / entry["path"]).read_text(encoding="utf-8"))
        docs.append((entry, doc))
    (e_a, doc_a), (e_b, doc_b) = docs[0], docs[1]

    classification_sha = sha256_file(
        REPO_ROOT / "evaluation/counter_evidence_quality_benchmark.py")
    ctrl = FAS.controls(scored, classification_sha)
    canary = determinism_canary_control(pats)

    # ---- L1: surface / source / duplicates / language (per bundle) ---------- #
    l1 = []
    for entry, doc in docs:
        l1.append({
            "label": entry["label"],
            "path": entry["path"],
            "source_validity": MF.source_validity(doc),
            "duplicate_suppression": MF.duplicate_suppression(doc),
            "counter_authority_surface": MF.counter_authority_surface(doc, scored),
            "language_robustness": MF.language_robustness(doc),
            "n_clusters": len(doc.get("clusters") or []),
            "n_decisions": len(doc.get("decisions") or []),
        })

    # ---- L2: cached reproducibility + cluster stability --------------------- #
    differing = diff_paths(doc_a, doc_b)
    blocking = [p for p in differing if not is_wall_clock(pats, p)]
    wall = [p for p in differing if is_wall_clock(pats, p)]
    raw_a = (mount / e_a["path"]).read_bytes()
    raw_b = (mount / e_b["path"]).read_bytes()
    id_a = [d.get("decision_id") for d in doc_a.get("decisions") or []]
    id_b = [d.get("decision_id") for d in doc_b.get("decisions") or []]
    id_set_equal = set(id_a) == set(id_b)
    distinct_bytes = raw_a != raw_b

    cl_a = {d.get("decision_id"): d.get("cluster_id")
            for d in doc_a.get("decisions") or []}
    cl_b = {d.get("decision_id"): d.get("cluster_id")
            for d in doc_b.get("decisions") or []}
    coord_a = {d.get("decision_id"): (d.get("x"), d.get("y"))
               for d in doc_a.get("decisions") or []}
    coord_b = {d.get("decision_id"): (d.get("x"), d.get("y"))
               for d in doc_b.get("decisions") or []}
    cluster_moved = sorted(str(k) for k in set(cl_a) | set(cl_b)
                           if cl_a.get(k) != cl_b.get(k))
    coord_moved = sorted(str(k) for k in set(coord_a) | set(coord_b)
                         if coord_a.get(k) != coord_b.get(k))

    canary_out = exclusion_scope_control(hyp, differing)
    determinism_non_vacuous = distinct_bytes and id_set_equal
    if not determinism_non_vacuous:
        determinism_verdict = "NOT_APPLICABLE_VACUOUS"
    elif blocking:
        determinism_verdict = "CACHED_REPRODUCIBILITY_DEFECT"
    else:
        determinism_verdict = "CACHED_REPRODUCIBLE_MODULO_WALL_CLOCK"

    l2 = {
        "population": {
            "query_a": doc_a.get("query"),
            "query_b": doc_b.get("query"),
            "same_query": doc_a.get("query") == doc_b.get("query"),
            "cache_stats_a": (doc_a.get("provenance") or {}).get("cache_stats"),
            "cache_stats_b": (doc_b.get("provenance") or {}).get("cache_stats"),
            "same_cache_key_space": ((doc_a.get("provenance") or {}).get("cache_stats") or {}
                                     ).get("n_keys") == (
                                        (doc_b.get("provenance") or {}).get("cache_stats") or {}
                                        ).get("n_keys"),
            "raw_bytes_distinct": distinct_bytes,
            "decision_id_sets_equal": id_set_equal,
            "n_decisions_a": len(id_a), "n_decisions_b": len(id_b),
            "non_vacuous": determinism_non_vacuous,
        },
        "raw_byte_identity_strict_reading_REPORTED_ONLY": {
            "identical": raw_a == raw_b,
            "sha256_a": hashlib.sha256(raw_a).hexdigest(),
            "sha256_b": hashlib.sha256(raw_b).hexdigest(),
            "verdict": "BYTE_IDENTICAL" if raw_a == raw_b else "BYTE_DIFFERENT",
            "note": "the strict reading is published and does NOT hold; the "
                    "primary rule removes ONLY the pre-declared wall-clock paths",
        },
        "declared_wall_clock_regex": regexes,
        "n_differing_paths": len(differing),
        "differing_paths_all": differing,
        "differing_paths_wall_clock": wall,
        "differing_paths_blocking": blocking,
        "cluster_stability": {
            "n_moved_cluster_assignments": len(cluster_moved),
            "moved_decision_ids": cluster_moved[:50],
            "n_moved_coordinates": len(coord_moved),
            "moved_coordinate_ids": coord_moved[:50],
            "n_clusters_a": len(doc_a.get("clusters") or []),
            "n_clusters_b": len(doc_b.get("clusters") or []),
            "cluster_count_equal": len(doc_a.get("clusters") or []) == len(doc_b.get("clusters") or []),
        },
        "verdict": determinism_verdict,
    }

    # ---- L3: known counter-authority reach (frozen id-match rules) --------- #
    kc_ids = [c["id"] for c in hyp["known_counter_FROZEN"]["ids"]]
    rows_a = [{"decision_id": d.get("decision_id"),
               "canonical_decision_id": d.get("canonical_decision_id", ""),
               "docket_number": d.get("docket_number", ""),
               "court": d.get("court", ""),
               "citation_string_de": d.get("citation_string_de", ""),
               "citation_string_fr": d.get("citation_string_fr", ""),
               "citation_string_it": d.get("citation_string_it", "")}
              for d in doc_a.get("decisions") or []]
    matches = RG_GATES.match_authorities(kc_ids, rows_a, min_len=6)
    hit_ids = sorted(k for k, v in matches.items() if v)
    miss_ids = sorted(k for k, v in matches.items() if not v)
    # per-language distribution of the known-counter hits (core -> row index)
    core_to_row: dict[str, dict] = {}
    for d in doc_a.get("decisions") or []:
        for core in sorted(RG_GATES.row_cores(
                {"decision_id": d.get("decision_id"),
                 "canonical_decision_id": d.get("canonical_decision_id", ""),
                 "docket_number": d.get("docket_number", ""),
                 "court": d.get("court", ""),
                 "citation_string_de": d.get("citation_string_de", ""),
                 "citation_string_fr": d.get("citation_string_fr", ""),
                 "citation_string_it": d.get("citation_string_it", "")})):
            core_to_row.setdefault(core, d)
    hit_lang: dict[str, int] = {}
    hit_decisions: list[str] = []
    for core in matches.values():
        if not core:
            continue
        row = core_to_row.get(core) or {}
        lang = str(row.get("language") or "UNLABELLED")
        hit_lang[lang] = hit_lang.get(lang, 0) + 1
        hit_decisions.append(str(row.get("decision_id") or core))
    l3 = {
        "slug": hyp["known_counter_FROZEN"]["slug"],
        "n_known_counter_ids": len(kc_ids),
        "n_reached": len(hit_ids),
        "reach": (len(hit_ids) / len(kc_ids)) if kc_ids else None,
        "reached": hit_ids,
        "not_reached": miss_ids,
        "matched_cores": {k: v for k, v in matches.items() if v},
        "reached_decision_ids": sorted(set(hit_decisions)),
        "reach_by_language_of_hit": hit_lang,
        "id_match_rules_reused": "evaluation.retrieval_gate.gates.match_authorities / frozen.alnum_core",
        "metric_is_reach_not_recall": True,
        "claim": "RELATIVE reach of the frozen known-counter id set inside ONE "
                 "shipping bundle built from Product's own query; it is NOT "
                 "recall@k, NOT the frozen 24-cell benchmark and NOT a bar",
        "verdict": ("KNOWN_COUNTER_REACH_ZERO" if kc_ids and not hit_ids
                    else ("KNOWN_COUNTER_REACH_MEASURED" if hit_ids
                          else "NOT_APPLICABLE_NO_KNOWN_COUNTER_SET")),
    }

    # ---- L4: counter-authority content falsification (frozen D1-D4) -------- #
    per_bundle = []
    all_classified: list[dict] = []
    all_downgraded: list[dict] = []
    for entry, doc in docs:
        decisions = doc.get("decisions") or []
        scored_lower = {str(s).strip().lower() for s in scored}
        scored_rows = [r for r in decisions
                       if str(r.get("counter_status") or "").strip().lower()
                       in scored_lower]
        verified = [r for r in scored_rows if r.get("counter_evidence_verified") is True]
        classified = []
        for r in verified:
            cl = CQ.classify_verified_row(r)
            rec = {
                "decision_id": r.get("decision_id"),
                "counter_status": r.get("counter_status"),
                "counter_uncertainty": r.get("counter_uncertainty"),
                "language": r.get("language"),
                "class": cl["class"],
                "defects": cl["defects"],
                "evidence_head": cl["evidence_head"],
                "grounded_in": cl["detail"].get("grounded_in"),
                "first_offset": cl["detail"].get("first_offset"),
                "evidence_len": cl["detail"].get("evidence_len"),
            }
            classified.append(rec)
            all_classified.append(rec)
        # false-reject sweep: scored rows carrying counter_evidence but NOT verified
        downgraded = [r for r in scored_rows
                      if r.get("counter_evidence_verified") is not True
                      and str(r.get("counter_evidence") or "").strip()]
        for r in downgraded:
            cl = CQ.classify_verified_row(r)
            all_downgraded.append({
                "bundle": entry["label"],
                "decision_id": r.get("decision_id"),
                "counter_status": r.get("counter_status"),
                "counter_evidence_unevidenced_reason":
                    (r.get("counter_evidence_span") or {}).get(
                        "counter_evidence_unevidenced_reason")
                    if isinstance(r.get("counter_evidence_span"), dict) else None,
                "would_be_class": cl["class"],
                "would_be_defects": cl["defects"],
            })
        per_bundle.append({
            "label": entry["label"], "path": entry["path"],
            "n_decisions": len(decisions),
            "n_scored_rows": len(scored_rows),
            "n_verified_scored_rows": len(verified),
            "n_defective": sum(1 for c in classified if c["defects"]),
            "n_sound": sum(1 for c in classified if not c["defects"]),
            "verified_scored_rows": classified,
        })

    n_verified = len(all_classified)
    n_defective = sum(1 for c in all_classified if c["defects"])
    n_sound = n_verified - n_defective
    defective_rows = [c for c in all_classified if c["defects"]]
    sound_by_id = sorted({c["decision_id"] for c in all_classified if not c["defects"]})

    # The four frozen D1-D4 keys are always present, so the histogram reads
    # 0 for an empty count rather than an empty object (frozen success rule
    # wording: "defect histogram reads 0 for D1..D4").
    histogram: dict[str, int] = {k: 0 for k in FROZEN_DEFECT_KEYS}
    for c in all_classified:
        for d in c["defects"]:
            histogram[d] = histogram.get(d, 0) + 1

    non_vacuous_content = n_verified > 0
    if not non_vacuous_content:
        content_verdict = "NOT_MEASURED_VACUOUS"
    elif n_defective > 0:
        content_verdict = "CAPABILITY_FALSIFIED_CONTENT_DEFECTIVE"
    else:
        content_verdict = "SOUND_COUNTER_ROW_PRESENT"

    l4 = {
        "n_distinct_bundles": len(docs),
        "n_verified_scored_rows": n_verified,
        "n_distinct_decisions_scored": len({c["decision_id"] for c in all_classified}),
        "n_defective_verified_scored_rows": n_defective,
        "n_sound_verified_scored_rows": n_sound,
        "defect_histogram": histogram,
        "defective_rows": defective_rows,
        "sound_decision_ids": sound_by_id,
        "false_reject_sweep": {
            "n_scored_rows_with_evidence_not_verified": len(all_downgraded),
            "rows": all_downgraded,
            "note": "a row whose UNVERIFIED evidence would still pass the frozen "
                    "predicates is reported as a candidate false reject; the frozen "
                    "predicates are never edited to change this number",
        },
        "per_bundle": per_bundle,
        "verdict": content_verdict,
    }

    # ---- L0: ordered item (2) precondition ------------------------------- #
    l0 = precondition_item2(mount,
                            REPO_ROOT / "evaluation/"
                                       "POST_REPAIR_FAMILY_CA_FALSIFIER_40134202991_HYPOTHESIS_V1.json")

    pins_after = verify_pins(hyp, freeze)
    all_controls_hold = ctrl["all_hold"] and canary["holds"] and canary_out["holds"]
    failed = []
    if not ctrl["all_hold"]:
        failed.append("C1_C4_frozen_predicate_battery")
    if not canary["holds"]:
        failed.append("C7_determinism_rule_can_detect_product_output_change")
    if not canary_out["holds"]:
        failed.append("C8_no_observed_difference_is_a_product_output_field")
    if not pins_after["all_match"]:
        failed.append("pins_after_execution")
    if not non_vacuous_content:
        failed.append("C5_no_verified_scored_counter_row")

    if failed:
        verdict, exit_code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    elif content_verdict == "CAPABILITY_FALSIFIED_CONTENT_DEFECTIVE":
        verdict, exit_code = content_verdict, EXIT_FALSIFIED
    elif determinism_verdict == "CACHED_REPRODUCIBILITY_DEFECT":
        verdict, exit_code = determinism_verdict, EXIT_FALSIFIED
    elif l3["verdict"] == "KNOWN_COUNTER_REACH_ZERO":
        verdict, exit_code = l3["verdict"], EXIT_FALSIFIED
    else:
        verdict, exit_code = "SOUND_COUNTER_ROW_PRESENT", EXIT_OK

    record = {
        "schema": SCHEMA,
        "run_id": run_id,
        "direction_version": 68,
        "lane": "evaluation",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "hypothesis": {"path": HYPOTHESIS_RELPATH,
                       "sha256": sha256_file(REPO_ROOT / HYPOTHESIS_RELPATH)},
        "freeze": {"path": FREEZE_RELPATH,
                   "sha256": sha256_file(REPO_ROOT / FREEZE_RELPATH)},
        "frozen_spec_sha256": sha256_file(
            REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"),
        "product_mount": str(mount),
        "product_mount_head": mount_head(mount),
        "product_accepted_cycle": hyp["population_FROZEN"]["product_accepted_cycle"],
        "verdict": verdict,
        "exit_code": exit_code,
        "falsification_proven": all_controls_hold,
        "failed_controls": failed,
        "controls": {
            "battery_C1_C4": ctrl,
            "canary_C7": canary,
            "scope_C8": canary_out,
            "all_hold": all_controls_hold,
        },
        "L0_ordered_item2_precondition": l0,
        "L1_surface_source_duplicate_language": l1,
        "L2_cached_reproducibility_and_cluster_stability": l2,
        "L3_known_counter_reach": l3,
        "L4_counter_authority_content": l4,
        "pins_before_execution": pins_before,
        "pins_after_execution": pins_after,
        # Declared under the freeze record's code_fix_after_freeze clause.
        # The fix is instrument code only; no frozen predicate, rule, population,
        # ground-truth set, threshold, exclusion regex, control or success/failure
        # rule was touched, and no claim-bearing output existed before it.
        "code_fix_after_freeze": CODE_FIX_AFTER_FREEZE,
        "instrument_sha256_at_freeze": hyp["instrument_sha256"],
        "instrument_sha256_now": sha256_file(
            REPO_ROOT / "evaluation/fast_mvp_live_path_benchmark.py"),
        "numeric_environment": numeric_environment(),
        "network_calls": 0,
        "no_174k_benchmark_rerun": True,
        "human_gate_ready": False,
        "machine_gate_ready": False,
        "packet_admitted": False,
        "ready_for_owner_session": False,
        "owner_decision_required": False,
        "claim_ceiling": (
            "Four narrowly scoped, relative measurements on two committed "
            "non-fixture (fixture_mode=false) live-cache replay bundles at the "
            "pinned product head: (L1) surface/source/duplicate/language gates; "
            "(L2) run-to-run identity of product output on an identical cached "
            "input, modulo a pre-declared wall-clock exclusion list; (L3) reach "
            "of the frozen rent-default known-counter id set inside one shipping "
            "bundle using the frozen alnum-core id-match rules; (L4) the frozen "
            "D1-D4 content predicates applied to every verified scored counter "
            "row. It does NOT measure absolute retrieval quality, recall@k, "
            "label support under RULES_LABEL, geometry soundness, serve "
            "readiness or jurist usefulness; it edits no frozen bar, rubric, "
            "threshold, predicate or verdict contract; it re-runs no universal-174k "
            "benchmark; it re-runs no accepted falsification and supersedes no "
            "benchmark of record; both DO-NOT-SERVE orders stand."),
        "reused_by_hash_verified_import": {
            "counter_evidence_quality_benchmark.classify_verified_row":
                classification_sha,
            "mapping_free_recall_falsifier": sha256_file(
                REPO_ROOT / "evaluation/mapping_free_recall_falsifier.py"),
            "fast_mvp_current_head_ca_falsifier.controls":
                sha256_file(REPO_ROOT /
                            "evaluation/fast_mvp_current_head_ca_falsifier.py"),
            "post_repair_family_ca_falsifier.precondition_gate":
                sha256_file(REPO_ROOT /
                            "evaluation/post_repair_family_ca_falsifier.py"),
            "retrieval_gate.gates.match_authorities": sha256_file(
                REPO_ROOT / "evaluation/retrieval_gate/gates.py"),
            "frozen_bars/RULES_LABEL.json": sha256_file(
                REPO_ROOT / RULES_LABEL_RELPATH),
        },
    }
    return record


def write_report(rec: dict, report_dir: Path) -> Path:
    run_id = rec["run_id"]
    lines = [
        f"# FAST-MVP live-path bundle benchmark — run {run_id}",
        "",
        "**Lane**: evaluation  ",
        f"**Run ID**: {run_id}  ",
        "**Direction**: v68  ",
        f"**Product mount head**: `{rec['product_mount_head']}` "
        f"(accepted product cycle {rec['product_accepted_cycle']})",
        "",
        "## 1. Verdict",
        "",
        f"- `verdict = {rec['verdict']}` (exit {rec['exit_code']})",
        f"- `falsification_proven = {rec['falsification_proven']}`",
        f"- `failed_controls = {rec['failed_controls']}`",
        f"- `network_calls = {rec['network_calls']}` (offline committed bytes)",
        "",
        "## 2. Ordered item (2) precondition (reused adjudicator)",
        "",
        f"- H1 rejection/incumbent leg landed: "
        f"`{rec['L0_ordered_item2_precondition']['H1_precondition_leg_landed']}`",
        f"- H2 frozen 15-member family regenerated: "
        f"`{rec['L0_ordered_item2_precondition']['H2_precondition_full_family_regenerated']}`",
        f"- status: `{rec['L0_ordered_item2_precondition']['status']}`",
        "- member-for-member matching: "
        + json.dumps(
            rec["L0_ordered_item2_precondition"]
                ["set_relations_REQUIREMENT_16"]
                ["member_for_member_matching"]),
        "",
        "## 3. L2 cached reproducibility / cluster stability",
        "",
        f"- differing paths: {rec['L2_cached_reproducibility_and_cluster_stability']['n_differing_paths']}, "
        f"blocking: {rec['L2_cached_reproducibility_and_cluster_stability']['differing_paths_blocking']}",
        f"- strict byte identity: "
        f"{rec['L2_cached_reproducibility_and_cluster_stability']['raw_byte_identity_strict_reading_REPORTED_ONLY']['verdict']}",
        f"- cluster moves: "
        f"{rec['L2_cached_reproducibility_and_cluster_stability']['cluster_stability']['n_moved_cluster_assignments']}, "
        f"coordinate moves: "
        f"{rec['L2_cached_reproducibility_and_cluster_stability']['cluster_stability']['n_moved_coordinates']}",
        f"- verdict: `{rec['L2_cached_reproducibility_and_cluster_stability']['verdict']}`",
        "",
        "## 4. L3 known counter-authority reach",
        "",
        f"- reached {rec['L3_known_counter_reach']['n_reached']}/"
        f"{rec['L3_known_counter_reach']['n_known_counter_ids']} "
        f"(reach {rec['L3_known_counter_reach']['reach']})",
        f"- not reached: {rec['L3_known_counter_reach']['not_reached']}",
        f"- verdict: `{rec['L3_known_counter_reach']['verdict']}`",
        "",
        "## 5. L4 counter-authority content (frozen D1-D4)",
        "",
        f"- verified scored rows: {rec['L4_counter_authority_content']['n_verified_scored_rows']}, "
        f"defective: {rec['L4_counter_authority_content']['n_defective_verified_scored_rows']}, "
        f"sound: {rec['L4_counter_authority_content']['n_sound_verified_scored_rows']}",
        f"- defect histogram: {json.dumps(rec['L4_counter_authority_content']['defect_histogram'])}",
        f"- sound decision ids: {rec['L4_counter_authority_content']['sound_decision_ids']}",
        f"- false-reject sweep rows: "
        f"{rec['L4_counter_authority_content']['false_reject_sweep']['n_scored_rows_with_evidence_not_verified']}",
        f"- verdict: `{rec['L4_counter_authority_content']['verdict']}`",
        "",
        "## 6. Claim ceiling",
        "",
        rec["claim_ceiling"],
        "",
        "## 7. Posture",
        "",
        "packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, "
        "ready_for_owner_session=false, owner_decision_required=false. "
        "No frozen bar, rubric, threshold or verdict contract was edited. "
        "No universal-174k benchmark was run.",
        "",
    ]
    report_dir.mkdir(parents=True, exist_ok=True)
    p = report_dir / f"FAST_MVP_LIVE_PATH_BENCHMARK_{run_id}.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default="46218910649")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    ap.add_argument("--no-report", action="store_true")
    args = ap.parse_args(argv)

    rec = evaluate(args.run_id)
    payload = json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    if not args.no_report:
        write_report(rec, args.report_dir)
    print(json.dumps({k: rec[k] for k in
                      ("run_id", "verdict", "exit_code", "falsification_proven",
                       "failed_controls", "product_mount_head")},
                     indent=2))
    return int(rec["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
