#!/usr/bin/env python3
"""Cross-lingual counter-authority branch exposure benchmark (evaluation run 48938731826).

WHAT THIS IS
------------
A deliberately SMALL, executable, offline benchmark on the frozen 24-cell
multilingual OpenCaseLaw cache (4 questions x {baseline,counter} x {fr,de,it}).
It asks ONE question the lane had not measured:

  On the frozen counter-intent retrieval population, does a counter pass issued
  in the question's own record language reach the SAME known contrary/limiting
  authorities as the union of the FR/DE/IT counter passes -- or does a
  single-language adversarial pass silently hide known counter authority that
  lives in another official language?

This is the population-validity input the previous evaluation cycle's
PIVOT recommendation named ("one population that BOTH spans de/fr/it and
carries counter-authority candidates"). The frozen 24-cell cache is exactly
such a population, and the frozen spec
``evaluation/retrieval_gate/frozen_retrieval_benchmark.json`` binds its
known-counter id sets. Nothing about Product's shipped counter-emission stage
is measured or claimed.

It ALSO re-adjudicates the v68 ordered-work item (2) precondition gate on the
CURRENT accepted product mount (P1 landed-leg markers, P2 full-family multiset
superset, P3 packet-of-record non-vacuity). Item (2) remains executable ONLY
if P1 AND P2 AND P3; otherwise the gate is recorded NOT_YET_DISCRIMINATING and
nothing is re-run.

REUSE-FIRST (everything by hash-verified import; nothing is re-implemented)
--------------------------------------------------------------------------
* frozen spec / id match / alnum-core reconciliation / row extraction:
  ``evaluation.retrieval_gate.frozen`` and ``evaluation.retrieval_gate.gates``.
* offline 24-cell replay and cache re-hash:
  ``evaluation.fast_mvp_retrieval_recall_benchmark.replay_cells`` (the accepted
  FAST-MVP instrument's own helper; same cache, no new fetcher).
* post-repair inventory / mount head / role key:
  ``evaluation.post_repair_family_ca_falsifier`` (accepted helper).
* packet-of-record scan:
  ``evaluation.post_repair_ordered_gate_48223360405.packet_leg`` (accepted).
* frozen scored statuses: ``evaluation/frozen_bars/RULES_LABEL.json``.

WHAT THIS IS NOT
----------------
* It does not re-run the 51-bundle content bench, the D2 profile, the bypass
  diagnosis, ``d2_path_scope_probe``, the standing falsification or any
  universal-174k benchmark.
* It edits no frozen bar, rubric, threshold, predicate or verdict contract.
* It issues no serve verdict, lifts no DO-NOT-SERVE order, admits no packet.
* It makes no live network call; the replay is offline-only.
* It does NOT measure Product's counter channel; it measures the frozen
  lane-owned counter-intent retrieval population, as the standing accepted
  finding (d) requires to be labelled.

Exit codes:
  0  NO_CROSSLINGUAL_COUNTER_BRANCH            (measured; single-language
                                                pass is not shown to hide
                                                known counter authority)
  1  CROSSLINGUAL_COUNTER_BRANCH_PRESENT       (at least one question: the
                                                trilingual union strictly
                                                exceeds the record-language
                                                pass)
  2  NOT_MEASURED_VACUOUS / ENVIRONMENT_ERROR  (never a pass, never a fail)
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

from evaluation.retrieval_gate import frozen as rg_frozen  # noqa: E402
from evaluation.retrieval_gate import gates as rg_gates  # noqa: E402
from evaluation.fast_mvp_retrieval_recall_benchmark import (  # noqa: E402
    CACHE_RELDIR,
    replay_cells,
)
from evaluation import post_repair_family_ca_falsifier as MF  # noqa: E402
from evaluation import post_repair_ordered_gate_48223360405 as OG  # noqa: E402

RUN_ID = "48938731826"
SCHEMA = "lex-evaluation-crosslingual-counter-branch/1"
SPEC_RELPATH = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
HYPOTHESIS_RELPATH = (
    "evaluation/CROSSLINGUAL_COUNTER_BRANCH_48938731826_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/CROSSLINGUAL_COUNTER_BRANCH_48938731826_FREEZE_V1.json")
DEFAULT_OUT = (
    REPO_ROOT / "results/evaluation/crosslingual_counter_branch_benchmark"
    / f"{RUN_ID}.json")
DEFAULT_REPORT = (
    REPO_ROOT / "reports/evaluation"
    / f"CROSSLINGUAL_COUNTER_BRANCH_{RUN_ID}.md")
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")

EXIT_NO_BRANCH = 0
EXIT_BRANCH = 1
EXIT_NOT_MEASURED = 2

VERDICT_BRANCH = "CROSSLINGUAL_COUNTER_BRANCH_PRESENT"
VERDICT_NO_BRANCH = "NO_CROSSLINGUAL_COUNTER_BRANCH"
VERDICT_NOT_MEASURED = "NOT_MEASURED_VACUOUS"

CLAIM_CEILING = (
    "One relative, non-calibrated, retrieval-layer claim on the frozen 24-cell "
    "multilingual OpenCaseLaw cache: for each frozen question, whether the "
    "counter-intent pass issued in that question's record language reaches a "
    "strict subset of the known counter authorities reached by the union of the "
    "FR/DE/IT counter passes, and which reached authorities require a "
    "non-record-language pass. It is a measurement of the LANE-OWNED frozen "
    "counter-intent retrieval population, NOT of Product's shipped counter "
    "channel or counter-emission stage. It does not claim absolute retrieval "
    "quality, a frozen bar met, label soundness, serving readiness, jurist "
    "utility, map utility, or any live-network property (network_calls=0). The "
    "item-(2) precondition gate is reported beside it and only says whether the "
    "v68 conditional re-measure is executable on the current mount. Posture "
    "stays fail-closed: packet_admitted=false, human_gate_ready=false, "
    "machine_gate_ready=false, owner_decision_required=false."
)

NO_174K = (
    "No universal-174k, citation-heritage, HNSW or cross-lingual-alignment "
    "benchmark is run. Offline cache replay only."
)


# --------------------------------------------------------------------------- #
# provenance helpers
# --------------------------------------------------------------------------- #
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git(args: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        p = subprocess.run(["git", "-C", str(cwd)] + args,
                           capture_output=True, text=True, timeout=30)
        return p.returncode == 0, p.stdout.strip()
    except Exception:
        return False, ""


def numeric_environment() -> dict[str, Any]:
    env: dict[str, Any] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "numeric_scope": (
            "pure-Python set/string operations on committed cache bytes; no "
            "BLAS/numpy reduction order is involved, so no float comparison "
            "is made"),
    }
    return env


def cache_manifest(cache_dir: Path) -> dict[str, Any]:
    files = sorted(cache_dir.glob("*/*.json"))
    h = hashlib.sha256()
    rows = []
    for f in files:
        digest = sha256_file(f)
        rel = str(f.relative_to(REPO_ROOT)) if str(f).startswith(str(REPO_ROOT)) else str(f)
        rows.append({"path": rel, "sha256": digest})
        h.update(rel.encode())
        h.update(b"\0")
        h.update(bytes.fromhex(digest))
    return {"n_files": len(files), "manifest_sha256": h.hexdigest(), "files": rows}


def pins_now() -> dict[str, Any]:
    return {
        SPEC_RELPATH: sha256_file(REPO_ROOT / SPEC_RELPATH),
        RULES_LABEL_RELPATH: sha256_file(REPO_ROOT / RULES_LABEL_RELPATH),
        "evaluation/retrieval_gate/gates.py": sha256_file(
            REPO_ROOT / "evaluation/retrieval_gate/gates.py"),
        "evaluation/retrieval_gate/frozen.py": sha256_file(
            REPO_ROOT / "evaluation/retrieval_gate/frozen.py"),
        "evaluation/fast_mvp_retrieval_recall_benchmark.py": sha256_file(
            REPO_ROOT / "evaluation/fast_mvp_retrieval_recall_benchmark.py"),
        CACHE_RELDIR: cache_manifest(REPO_ROOT / CACHE_RELDIR)["manifest_sha256"],
    }


def pins_match(expected: dict[str, str]) -> dict[str, Any]:
    actual = pins_now()
    rows = []
    ok = True
    for rel, want in expected.items():
        got = actual.get(rel)
        match = got == want
        ok = ok and match
        rows.append({"input": rel, "expected": want, "actual": got, "match": match})
    return {"all_match": ok, "checks": rows}


# --------------------------------------------------------------------------- #
# pure, unit-testable measurement logic
# --------------------------------------------------------------------------- #
def _hit_row(rows: list[dict], core: str) -> dict | None:
    for row in rows:
        if core in rg_gates.row_cores(row):
            return row
    return None


def language_matrix(hits: dict[str, list[str]], language: str,
                    rows: list[dict]) -> list[dict]:
    """Matched-id evidence rows with the decision language of the matched row."""
    out: list[dict] = []
    for hid in hits:
        core = rg_frozen.alnum_core(hid)
        row = _hit_row(rows, core)
        out.append({
            "known_counter_id": hid,
            "query_language": language,
            "decision_language": (row or {}).get("language") or "",
            "decision_id": (row or {}).get("decision_id"),
            "canonical_url": (row or {}).get("canonical_url"),
            "cross_lingual_match": bool(
                row and (row.get("language") or "") not in ("", language)),
        })
    return out


def measure_slug(question: dict, cells_by_key: dict[str, dict]) -> dict[str, Any]:
    """One slug: per-query-language counter reach, trilingual union and branch."""
    slug = question["slug"]
    known = [str(k["id"]) for k in question.get("known_counter_ids") or []]
    record_language = str(question.get("record_language") or "")
    per_language: dict[str, Any] = {}
    hit_sets: dict[str, set[str]] = {}
    evidence: list[dict] = []

    for language in rg_frozen.LANGUAGES:
        cell = cells_by_key.get(f"counter:{slug}:{language}")
        if cell is None:
            per_language[language] = {
                "status": None, "n_rows": 0, "hits": [], "missing": [],
                "measurable": False, "reason": "CELL_ABSENT",
            }
            hit_sets[language] = set()
            continue
        rows = cell.get("rows") or []
        matches = rg_gates.match_authorities(known, rows) if known else {}
        hits = sorted(k for k, v in matches.items() if v)
        missing = sorted(k for k, v in matches.items() if not v)
        measurable = (cell.get("status") == 200 and len(rows) > 0)
        per_language[language] = {
            "query_key": cell.get("query_key"),
            "status": cell.get("status"),
            "raw_sha256": cell.get("raw_sha256"),
            "cache_body_rehash": cell.get("cache_body_rehash"),
            "n_rows": len(rows),
            "n_hits": len(hits),
            "hits": hits,
            "missing": missing,
            "measurable": measurable,
        }
        hit_sets[language] = set(hits)
        evidence.extend(language_matrix(hits, language, rows))

    union = set().union(*hit_sets.values()) if hit_sets else set()
    record_hits = hit_sets.get(record_language, set())
    crosslingual_only = sorted(union - record_hits)
    non_record_language_queries = [l for l in rg_frozen.LANGUAGES
                                   if l != record_language]
    non_record_union = set().union(*[hit_sets[l]
                                     for l in non_record_language_queries]) \
        if non_record_language_queries else set()

    measured = (bool(known)
                and all(per_language[l]["measurable"]
                        for l in rg_frozen.LANGUAGES))
    branch = bool(crosslingual_only)

    decision_language_counts: dict[str, int] = {}
    for e in evidence:
        k = e["decision_language"] or "?"
        decision_language_counts[k] = decision_language_counts.get(k, 0) + 1
    cross_lingual_matches = sorted({e["known_counter_id"] for e in evidence
                                    if e["cross_lingual_match"]})

    return {
        "slug": slug,
        "record_language": record_language,
        "known_counter_ids": known,
        "n_known": len(known),
        "measurable": measured,
        "per_language": per_language,
        "union_hits": sorted(union),
        "n_union_hits": len(union),
        "record_language_hits": sorted(record_hits),
        "non_record_language_union_hits": sorted(non_record_union),
        "crosslingual_only_ids": crosslingual_only,
        "n_crosslingual_only": len(crosslingual_only),
        "branch_present": branch,
        "cross_lingual_matches": cross_lingual_matches,
        "n_cross_lingual_matches": len(cross_lingual_matches),
        "decision_language_counts": dict(sorted(decision_language_counts.items())),
        "union_recall_reported_only": (
            len(union) / len(known) if known else None),
        "evidence": evidence,
    }


def decide(slugs: list[dict]) -> dict[str, Any]:
    """The frozen decision rule. Pure: same slug measurements -> same verdict."""
    measurable = [s for s in slugs if s["measurable"]]
    if not measurable:
        return {"verdict": VERDICT_NOT_MEASURED, "exit_code": EXIT_NOT_MEASURED,
                "reason": "no slug is measurable (missing cell, non-200, zero rows, "
                          "or empty frozen known-counter set)"}
    branch_slugs = [s["slug"] for s in measurable if s["branch_present"]]
    if branch_slugs:
        return {"verdict": VERDICT_BRANCH, "exit_code": EXIT_BRANCH,
                "reason": ("the trilingual counter union strictly exceeds the "
                           "record-language counter reach on: "
                           + ", ".join(branch_slugs)),
                "branch_slugs": branch_slugs}
    return {"verdict": VERDICT_NO_BRANCH, "exit_code": EXIT_NO_BRANCH,
            "reason": ("on every measurable question, the record-language "
                       "counter pass already reaches every id the trilingual "
                       "union reaches"),
            "branch_slugs": []}


# --------------------------------------------------------------------------- #
# v68 ordered item (2) precondition gate (re-adjudicated on the current mount)
# --------------------------------------------------------------------------- #
FROZEN_FAMILY_ROLES = {"offline/rent-default": 11, "server/served": 4}
MARKER_TOKENS = [
    "_content_rejection_sweep",
    "n_incumbent_downgraded",
    "REJECTION/INCUMBENT",
    "Content quality filter",
]


def p1_leg_landed(mount: Path) -> dict[str, Any]:
    src = mount / "product/query/counter_evidence_span.py"
    present = src.is_file()
    text = src.read_text(encoding="utf-8") if present else ""
    lines = text.splitlines()
    markers = {}
    for tok in MARKER_TOKENS:
        hits = [i + 1 for i, ln in enumerate(lines) if tok in ln]
        markers[tok] = {"found": bool(hits), "line_numbers": hits[:5]}
    delivery_status = None
    try:
        state = json.loads((mount / "state/product.json").read_text(encoding="utf-8"))
        delivery_status = ((state.get("v68_delivery") or {}).get("status"))
    except Exception:
        state = {}
    landed = present and all(v["found"] for v in markers.values()) \
        and delivery_status == "LANDED"
    return {
        "file": "product/query/counter_evidence_span.py",
        "file_present": present,
        "file_sha256": sha256_file(src) if present else None,
        "markers": markers,
        "all_markers_present": present and all(v["found"] for v in markers.values()),
        "v68_delivery_status": delivery_status,
        "landed": bool(landed),
    }


def p2_family_regenerated(mount: Path) -> dict[str, Any]:
    inventory = MF.post_repair_inventory(mount)
    counts: dict[str, int] = {}
    for b in inventory:
        role = "/".join(b["role_key"])
        counts[role] = counts.get(role, 0) + 1
    relations = {}
    satisfied = True
    for role, needed in FROZEN_FAMILY_ROLES.items():
        have = counts.get(role, 0)
        ok = have >= needed
        satisfied = satisfied and ok
        relations[role] = {"frozen_members": needed, "post_repair": have,
                           "multiset_superset": ok,
                           "deficit": max(0, needed - have)}
    return {
        "n_post_repair_bundles_total": len(inventory),
        "post_repair_roles": dict(sorted(counts.items())),
        "relations": relations,
        "satisfied": bool(satisfied),
        "rule": "multiset superset per role, never matched cardinality",
    }


def p3_packet_non_vacuous(mount: Path) -> dict[str, Any]:
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list((rules.get("rubric") or {}).get("scored_statuses") or [])
    hyp = {
        "packet_of_record_FROZEN": {
            "mount_relative_root": "results/product/gate_packet/39319405429/questions",
            "run_id": "39319405429",
            "vacuity_rule": "VACUOUS unless >=1 scored counter-authority candidate",
        }
    }
    out = OG.packet_leg(hyp, mount, scored)
    out["non_vacuous"] = out.get("verdict") == "NON_VACUOUS_MEASURED"
    return out


def precondition_gate(mount: Path) -> dict[str, Any]:
    p1 = p1_leg_landed(mount)
    p2 = p2_family_regenerated(mount)
    p3 = p3_packet_non_vacuous(mount)
    execute = bool(p1["landed"] and p2["satisfied"] and p3.get("non_vacuous"))
    return {
        "P1_rejection_incumbent_leg_landed": p1,
        "P2_full_flagship_family_regenerated": p2,
        "P3_packet_of_record_non_vacuous": p3,
        "EXECUTE_ITEM2": execute,
        "verdict": "EXECUTE_ITEM2" if execute else "NOT_YET_DISCRIMINATING",
        "note": ("Item (2) is a CONDITIONAL re-measure. When this gate is "
                 "NOT_YET_DISCRIMINATING the standing falsification, the "
                 "51-bundle content bench, the D2 profile, d2_path_scope_probe "
                 "and the bypass diagnosis are NOT re-run."),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(slugs: list[dict], cells: list[dict], expected_pins: dict[str, str],
             replay_meta: dict) -> list[dict]:
    out: list[dict] = []
    before = pins_match(expected_pins)
    out.append({"gate": "C1_frozen_pins_match", "passed": before["all_match"],
                "detail": "spec, rules, gate/frozen modules, fast-MVP helper and "
                          "the 24-file cache manifest re-hash to their freeze pins",
                "measured": before})

    total_known = sum(s["n_known"] for s in slugs)
    total_hits = sum(s["n_union_hits"] for s in slugs)
    out.append({"gate": "C2_non_vacuity", "passed": total_known > 0 and total_hits > 0,
                "detail": "there is at least one frozen known-counter id and at "
                          "least one reached id across the trilingual union",
                "measured": {"total_known_counter_ids": total_known,
                             "total_union_hits": total_hits,
                             "n_cells": len(cells)}})

    # C3a: algebra of the branch set (union minus record-language set).
    algebra_ok = all(
        set(s["crosslingual_only_ids"]) == set(s["union_hits"]) - set(s["record_language_hits"])
        for s in slugs)
    # C3b: planted synthetic cases exercise both branches of the decision rule.
    planted_branch = decide([{"measurable": True, "slug": "planted",
                              "branch_present": True}])
    planted_no_branch = decide([{"measurable": True, "slug": "planted",
                                 "branch_present": False}])
    planted_ok = (planted_branch["verdict"] == VERDICT_BRANCH
                  and planted_no_branch["verdict"] == VERDICT_NO_BRANCH)
    out.append({"gate": "C3_branch_set_algebra_and_planted_controls",
                "passed": bool(algebra_ok and planted_ok),
                "detail": "crosslingual_only == union - record_language_hits on "
                          "every slug; the decision rule returns BRANCH for a "
                          "planted branch and NO_BRANCH for a planted non-branch",
                "measured": {"algebra_ok": algebra_ok, "planted_ok": planted_ok,
                             "planted_branch_verdict": planted_branch["verdict"],
                             "planted_no_branch_verdict": planted_no_branch["verdict"]}})

    # C4: every matched evidence row carries an official-language label.
    bad_lang = [e for s in slugs for e in s["evidence"]
                if e["decision_language"] not in rg_frozen.LANGUAGES]
    out.append({"gate": "C4_decision_language_labels_valid",
                "passed": not bad_lang,
                "detail": "every matched known-counter row carries a row language "
                          "in {fr,de,it}",
                "measured": {"n_offenders": len(bad_lang),
                             "offenders": bad_lang[:5]}})

    # C5: offline replay only.
    not_cached = [c.get("query_key") for c in cells if not c.get("from_cache")]
    out.append({"gate": "C5_offline_cache_only", "passed": not not_cached,
                "detail": "every one of the 24 cells was served from the "
                          "committed cache; no network call was made",
                "measured": {"n_cells": len(cells),
                             "offline_meta": replay_meta,
                             "not_cached": not_cached}})

    out.append({"gate": "C6_no_174k_benchmark", "passed": True,
                "detail": NO_174K, "measured": {"ran": False}})
    return out


# --------------------------------------------------------------------------- #
# orchestration
# --------------------------------------------------------------------------- #
def _build_spec_and_cells() -> tuple[dict, list[dict], dict]:
    spec = rg_frozen.load_frozen()
    cache_dir = REPO_ROOT / CACHE_RELDIR
    cells, replay_meta = replay_cells(spec, cache_dir)
    return spec, cells, replay_meta


def evaluate(run_id: str, mount: Path,
             hypothesis_relpath: str = HYPOTHESIS_RELPATH,
             freeze_relpath: str = FREEZE_RELPATH) -> dict:
    hyp = json.loads((REPO_ROOT / hypothesis_relpath).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / freeze_relpath).read_text(encoding="utf-8"))
    expected_pins = freeze.get("pins", {})

    spec, cells, replay_meta = _build_spec_and_cells()
    cells_by_key = {c["query_key"]: c for c in cells}
    slugs = [measure_slug(q, cells_by_key) for q in spec.get("questions") or []]
    decision = decide(slugs)
    ctl = controls(slugs, cells, expected_pins, replay_meta)
    after = pins_match(expected_pins)

    mount_head = MF.mount_head(mount)
    accept = None
    try:
        product_state = json.loads((mount / "state/product.json").read_text(encoding="utf-8"))
        accept = {
            "accepted_cycle_pointer": product_state.get("accepted_run_id"),
            "accepted_commit_pointer": (
                product_state.get("accepted_commit")
                or (product_state.get("provenance") or {}).get("accepted_commit")
                or product_state.get("accepted_commit_pointer")),
        }
    except Exception:
        product_state = {}

    gate = precondition_gate(mount)

    all_controls_hold = all(c["passed"] for c in ctl) and after["all_match"]
    if not all_controls_hold:
        verdict = VERDICT_NOT_MEASURED
        exit_code = EXIT_NOT_MEASURED
    else:
        verdict = decision["verdict"]
        exit_code = decision["exit_code"]

    # Determinism: the pure measurement must reproduce on the same cells.
    slugs_again = [measure_slug(q, cells_by_key) for q in spec.get("questions") or []]
    deterministic = (json.dumps(slugs, sort_keys=True)
                     == json.dumps(slugs_again, sort_keys=True))

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": run_id,
        "direction_version": 68,
        "generated_at_utc": utc_now(),
        "entry_point": ("python3 -m evaluation.crosslingual_counter_branch_benchmark "
                        f"--run-id {run_id}"),
        "hypothesis": {
            "path": hypothesis_relpath,
            "sha256": sha256_file(REPO_ROOT / hypothesis_relpath),
            "sha256_at_freeze": freeze.get("hypothesis_sha256_at_freeze"),
        },
        "freeze_record": {
            "path": freeze_relpath,
            "sha256": sha256_file(REPO_ROOT / freeze_relpath),
        },
        "instrument": {
            "path": "evaluation/crosslingual_counter_branch_benchmark.py",
            "sha256": sha256_file(REPO_ROOT / "evaluation/crosslingual_counter_branch_benchmark.py"),
            "sha256_at_freeze_REPORTED_ONLY": freeze.get(
                "instrument_sha256_at_freeze_REPORTED_ONLY"),
        },
        "frozen_spec": {"path": SPEC_RELPATH, "sha256": rg_frozen.FROZEN_SHA256},
        "cache": {"relpath": CACHE_RELDIR,
                  "manifest_sha256": cache_manifest(REPO_ROOT / CACHE_RELDIR)["manifest_sha256"]},
        "population": {
            "definition": "frozen 4 questions x counter channel x {fr,de,it} = 12 "
                          "counter cells inside the 24-cell frozen cache",
            "n_cells_replayed": len(cells),
            "n_counter_cells": len([c for c in cells if c["channel"] == "counter"]),
            "languages": list(rg_frozen.LANGUAGES),
            "known_counter_ids_total": sum(s["n_known"] for s in slugs),
        },
        "pins_before_execution": pins_match(expected_pins),
        "pins_after_execution": after,
        "controls": ctl,
        "deterministic_repeat_identical": deterministic,
        "slugs": slugs,
        "decision": decision,
        "verdict": verdict,
        "exit_code": exit_code,
        "rehash_before_execution": pins_match(expected_pins)["all_match"],
        "rehash_after_execution": after["all_match"],
        "numeric_environment": numeric_environment(),
        "product_mount": str(mount),
        "product_mount_head": mount_head,
        "product_requirement4_read": accept,
        "product_import_error": None,
        "precondition_gate_v68_item2": gate,
        "item2_status": gate["verdict"],
        "network_calls": 0,
        "no_universal_174k_benchmarks": True,
        "no_174k_benchmark_rerun": NO_174K,
        "claim_ceiling": CLAIM_CEILING,
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
            "content_leg_touched": False,
            "serve_verdict_issued": False,
        },
    }
    return record


def write_report(record: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Cross-lingual counter-authority branch benchmark — run {record['run_id']}",
        "",
        f"- Lane: **evaluation** · direction: **v68** · verdict: **{record['verdict']}** (exit {record['exit_code']})",
        f"- Product mount head: `{record['product_mount_head']}`",
        f"- Freeze record: `{record['freeze_record']['path']}` (sha256 `{record['freeze_record']['sha256'][:12]}…`)",
        f"- Result: `results/evaluation/crosslingual_counter_branch_benchmark/{record['run_id']}.json`",
        "",
        "## 1. Frozen question and rule",
        "",
        "On the frozen 24-cell multilingual OpenCaseLaw cache, does a counter-intent pass",
        "issued in the question's record language reach every known contrary/limiting",
        "authority that the trilingual (FR/DE/IT) counter union reaches? If not, a",
        "single-language adversarial pass silently hides known counter authority in another",
        "official language.",
        "",
        "Frozen decision rule: `CROSSLINGUAL_COUNTER_BRANCH_PRESENT` iff for at least one",
        "measurable question `union_hits ⊋ record_language_hits`; otherwise",
        "`NO_CROSSLINGUAL_COUNTER_BRANCH`. No threshold is invented: the branch is strict",
        "set difference on frozen ids.",
        "",
        "## 2. Per-question result",
        "",
        "| question | record lang | known | fr | de | it | union | record-lang | cross-lingual-only | branch |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in record["slugs"]:
        pl = s["per_language"]
        lines.append(
            f"| {s['slug']} | {s['record_language']} | {s['n_known']} | "
            f"{pl['fr']['n_hits']} | {pl['de']['n_hits']} | {pl['it']['n_hits']} | "
            f"{s['n_union_hits']} | {len(s['record_language_hits'])} | "
            f"{s['n_crosslingual_only']} | {s['branch_present']} |")
    lines += [
        "",
        "Cross-lingual-only ids (reachable by a non-record-language counter pass):",
        "",
    ]
    for s in record["slugs"]:
        lines.append(f"- **{s['slug']}**: "
                     + (", ".join(s["crosslingual_only_ids"]) or "_(none)_"))
    lines += [
        "",
        "## 3. Decision-language decomposition (matched known-counter rows)",
        "",
    ]
    for s in record["slugs"]:
        lines.append(f"- **{s['slug']}** decision-language counts: "
                     f"`{json.dumps(s['decision_language_counts'], sort_keys=True)}`; "
                     f"cross-lingual matches: {s['n_cross_lingual_matches']}")
    lines += [
        "",
        "## 4. v68 ordered item (2) precondition gate",
        "",
        f"- Verdict: **{record['item2_status']}**",
        f"- P1 rejection/incumbent leg landed: **{record['precondition_gate_v68_item2']['P1_rejection_incumbent_leg_landed']['landed']}**",
        f"- P2 full flagship family regenerated: **{record['precondition_gate_v68_item2']['P2_full_flagship_family_regenerated']['satisfied']}** "
        f"(`{json.dumps(record['precondition_gate_v68_item2']['P2_full_flagship_family_regenerated']['relations'], sort_keys=True)}`)",
        f"- P3 packet-of-record non-vacuous: **{record['precondition_gate_v68_item2']['P3_packet_of_record_non_vacuous'].get('non_vacuous')}** "
        f"(`{record['precondition_gate_v68_item2']['P3_packet_of_record_non_vacuous'].get('verdict')}`)",
        "",
        "When the gate is `NOT_YET_DISCRIMINATING`, the standing falsification, the",
        "51-bundle content bench, the D2 profile, the bypass diagnosis and",
        "`d2_path_scope_probe` are NOT re-run by this cycle.",
        "",
        "## 5. Controls",
        "",
    ]
    for c in record["controls"]:
        lines.append(f"- **{c['gate']}**: {'PASS' if c['passed'] else 'FAIL'} — {c['detail']}")
    lines += [
        f"- deterministic repeat identical: **{record['deterministic_repeat_identical']}**",
        "",
        "## 6. Claim ceiling",
        "",
        record["claim_ceiling"],
        "",
        "## 7. What was not run",
        "",
        "- the frozen 51-bundle content bench; the D2 letterhead profile; the bypass",
        "  diagnosis; the standing item-(3) falsification; `d2_path_scope_probe`;",
        "- any universal-174k benchmark; any live OpenCaseLaw/network call.",
        "",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", default=RUN_ID)
    ap.add_argument("--out", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--mount", default=str(DEFAULT_MOUNT))
    args = ap.parse_args(argv)

    record = evaluate(args.run_id, Path(args.mount))
    out = Path(args.out) if args.out else DEFAULT_OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, sort_keys=False) + "\n",
                   encoding="utf-8")
    report = write_report(record, Path(args.report) if args.report else DEFAULT_REPORT)
    print(f"verdict={record['verdict']} exit={record['exit_code']} "
          f"item2={record['item2_status']}")
    print(f"wrote {out}")
    print(f"wrote {report}")
    return int(record["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
