#!/usr/bin/env python3
"""Fast-MVP shipped-family known-authority pool recall (evaluation run 48770656142).

WHAT THIS IS
------------
The smallest executable retrieval/counter-authority benchmark that can
falsify the PRODUCT on its OWN shipped bytes: for every bundle Product ships
under ``results/product/offline_slice/`` and ``results/product/server_slice/``
that carries ``provenance.counter_evidence_span.content_filter`` (the 51-member
"ordered-work-(1)+(2) success" family), this instrument asks whether the
retrieved decision pool still contains

  * the FROZEN known relevant authority ids, and
  * the FROZEN known contrary/limiting authority ids,

of the frozen question that bundle serves - plus a REPORTED-ONLY read of the
query-language coverage, source validity, duplicate composition and
decision-language composition of those shipped pools.

It is freeze-first: ``evaluation/FAST_MVP_SHIPPED_FAMILY_POOL_RECALL_48770656142_HYPOTHESIS_V1.json``
fixes the question, the population, the admissibility rule, every leg, the
verdict vocabulary, the exit codes and the controls before any shipped
decision id is compared with any frozen id.

REUSE-FIRST (nothing re-implemented, hash-pinned in the FREEZE record)
---------------------------------------------------------------------
* ``evaluation.retrieval_gate.frozen``  -> ``alnum_core``, ``normalize_text``,
  ``load_frozen``, ``FROZEN_SHA256``
* ``evaluation.retrieval_gate.gates``   -> ``match_authorities``, ``row_cores``,
  ``_pool`` plus the four ACCEPTED gates called directly on synthesized query
  records: ``authority_recall``, ``known_counter_recall``,
  ``source_rows_valid``, ``unique_ids``
* ``evaluation.multilingual_counter_probe_validity`` -> ``classify_query_language``,
  ``LANG_MARKERS``, ``LANG_TIE_ORDER``, ``distinct_ranked_sequences``,
  ``distinct_sets``, ``_decision_languages``, ``numeric_environment``
* ``evaluation.post_repair_family_ca_falsifier`` -> ``mount_head``, ``_role_key``

Shipped bundle rows already carry every field the accepted gates read
(``decision_id``, ``canonical_url``, ``language``, ``court``,
``docket_number``, ``title``, ``regeste``, ``snippet``), so rows are passed
through UNTRANSFORMED.

Admissibility is filename-stem set identity with a frozen slug. There is no
analyst subject mapping of any kind, which is exactly why this does not repeat
the retracted ``product_counter_recall`` claim: that retraction was caused by
an analyst query->bundle mapping. This instrument measures POOL PRESENCE (the
retrieval leg) only and never claims anything about the counter channel's
behaviour.

Exit codes:
  0  SHIPPED_FAMILY_POOL_REACH_HELD   (controls held, H_A1 and H_A2 both hold)
  1  SHIPPED_FAMILY_POOL_REACH_LOST   (controls held, H_A1 or H_A2 failed)
  2  NOT_MEASURED_VACUOUS             (control failure / drift / empty population)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import multilingual_counter_probe_validity as M  # noqa: E402
from evaluation import post_repair_family_ca_falsifier as MD  # noqa: E402
from evaluation.retrieval_gate import frozen as FG  # noqa: E402
from evaluation.retrieval_gate import gates as G  # noqa: E402

SCHEMA = "lex-evaluation-fast-mvp-shipped-family-pool-recall/1"
HYPOTHESIS_RELPATH = (
    "evaluation/FAST_MVP_SHIPPED_FAMILY_POOL_RECALL_48770656142_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/FAST_MVP_SHIPPED_FAMILY_POOL_RECALL_48770656142_FREEZE_V1.json")
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/fast_mvp_shipped_family_pool_recall"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_HELD = 0
EXIT_LOST = 1
EXIT_VACUOUS = 2

VERDICT_HELD = "SHIPPED_FAMILY_POOL_REACH_HELD"
VERDICT_LOST = "SHIPPED_FAMILY_POOL_REACH_LOST"
VERDICT_VACUOUS = "NOT_MEASURED_VACUOUS"

COV_COMPLETE = "QUERY_LANGUAGE_COVERAGE_COMPLETE"
COV_INCOMPLETE = "QUERY_LANGUAGE_COVERAGE_INCOMPLETE"

FROZEN_SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
MEMBERS_SHA256 = "c680b854c49b16f9316e3022eb08be0e531811fea1b2f6ae8927da4d1ebb2d1d"


# --------------------------------------------------------------------------- #
# primitives
# --------------------------------------------------------------------------- #
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def members_digest(paths: list[str]) -> str:
    """Frozen recipe: sha256(utf8('\\n'.join(sorted(paths)) + '\\n'))."""
    return hashlib.sha256(("\n".join(sorted(paths)) + "\n").encode("utf-8")).hexdigest()


def bundle_stem(relpath: str) -> str:
    name = relpath.rsplit("/", 1)[-1]
    return name[: -len(".bundle.json")] if name.endswith(".bundle.json") else name


def gate_row(row: dict) -> dict:
    """Pass a shipped bundle decision through UNTRANSFORMED (it already carries
    every field the accepted gates read)."""
    return row


# --------------------------------------------------------------------------- #
# population
# --------------------------------------------------------------------------- #
def enumerate_shipped_family(mount: Path) -> list[str]:
    found: list[str] = []
    for slice_dir in ("offline_slice", "server_slice"):
        base = mount / "results" / "product" / slice_dir
        if not base.is_dir():
            continue
        for bundle in sorted(base.glob("*/*.bundle.json")):
            try:
                doc = load_json(bundle)
            except Exception:
                continue
            ces = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
            if isinstance(ces, dict) and "content_filter" in ces:
                found.append(str(bundle.relative_to(mount)))
    return found


def build_population(hyp: dict, mount: Path) -> dict:
    pop = hyp["population_FROZEN"]
    members = enumerate_shipped_family(mount)
    digest = members_digest(members)

    role_counts: dict[str, int] = {}
    admitted: dict[str, list[str]] = {}
    excluded: dict[str, list[str]] = {}
    records: list[dict] = []
    errors: list[dict] = []

    frozen_slugs = set(hyp["frozen_ground_truth"]["authority_ids_by_slug"])

    for rel in members:
        path = mount / rel
        stem = bundle_stem(rel)
        kind = "server" if "/server_slice/" in rel else "offline"
        role = f"{kind}/{stem}"
        role_counts[role] = role_counts.get(role, 0) + 1
        if not path.is_file():
            errors.append({"path": rel, "error": "missing"})
            continue
        try:
            doc = load_json(path)
        except Exception as exc:  # pragma: no cover - corrupt bytes are a control failure
            errors.append({"path": rel, "error": f"unreadable: {exc}"})
            continue
        decisions = doc.get("decisions") or []
        query = str(doc.get("query") or "")
        lang = M.classify_query_language(query)
        rec = {
            "path": rel,
            "stem": stem,
            "role": role,
            "query": query,
            "query_sha256": M.sha256_text(query),
            "query_language": lang,
            "n_decisions": len(decisions),
            "sha256": sha256_file(path),
            "admitted": stem in frozen_slugs,
            "admitted_to": stem if stem in frozen_slugs else None,
            "decisions": decisions,
        }
        records.append(rec)
        if rec["admitted"]:
            admitted.setdefault(stem, []).append(rel)
        else:
            excluded.setdefault(role, []).append(rel)

    return {
        "mount_head": MD.mount_head(mount),
        "members": members,
        "members_count": len(members),
        "members_sha256": digest,
        "expected_members_sha256": pop["expected_members_sha256"],
        "members_match": digest == pop["expected_members_sha256"],
        "count_match": len(members) == pop["expected_member_count"],
        "role_counts": dict(sorted(role_counts.items())),
        "expected_role_counts": pop["expected_role_counts"],
        "role_counts_match": role_counts == pop["expected_role_counts"],
        "admitted_by_slug": {k: sorted(v) for k, v in sorted(admitted.items())},
        "excluded_by_role": {k: sorted(v) for k, v in sorted(excluded.items())},
        "records": records,
        "errors": errors,
    }


# --------------------------------------------------------------------------- #
# leg A - claim-bearing pool recall
# --------------------------------------------------------------------------- #
def _queries_for(slug: str, records: list[dict]) -> list[dict]:
    """Synthesized accepted-gate query records for one frozen slug.

    ``channel`` is always "baseline" (a shipped bundle is a baseline search of
    its own query) and ``language`` is the frozen deterministic classifier's
    answer for that bundle's own query string - not an analyst judgement.
    """
    out = []
    for rec in records:
        if not rec["admitted"] or rec["admitted_to"] != slug:
            continue
        out.append({
            "query_key": rec["path"],
            "slug": slug,
            "channel": "baseline",
            "language": rec["query_language"],
            "status": 200,
            "rows": [gate_row(r) for r in rec["decisions"]],
        })
    return out


def leg_a(hyp: dict, population: dict) -> dict:
    spec = FG.load_frozen()
    questions = {q["slug"]: q for q in spec["questions"]}
    records = population["records"]
    per_slug: dict[str, dict] = {}

    for slug in sorted(hyp["frozen_ground_truth"]["authority_ids_by_slug"]):
        question = questions[slug]
        queries = _queries_for(slug, records)
        admitted_paths = population["admitted_by_slug"].get(slug, [])

        # --- accepted gates, called directly --------------------------------
        authority_gates = G.authority_recall(question, queries)
        counter_gate = G.known_counter_recall(question, queries)
        source_gate = G.source_rows_valid(question, queries)
        dup_gate = G.unique_ids(question, queries)

        union_auth = next(g for g in authority_gates
                          if g["gate"] == f"authority::baseline_recall::{slug}")
        # per-language authority gates are REPORTED_ONLY here: the claim-bearing
        # bar is the union, and the language split is disclosed, not gated.
        auth_by_lang = [g for g in authority_gates
                        if g["gate"].startswith(f"authority::baseline_lang_recall::{slug}::")]

        frozen_counter = [c["id"] for c in question.get("known_counter_ids") or []]
        frozen_auth = list(question.get("authority_ids") or [])

        counter_hits = list(counter_gate.get("measured", {}).get("hits") or [])
        counter_missing = list(counter_gate.get("measured", {}).get("missing") or [])
        auth_hits = list(union_auth.get("measured", {}).get("hits") or [])
        auth_missing = list(union_auth.get("measured", {}).get("missing") or [])

        # --- independent cross-check with the accepted matcher ---------------
        concat_rows: list[dict] = []
        for rec in records:
            if rec["admitted"] and rec["admitted_to"] == slug:
                concat_rows.extend(rec["decisions"])
        direct_counter = G.match_authorities(frozen_counter, concat_rows)
        direct_auth = G.match_authorities(frozen_auth, concat_rows)
        direct_counter_hits = sorted(a for a, c in direct_counter.items() if c)
        direct_auth_hits = sorted(a for a, c in direct_auth.items() if c)

        # --- per-bundle reach + ranks (REPORTED_ONLY) -----------------------
        per_bundle = []
        best_rank: dict[str, dict] = {}
        union_from_bundles: set[str] = set()
        union_auth_from_bundles: set[str] = set()
        ranked_sequences: list[tuple] = []
        id_sets: list[tuple] = []

        for rec in records:
            if not (rec["admitted"] and rec["admitted_to"] == slug):
                continue
            m_c = G.match_authorities(frozen_counter, rec["decisions"])
            m_a = G.match_authorities(frozen_auth, rec["decisions"])
            c_hits = sorted(a for a, c in m_c.items() if c)
            a_hits = sorted(a for a, c in m_a.items() if c)
            union_from_bundles.update(c_hits)
            union_auth_from_bundles.update(a_hits)
            ranked = tuple(str(d.get("decision_id")) for d in rec["decisions"])
            ranked_sequences.append(ranked)
            id_sets.append(tuple(sorted(str(d.get("decision_id")) for d in rec["decisions"])))
            for fid in c_hits + a_hits:
                for idx, d in enumerate(rec["decisions"], start=1):
                    core = G.frozen.alnum_core(d.get("decision_id"))
                    if core and core == G.frozen.alnum_core(fid):
                        prev = best_rank.get(fid)
                        if prev is None or idx < prev["rank"]:
                            best_rank[fid] = {"rank": idx, "path": rec["path"]}
                        break
            per_bundle.append({
                "path": rec["path"],
                "n_decisions": rec["n_decisions"],
                "query_language": rec["query_language"],
                "counter_present_ids": c_hits,
                "counter_absent_ids": sorted(set(frozen_counter) - set(c_hits)),
                "authority_present_ids": a_hits,
                "authority_absent_ids": sorted(set(frozen_auth) - set(a_hits)),
            })

        top_k = spec["top_k"]["baseline"]
        rank_report = {
            fid: {**best_rank[fid], "within_top_k": best_rank[fid]["rank"] <= top_k}
            for fid in sorted(best_rank)
        }

        per_slug[slug] = {
            "admitted_bundle_count": len(admitted_paths),
            "admitted_bundle_paths": admitted_paths,
            "frozen_authority_ids": frozen_auth,
            "frozen_known_counter_ids": frozen_counter,
            "authority": {
                "present_ids": auth_hits,
                "absent_ids": auth_missing,
                "recall": (len(auth_hits) / len(frozen_auth)) if frozen_auth else None,
                "measurable": bool(frozen_auth),
                "gate": union_auth,
                "cross_check_direct_match_hits": direct_auth_hits,
                "cross_check_agrees": direct_auth_hits == auth_hits,
                "per_language_reported_only": auth_by_lang,
            },
            "known_counter": {
                "present_ids": counter_hits,
                "absent_ids": counter_missing,
                "recall": (len(counter_hits) / len(frozen_counter)) if frozen_counter else None,
                "measurable": bool(frozen_counter),
                "gate": counter_gate,
                "cross_check_direct_match_hits": direct_counter_hits,
                "cross_check_agrees": direct_counter_hits == counter_hits,
            },
            "union_equals_concat_check": {
                "counter_union_from_bundles": sorted(union_from_bundles),
                "counter_direct_concat": direct_counter_hits,
                "counter_agrees": sorted(union_from_bundles) == direct_counter_hits,
                "authority_union_from_bundles": sorted(union_auth_from_bundles),
                "authority_direct_concat": direct_auth_hits,
                "authority_agrees": sorted(union_auth_from_bundles) == direct_auth_hits,
            },
            "best_rank_reported_only": rank_report,
            "per_bundle_reported_only": per_bundle,
            "distinct_ranked_sequences_reported_only": M.distinct_ranked_sequences(ranked_sequences),
            "distinct_id_sets_reported_only": M.distinct_sets(id_sets),
            "source_validity_reported_only": source_gate,
            "duplicate_ids_reported_only": dup_gate,
            "decision_languages_reported_only": M._decision_languages(
                {"decisions": concat_rows}),
            "union_row_count": len(concat_rows),
        }

    counter_slugs = [s for s, v in per_slug.items() if v["frozen_known_counter_ids"]]
    auth_slugs = [s for s, v in per_slug.items() if v["frozen_authority_ids"]]

    h_a1_failures = [s for s in counter_slugs
                     if not per_slug[s]["known_counter"]["present_ids"]]
    h_a2_failures = [s for s in auth_slugs
                     if not per_slug[s]["authority"]["present_ids"]]

    return {
        "per_slug": per_slug,
        "slugs_with_counter_set": counter_slugs,
        "slugs_with_authority_set": auth_slugs,
        "H_A1": {
            "statement": hyp["hypotheses"]["H_A1"],
            "evaluated_slugs": counter_slugs,
            "falsified": bool(h_a1_failures),
            "falsified_on": h_a1_failures,
            "holds_on": [s for s in counter_slugs if s not in h_a1_failures],
        },
        "H_A2": {
            "statement": hyp["hypotheses"]["H_A2"],
            "evaluated_slugs": auth_slugs,
            "falsified": bool(h_a2_failures),
            "falsified_on": h_a2_failures,
            "holds_on": [s for s in auth_slugs if s not in h_a2_failures],
        },
    }


# --------------------------------------------------------------------------- #
# leg B - REPORTED_ONLY query-language coverage
# --------------------------------------------------------------------------- #
def leg_b(hyp: dict, population: dict) -> dict:
    languages = hyp["frozen_ground_truth"]["required_languages"]
    records = population["records"]
    cells: dict[str, dict] = {}
    covered = 0
    total = 0
    for slug in sorted(hyp["frozen_ground_truth"]["authority_ids_by_slug"]):
        per_lang: dict[str, dict] = {}
        for lang in languages:
            total += 1
            hits = [r["path"] for r in records
                    if r["admitted"] and r["admitted_to"] == slug
                    and r["query_language"] == lang]
            per_lang[lang] = {"n_admitted_bundles": len(hits), "paths": hits,
                              "covered": bool(hits)}
            if hits:
                covered += 1
        cells[slug] = per_lang
    return {
        "status": "REPORTED_ONLY",
        "statement": hyp["hypotheses"]["H_B_reported_only"],
        "required_languages": languages,
        "cells": cells,
        "cells_covered": covered,
        "cells_total": total,
        "holds": covered == total,
        "verdict": COV_COMPLETE if covered == total else COV_INCOMPLETE,
        "note": ("Extends accepted-adjacent cycle 48445475600 (15-member probe "
                 "family + 3-language packet) to the shipped 48-bundle offline "
                 "family. Reported-only: it never affects the exit code."),
    }


# --------------------------------------------------------------------------- #
# leg C - REPORTED_ONLY source / duplicate / language composition
# --------------------------------------------------------------------------- #
def leg_c(hyp: dict, population: dict, leg_a_out: dict) -> dict:
    """REPORTED_ONLY composition of each slug's shipped pool.

    Source validity and duplicate gates are already computed by the accepted
    gates inside leg A and are referenced here rather than recomputed; this leg
    adds only the bundle-level query-string composition.
    """
    out = {}
    for slug, blk in sorted(leg_a_out["per_slug"].items()):
        recs = [r for r in population["records"]
                if r["admitted"] and r["admitted_to"] == slug]
        out[slug] = {
            "n_admitted_bundles": len(recs),
            "distinct_query_strings": sorted({r["query"] for r in recs}),
            "distinct_query_shas": sorted({r["query_sha256"] for r in recs}),
            "query_languages": sorted({r["query_language"] for r in recs}),
            "source_rows_valid": blk["source_validity_reported_only"],
            "unique_ids": blk["duplicate_ids_reported_only"],
            "union_row_count": blk["union_row_count"],
        }
    return {"status": "REPORTED_ONLY", "per_slug": out}


# --------------------------------------------------------------------------- #
# outcome contract (pure; unit-tested, never touches product bytes)
# --------------------------------------------------------------------------- #
def classify_outcome(h_a1_falsified: bool, h_a2_falsified: bool,
                     controls_failed: list[str]) -> tuple[str, int, bool | None, str]:
    """Frozen verdict/exit-code mapping from the hypothesis.

    Returns (verdict, exit_code, falsification_proven, reason).
    ``falsification_proven`` is None whenever the run is vacuous: a control
    failure is never reported as a pass and never as a falsification.
    """
    if controls_failed:
        return (VERDICT_VACUOUS, EXIT_VACUOUS, None,
                f"controls failed: {controls_failed}")
    if h_a1_falsified or h_a2_falsified:
        return (VERDICT_LOST, EXIT_LOST, True,
                "zero frozen known-id reach on at least one slug")
    return (VERDICT_HELD, EXIT_HELD, False,
            "every slug with a frozen known-id set reaches >=1 such id")


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def control(cid: str, passed: bool, detail: str, **measured) -> dict:
    return {"id": cid, "passed": bool(passed), "detail": detail, "measured": measured}


def run_controls(hyp: dict, mount: Path, population: dict,
                 leg_a_out: dict, before: dict, after: dict) -> list[dict]:
    pop = hyp["population_FROZEN"]
    spec_path = REPO_ROOT / hyp["frozen_ground_truth"]["spec_relpath"]
    gates_path = REPO_ROOT / "evaluation/retrieval_gate/gates.py"
    fpath = REPO_ROOT / "evaluation/retrieval_gate/frozen.py"
    out: list[dict] = []

    c1_ok = (before["frozen_spec_sha256"] == FROZEN_SPEC_SHA256
             and after["frozen_spec_sha256"] == FROZEN_SPEC_SHA256
             and FG.FROZEN_SHA256 == FROZEN_SPEC_SHA256)
    out.append(control("C1_frozen_spec_pin", c1_ok,
                       "frozen retrieval spec re-hashed before and after",
                       before=before["frozen_spec_sha256"],
                       after=after["frozen_spec_sha256"],
                       pinned=FROZEN_SPEC_SHA256,
                       module_constant=FG.FROZEN_SHA256,
                       spec_exists=spec_path.is_file()))

    # non-vacuity self-test of the imported matcher (documented id-match rule)
    self_hit = G.match_authorities(["bger_4A_219_2015"],
                                   [{"decision_id": "bge_4A 219/2015"}])
    self_miss = G.match_authorities(["bger_4A_219_2015"],
                                    [{"decision_id": "bge_BGE_142_IV_333"}])
    self_ok = bool(self_hit.get("bger_4A_219_2015")) and not self_miss.get(
        "bger_4A_219_2015")
    c2_ok = (before["gates_py_sha256"] == after["gates_py_sha256"]
             and before["frozen_py_sha256"] == after["frozen_py_sha256"]
             and self_ok)
    out.append(control("C2_matcher_pin_and_nonvacuity", c2_ok,
                       "accepted matcher modules unchanged across the run and "
                       "pass the documented id-match self-test",
                       gates_py_sha256_before=before["gates_py_sha256"],
                       gates_py_sha256_after=after["gates_py_sha256"],
                       frozen_py_sha256_before=before["frozen_py_sha256"],
                       frozen_py_sha256_after=after["frozen_py_sha256"],
                       self_test_hit=self_hit,
                       self_test_miss=self_miss))

    c3_ok = (population["members_match"] and population["count_match"]
             and population["role_counts_match"] and not population["errors"])
    out.append(control("C3_population_integrity", c3_ok,
                       "re-enumeration reproduces the frozen inventory",
                       members_count=population["members_count"],
                       members_sha256=population["members_sha256"],
                       expected_members_sha256=pop["expected_members_sha256"],
                       role_counts=population["role_counts"],
                       expected_role_counts=pop["expected_role_counts"],
                       errors=population["errors"][:5]))

    n_admitted = sum(len(v) for v in population["admitted_by_slug"].values())
    c4_ok = (n_admitted > 0 and bool(leg_a_out["slugs_with_counter_set"])
             and bool(leg_a_out["slugs_with_authority_set"]))
    out.append(control("C4_admissible_pairs_exist", c4_ok,
                       "at least one admitted bundle and at least one non-empty "
                       "counter set and one non-empty authority set",
                       n_admitted=n_admitted,
                       slugs_with_counter_set=leg_a_out["slugs_with_counter_set"],
                       slugs_with_authority_set=leg_a_out["slugs_with_authority_set"]))

    # C5: present/absent lists must partition each frozen set.
    # Frozen hypothesis rule (verbatim): "present_ids and absent_ids lists
    # partition the frozen set".  Implementation note - repair_1: the first
    # implementation compared ``sorted(present) + sorted(absent)`` against
    # ``sorted(frozen_ids)``, which compares a concatenation of two separately
    # sorted lists against one globally sorted list and therefore reports a
    # false partition failure whenever present and absent interleave
    # alphabetically.  The predicate below sorts the UNION, which is what
    # "partition" means.  This repair changes no measured number, no frozen
    # input, no threshold, no verdict vocabulary and no exit code.
    partition_ok = True
    detail = []
    for slug, blk in leg_a_out["per_slug"].items():
        for key, frozen_ids in (("authority", blk["frozen_authority_ids"]),
                                ("known_counter", blk["frozen_known_counter_ids"])):
            present = list(blk[key]["present_ids"])
            absent = list(blk[key]["absent_ids"])
            ok = (sorted(present + absent) == sorted(frozen_ids)
                  and not (set(present) & set(absent))
                  and set(present) | set(absent) == set(frozen_ids)
                  and len(present) + len(absent) == len(frozen_ids))
            if not ok:
                partition_ok = False
                detail.append({"slug": slug, "set": key,
                               "present": present, "absent": absent,
                               "frozen": frozen_ids})
    out.append(control("C5_set_relation_discipline", partition_ok,
                       "present/absent lists partition every frozen id set",
                       offenders=detail))

    c6_parts = []
    for slug, blk in leg_a_out["per_slug"].items():
        chk = blk["union_equals_concat_check"]
        c6_parts.append({"slug": slug,
                         "counter_agrees": chk["counter_agrees"],
                         "authority_agrees": chk["authority_agrees"],
                         "gate_agrees_counter": blk["known_counter"]["cross_check_agrees"],
                         "gate_agrees_authority": blk["authority"]["cross_check_agrees"]})
    c6_ok = all(p["counter_agrees"] and p["authority_agrees"]
                and p["gate_agrees_counter"] and p["gate_agrees_authority"]
                for p in c6_parts)
    out.append(control("C6_union_equals_concat_match", c6_ok,
                       "per-bundle union == concat match == accepted gate hits",
                       per_slug=c6_parts))

    try:
        product_state = load_json(mount / "state/product.json")
    except Exception:
        product_state = {}
    gate_path = mount / pop["product_gate_file_relpath"]
    gate = load_json(gate_path) if gate_path.is_file() else None
    accept_half = (product_state.get("accepted_run_id") == pop["product_accepted_cycle"]
                   and product_state.get("accepted_commit") == pop["product_accepted_commit"])
    gate_half = bool(gate is not None and gate.get("gate") == "PASS"
                     and gate.get("safe_to_integrate") is True
                     and (gate.get("required_fixes") or []) == [])
    out.append(control("C7_currency_requirement4_product_pointer",
                       accept_half and gate_half,
                       "product pointer the population is attributed to is the "
                       "accepted cycle with its audit gate",
                       accepted_run_id=product_state.get("accepted_run_id"),
                       accepted_commit=product_state.get("accepted_commit"),
                       expected_cycle=pop["product_accepted_cycle"],
                       expected_commit=pop["product_accepted_commit"],
                       gate_file=pop["product_gate_file_relpath"],
                       gate_present=gate is not None,
                       gate=(gate or {}).get("gate"),
                       safe_to_integrate=(gate or {}).get("safe_to_integrate"),
                       required_fixes=(gate or {}).get("required_fixes"),
                       accept_half=accept_half, gate_half=gate_half,
                       mount_head=population["mount_head"],
                       mount_head_is_accept_commit=(
                           population["mount_head"] == pop["product_accepted_commit"])))

    return out


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def run(hyp_path: Path, out_path: Path) -> dict:
    hyp = load_json(hyp_path)
    mount = Path(hyp["population_FROZEN"]["product_mount"])
    if not mount.is_dir():
        raise SystemExit(f"product mount absent: {mount}")

    before = {
        "frozen_spec_sha256": sha256_file(REPO_ROOT / hyp["frozen_ground_truth"]["spec_relpath"]),
        "gates_py_sha256": sha256_file(REPO_ROOT / "evaluation/retrieval_gate/gates.py"),
        "frozen_py_sha256": sha256_file(REPO_ROOT / "evaluation/retrieval_gate/frozen.py"),
    }

    population = build_population(hyp, mount)
    leg_a_out = leg_a(hyp, population)
    leg_b_out = leg_b(hyp, population)
    leg_c_out = leg_c(hyp, population, leg_a_out)

    after = {
        "frozen_spec_sha256": sha256_file(REPO_ROOT / hyp["frozen_ground_truth"]["spec_relpath"]),
        "gates_py_sha256": sha256_file(REPO_ROOT / "evaluation/retrieval_gate/gates.py"),
        "frozen_py_sha256": sha256_file(REPO_ROOT / "evaluation/retrieval_gate/frozen.py"),
    }
    controls = run_controls(hyp, mount, population, leg_a_out, before, after)
    controls_failed = [c["id"] for c in controls if not c["passed"]]

    verdict, exit_code, falsification_proven, reason = classify_outcome(
        leg_a_out["H_A1"]["falsified"], leg_a_out["H_A2"]["falsified"],
        controls_failed)
    if verdict == VERDICT_LOST:
        lost = sorted(set(leg_a_out["H_A1"]["falsified_on"])
                      | set(leg_a_out["H_A2"]["falsified_on"]))
        reason = "zero frozen known-id reach on: " + ", ".join(lost)

    result = {
        "schema": SCHEMA,
        "run_id": "48770656142",
        "generated_at": now_iso(),
        "hypothesis_relpath": HYPOTHESIS_RELPATH,
        "hypothesis_sha256": sha256_file(hyp_path),
        "freeze_record_relpath": FREEZE_RELPATH,
        "freeze_record": load_json(REPO_ROOT / FREEZE_RELPATH)
        if (REPO_ROOT / FREEZE_RELPATH).is_file() else None,
        "environment": M.numeric_environment(),
        "claim_ceiling": hyp["claim_ceiling"],
        "population": {
            "selection_rule": hyp["population_FROZEN"]["selection_rule"],
            "admissibility_rule": hyp["population_FROZEN"]["admissibility_rule"],
            "mount": str(mount),
            "mount_head": population["mount_head"],
            "members_count": population["members_count"],
            "members_sha256": population["members_sha256"],
            "role_counts": population["role_counts"],
            "admitted_by_slug": population["admitted_by_slug"],
            "excluded_by_role": population["excluded_by_role"],
            "errors": population["errors"],
        },
        "controls": controls,
        "controls_failed": controls_failed,
        "leg_A_pool_recall": leg_a_out,
        "leg_B_query_language_coverage": leg_b_out,
        "leg_C_reported": leg_c_out,
        "verdict": verdict,
        "exit_code": exit_code,
        "falsification_proven": falsification_proven,
        "reason": reason,
        "hypotheses": {
            "H_A1": leg_a_out["H_A1"],
            "H_A2": leg_a_out["H_A2"],
            "H_B_reported_only": {k: leg_b_out[k] for k in
                                  ("statement", "holds", "verdict",
                                   "cells_covered", "cells_total")},
        },
        "not_claimed": [
            "no claim about the counter channel's behaviour (pool presence only)",
            "no claim about usefulness to a jurist",
            "no claim about latency, reproducibility or clustering",
            "no claim about any population other than the frozen 51 shipped bundles",
            "no re-classification of any decision as supporting or contrary",
        ],
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                   sort_keys=False) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hypothesis", type=Path, default=REPO_ROOT / HYPOTHESIS_RELPATH)
    ap.add_argument("--out", type=Path,
                    default=DEFAULT_OUT_DIR / "48770656142.json")
    args = ap.parse_args(argv)
    result = run(args.hypothesis, args.out)
    print(f"verdict={result['verdict']} exit={result['exit_code']} "
          f"controls_failed={result['controls_failed']}")
    print(f"out={args.out}")
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
