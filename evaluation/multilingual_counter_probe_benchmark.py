#!/usr/bin/env python3
"""Smallest executable MULTILINGUAL counter-authority benchmark (evaluation lane, v68).

WHY THIS MODULE EXISTS
----------------------
The accepted benchmark-validity cycle 48445475600 measured that the two
populations v68 ordered item (2) names do NOT jointly test FR/DE/IT
counter-authority robustness: the frozen 15-member product family collapses to
2 result sets (FR + DE, no IT query) and packet-of-record 39319405429 is
trilingual but counter-vacuous (0 scored candidates, 0 verified rows).  It
concluded that no current population jointly spans the three languages AND
carries counter-authority candidates.

This module builds that missing population from assets the lane already owns:
the 24 committed OpenCaseLaw HTTP-200 envelopes in
``results/evaluation/retrieval_benchmark/cache`` -- 4 frozen questions x 3
languages {de,fr,it} x 2 channels {baseline,counter} -- replayed OFFLINE through
the accepted producer ``evaluation.query_map.bundle_producer`` and scored by the
accepted harness ``evaluation.query_map.harness.evaluate_query_map_bundle``.
Per (question, language) member it measures, under the FROZEN marker rule and
the FROZEN id-match rules:

  * retrieval/contract validity (non-empty, duplicate-free, source-valid,
    counter evidence supported, geometry preserved, progressive phases);
  * counter-authority marker yield (candidate labels);
  * known-counter reach (labelled AND merely retrieved);
  * known-relevant-authority recall;
  * decision-language mix.

Then it aggregates PER LANGUAGE and reports whether the benchmark is a VALID
multilingual counter probe (every required language is counter-discriminating
somewhere) or has a LANGUAGE GAP (a language yields no counter candidate while
another does).

REUSE-FIRST / ZERO NEW THRESHOLDS
--------------------------------
The frozen spec is opened read-only and re-hashed before and after execution.
The producer, the harness, the frozen marker rule, the frozen id-match rules
and the frozen norm/limitation tokens are used unchanged.  The only predicates
this module adds are the natural, parameterless ones frozen in the hypothesis
file BEFORE execution: a language is counter-discriminating iff it yields at
least one counter candidate somewhere (boundary 0, not a tuned threshold) and
"language-dependent" iff two languages differ on the same question.  No frozen
bar, rubric, threshold, predicate, population member or verdict is edited.

WHAT THIS IS NOT
----------------
It does NOT re-run the frozen 51-bundle content bench, the D2 letterhead
profile, the bypass diagnosis, the standing falsification or any universal-174k
benchmark.  It makes NO live network call.  It issues NO serve verdict and
makes no claim that the map helps a jurist.  The counter channel measured here
is the EVALUATION producer's frozen-marker-rule channel, NOT Core Product's
counter channel; the two must never be conflated.

FREEZE-FIRST
------------
``--freeze-only`` writes the freeze record (hypothesis sha256, instrument
sha256 REPORTED_ONLY, frozen input pins) and executes nothing.  The freeze
record and hypothesis are committed BEFORE the claim-bearing execution.  The
instrument's own digest is provenance only: enforcing it against itself would
be circular; its logic is pinned by the committed hypothesis and tests.

USAGE
-----
  python3 -m evaluation.multilingual_counter_probe_benchmark \
      --run-id 48869781313 --freeze-only
  python3 -m evaluation.multilingual_counter_probe_benchmark --run-id 48869781313

Exit codes: 0 MEASURED, 2 NOT_MEASURED_VACUOUS (pin drift / missing input).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from evaluation.query_map.bundle_producer import (  # noqa: E402
    CHANNELS, build_bundle, index_cache, read_cache,
)
from evaluation.query_map.harness import (  # noqa: E402
    COUNTER_STATUSES, evaluate_query_map_bundle,
)

SCHEMA = "lex-evaluation-multilingual-counter-probe-benchmark/1"

DEFAULT_SPEC = _REPO_ROOT / "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
DEFAULT_CACHE = _REPO_ROOT / "results/evaluation/retrieval_benchmark/cache"
DEFAULT_OUT_DIR = _REPO_ROOT / "results/evaluation/multilingual_counter_probe_benchmark"
DEFAULT_REPORT_DIR = _REPO_ROOT / "reports/evaluation"
DEFAULT_MOUNT = Path("/tmp/lex_accepted/product")

#: Frozen digest of the retrieval spec.  NEVER edited here; a mismatch is exit 2.
FROZEN_SPEC_SHA256 = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"

REQUIRED_LANGUAGES = ("de", "fr", "it")

#: The accepted item-(2) adjudication this cycle reconciles against (no re-run).
ACCEPTED_ITEM2_ADJUDICATION = 40258497460

#: The accepted correction-of-record for the v67 bypass clause (item (1)).
ITEM1_CORRECTION_REPORT = "reports/evaluation/BYPASS_CLAUSE_CORRECTION_OF_RECORD_40105794124_v68.md"
ITEM1_CORRECTION_RESULT = "results/evaluation/bypass_clause_correction/40113448025.json"

#: The frozen 15-member product family pins (from the accepted benchmark-validity
#: hypothesis) used ONLY to re-check item-(2) precondition (b) currency.
FROZEN_FAMILY_SOURCE = "evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600_HYPOTHESIS_V1.json"

EXIT_MEASURED = 0
EXIT_VACUOUS = 2


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(obj) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# measurement
# --------------------------------------------------------------------------
def restricted_index(full_index: dict, slug: str, lang: str) -> dict:
    """The (slug, channel, lang) envelopes for ONE language, both channels."""
    return {k: v for k, v in full_index.items() if k[0] == slug and k[2] == lang}


def measure_member(slug: str, lang: str, spec: dict, full_index: dict) -> dict:
    """Build and score ONE (question, language) member.  Pure function of bytes."""
    question = next(q for q in spec["questions"] if q["slug"] == slug)
    idx = restricted_index(full_index, slug, lang)
    present = {ch: (slug, ch, lang) in idx for ch in CHANNELS}
    record = {
        "slug": slug,
        "query_language": lang,
        "envelopes_present": present,
        "n_envelopes": len(idx),
    }
    if not all(present.values()):
        record.update(status="ENVELOPE_ABSENT", harness_pass=False,
                      checks={}, counts={}, counter_candidate_ids=[],
                      known_counter_labelled={}, known_counter_retrieved={},
                      known_relevant={})
        return record

    built = build_bundle(slug, idx, spec)
    initial, final = built["initial"], built["final"]
    known_counter_ids = [c["id"] for c in question.get("known_counter_ids", [])]
    authority_ids = list(question.get("authority_ids", []))
    evaluation = evaluate_query_map_bundle(
        initial, final,
        known_relevant_ids=authority_ids,
        known_counter_ids=known_counter_ids,
    )

    decisions = final.get("decisions", [])
    counter_rows = [d for d in decisions
                    if d.get("counter_status") in COUNTER_STATUSES]
    counter_ids = sorted(str(d.get("decision_id")) for d in counter_rows)
    final_ids = {str(d.get("decision_id")) for d in decisions}

    # known-counter reach, two honest readings: LABELLED (harness rubric) and
    # merely RETRIEVED (row present in the pool whatever its label).
    labelled = evaluation["known_counter"]
    retrieved_hits = [fid for fid in known_counter_ids
                      if any(_id_matches(d, fid, spec) for d in decisions)]
    record.update(
        status="MEASURED",
        harness_pass=bool(evaluation["pass"]),
        checks=evaluation["checks"],
        counts=evaluation["counts"],
        languages=evaluation["languages"],
        retrieval=evaluation["retrieval"],
        counter_candidate_ids=counter_ids,
        n_counter_candidates=len(counter_ids),
        known_counter_labelled={
            "expected": labelled["expected"],
            "found": labelled["found"],
            "recall": labelled["recall"],
            "missing": labelled["missing"],
            "hit_ids": [fid for fid in known_counter_ids
                        if fid not in set(labelled["missing"])],
        },
        known_counter_retrieved={
            "expected": len(known_counter_ids),
            "found": len(retrieved_hits),
            "hit_ids": retrieved_hits,
            "missing": [fid for fid in known_counter_ids
                        if fid not in retrieved_hits],
        },
        known_relevant=evaluation["known_relevant"],
        decision_language_mix=evaluation["languages"],
        n_decisions=len(final_ids),
        bundle_final_sha256=sha256_json(final),
    )
    return record


def _id_matches(row: dict, frozen_id: str, spec: dict) -> bool:
    """Frozen id_match_rules, by reference (never re-derived)."""
    from evaluation.query_map.bundle_producer import match_frozen_id
    return match_frozen_id(
        row, frozen_id,
        min_core_length=int(spec["id_match_rules"]["min_core_length"]),
    ) is not None


# --------------------------------------------------------------------------
# aggregation (parameterless predicates frozen in the hypothesis)
# --------------------------------------------------------------------------
def aggregate(members: list[dict]) -> dict:
    per_language: dict[str, dict] = {}
    for lang in REQUIRED_LANGUAGES:
        own = [m for m in members if m["query_language"] == lang]
        cands = sorted({cid for m in own for cid in m.get("counter_candidate_ids", [])})
        per_language[lang] = {
            "n_members": len(own),
            "n_measured": sum(1 for m in own if m.get("status") == "MEASURED"),
            "n_harness_pass": sum(1 for m in own if m.get("harness_pass")),
            "n_counter_candidates": sum(m.get("n_counter_candidates", 0) for m in own),
            "distinct_counter_candidate_ids": len(cands),
            "counter_candidate_ids": cands,
            "known_counter_labelled_found": sum(
                m.get("known_counter_labelled", {}).get("found", 0) for m in own),
            "known_counter_retrieved_found": sum(
                m.get("known_counter_retrieved", {}).get("found", 0) for m in own),
            "counter_discriminating": bool(cands),
        }

    per_slug: dict[str, dict] = {}
    for m in members:
        per_slug.setdefault(m["slug"], {})[m["query_language"]] = {
            "n_counter_candidates": m.get("n_counter_candidates", 0),
            "known_counter_labelled_found":
                m.get("known_counter_labelled", {}).get("found", 0),
            "known_counter_retrieved_found":
                m.get("known_counter_retrieved", {}).get("found", 0),
        }

    language_gaps = []
    for slug, by_lang in per_slug.items():
        counts = {lang: v["n_counter_candidates"] for lang, v in by_lang.items()}
        if len(set(counts.values())) > 1:
            language_gaps.append({
                "slug": slug,
                "per_language_counter_candidates": counts,
                "languages_with_zero": sorted(
                    lang for lang, n in counts.items() if n == 0),
                "languages_with_positive": sorted(
                    lang for lang, n in counts.items() if n > 0),
            })

    # H3: is known-counter reach language-dependent? union > max single language
    reach_union_gt_max = {}
    for slug, by_lang in per_slug.items():
        per_lang_hits: dict[str, set] = {}
        for m in members:
            if m["slug"] != slug:
                continue
            per_lang_hits[m["query_language"]] = set(
                m.get("known_counter_labelled", {}).get("hit_ids", []))
        union = set().union(*per_lang_hits.values()) if per_lang_hits else set()
        best = max((len(v) for v in per_lang_hits.values()), default=0)
        reach_union_gt_max[slug] = {
            "union": sorted(union),
            "n_union": len(union),
            "best_single_language": best,
            "union_strictly_greater": len(union) > best,
            "per_language": {k: sorted(v) for k, v in per_lang_hits.items()},
        }

    h1 = bool(members) and all(
        m.get("status") == "MEASURED" and m.get("harness_pass") for m in members)
    h2 = bool(language_gaps)
    h3 = any(v["union_strictly_greater"] for v in reach_union_gt_max.values())
    h4 = h1 and all(v["counter_discriminating"] for v in per_language.values())
    return {
        "n_members": len(members),
        "per_language": per_language,
        "per_slug": per_slug,
        "language_gaps": language_gaps,
        "known_counter_reach_by_language": reach_union_gt_max,
        "query_languages_present": sorted(
            {m["query_language"] for m in members}),
        "hypotheses": {
            "H1_retrieval_valid_all_members": h1,
            "H2_counter_yield_language_dependent": h2,
            "H3_known_counter_reach_language_dependent": h3,
            "H4_probe_valid_every_language_counter_discriminating": h4,
        },
        "counter_vacuous_languages": sorted(
            lang for lang, v in per_language.items()
            if not v["counter_discriminating"]),
    }


# --------------------------------------------------------------------------
# controls
# --------------------------------------------------------------------------
def controls(spec: dict, full_index: dict, members: list[dict]) -> dict:
    battery = []

    battery.append({
        "control": "C1_frozen_spec_sha256",
        "holds": sha256_file(DEFAULT_SPEC) == FROZEN_SPEC_SHA256,
        "measured": sha256_file(DEFAULT_SPEC),
        "expected": FROZEN_SPEC_SHA256,
    })

    expected_keys = {
        (q["slug"], ch, lang)
        for q in spec["questions"]
        for ch in CHANNELS
        for lang in (q.get("queries", {}).get(ch) or {})
    }
    battery.append({
        "control": "C2_cache_covers_every_(slug,channel,language)",
        "holds": set(full_index) == expected_keys,
        "measured": len(full_index),
        "expected": len(expected_keys),
        "missing": sorted(map(str, expected_keys - set(full_index))),
    })

    battery.append({
        "control": "C3_every_member_measured_and_nonempty",
        "holds": all(m.get("status") == "MEASURED" and m.get("n_decisions", 0) > 0
                     for m in members),
        "measured": sum(1 for m in members if m.get("status") == "MEASURED"),
        "expected": len(members),
    })

    # Determinism: the same member built twice is byte-identical.
    witness = members[0] if members else None
    if witness and witness.get("status") == "MEASURED":
        again = measure_member(witness["slug"], witness["query_language"], spec,
                               full_index)
        battery.append({
            "control": "C4_deterministic_rebuild",
            "holds": again.get("bundle_final_sha256") == witness.get("bundle_final_sha256"),
            "measured": again.get("bundle_final_sha256"),
            "expected": witness.get("bundle_final_sha256"),
        })
    else:
        battery.append({"control": "C4_deterministic_rebuild", "holds": None,
                        "note": "no measured witness member"})

    # Non-vacuity of the counter-evidence contract: blanking the evidence of a
    # counter-labelled row MUST make the accepted harness check go FALSE.
    witness_bundle = None
    for m in members:
        if m.get("status") == "MEASURED" and m.get("counter_candidate_ids"):
            question = next(q for q in spec["questions"] if q["slug"] == m["slug"])
            idx = restricted_index(full_index, m["slug"], m["query_language"])
            built = build_bundle(m["slug"], idx, spec)
            witness_bundle = (question, built)
            break
    if witness_bundle is not None:
        question, built = witness_bundle
        blanked = copy.deepcopy(built["final"])
        for d in blanked.get("decisions", []):
            if d.get("counter_status") in COUNTER_STATUSES:
                d["counter_evidence"] = ""
        evaluation = evaluate_query_map_bundle(
            built["initial"], blanked,
            known_relevant_ids=list(question.get("authority_ids", [])),
            known_counter_ids=[c["id"] for c in question.get("known_counter_ids", [])],
        )
        battery.append({
            "control": "C5_counter_contract_non_vacuous",
            "holds": evaluation["checks"]["counter_classifications_supported"] is False,
            "measured": evaluation["checks"]["counter_classifications_supported"],
            "expected": False,
        })
    else:
        battery.append({"control": "C5_counter_contract_non_vacuous", "holds": None,
                        "note": "no counter-labelled row in any measured member"})

    holds = [c["holds"] for c in battery if c["holds"] is not None]
    return {"battery": battery, "all_hold": all(holds) if holds else False,
            "n_hold": sum(1 for h in holds if h), "n_applicable": len(holds)}


# --------------------------------------------------------------------------
# ordered-work reconciliation (report-only; no re-measure)
# --------------------------------------------------------------------------
def _mount_head(mount: Path) -> str | None:
    git = mount / ".git"
    if not git.exists():
        return None
    try:
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref: "):
            ref = mount / ".git" / head[5:]
            if ref.exists():
                return ref.read_text(encoding="utf-8").strip()
            packed = mount / ".git" / "packed-refs"
            if packed.exists():
                for line in packed.read_text(encoding="utf-8").splitlines():
                    if line.endswith(head[5:]):
                        return line.split()[0]
            return None
        return head
    except OSError:
        return None


def ordered_work_status(mount: Path) -> dict:
    """Item (1) pointer + item (2) precondition currency re-check.  No re-run."""
    item1 = {
        "status": "ALREADY_ACCEPTED_NO_RERUN",
        "correction_report": ITEM1_CORRECTION_REPORT,
        "instrument_result": ITEM1_CORRECTION_RESULT,
        "note": ("the report-only correction of record for the v67 bypass clause "
                 "exists and is cited by path; this cycle does NOT re-run it"),
    }

    leg_evidence = {"mount": str(mount), "checked": mount.is_dir(),
                    "mount_head": _mount_head(mount)}
    family = {"checked": False}
    if mount.is_dir():
        span = mount / "product/query/counter_evidence_span.py"
        text = span.read_text(encoding="utf-8") if span.exists() else ""
        markers = {}
        for marker in ("_content_rejection_sweep", "n_incumbent_downgraded",
                       "REJECTION/INCUMBENT"):
            lines = [i + 1 for i, line in enumerate(text.splitlines())
                     if marker in line]
            markers[marker] = lines
        leg_evidence.update({
            "file": str(span.relative_to(mount)),
            "file_sha256": sha256_file(span) if span.exists() else None,
            "leg_markers": markers,
            "rejection_incumbent_leg_landed": all(markers.values()),
        })

        source = _REPO_ROOT / FROZEN_FAMILY_SOURCE
        pins = {}
        if source.exists():
            pins = (json.loads(source.read_text(encoding="utf-8"))
                    .get("frozen_probe_family_FROZEN", {})
                    .get("members_sha256", {}))
        changed, unchanged, absent = [], [], []
        for rel, expected in pins.items():
            path = mount / rel
            if not path.exists():
                absent.append(rel)
            elif sha256_file(path) == expected:
                unchanged.append(rel)
            else:
                changed.append(rel)
        family = {
            "checked": bool(pins),
            "pins_source": FROZEN_FAMILY_SOURCE,
            "n_pins": len(pins),
            "n_unchanged": len(unchanged),
            "n_changed": len(changed),
            "n_absent": len(absent),
            "changed_members": changed,
            "absent_members": absent,
            "full_flagship_family_regenerated": bool(pins) and bool(changed),
        }

    precondition_a = leg_evidence.get("rejection_incumbent_leg_landed")
    precondition_b = family.get("full_flagship_family_regenerated")
    if precondition_a is None or precondition_b is None:
        status = "UNVERIFIABLE_IN_THIS_ENVIRONMENT"
    elif precondition_a and precondition_b:
        status = "PRECONDITIONS_MET_REMEASURE_ORDERED"
    else:
        status = "NOT_YET_DISCRIMINATING"
    return {
        "item_1_correction_of_record": item1,
        "item_2_conditional_remeasure": {
            "status": status,
            "accepted_prior_adjudication_run": ACCEPTED_ITEM2_ADJUDICATION,
            "precondition_a_rejection_incumbent_leg": leg_evidence,
            "precondition_b_full_flagship_family_regenerated": family,
            "note": ("re-checked on the CURRENT mount head by set relation; the "
                     "standing falsification is NOT re-run and no synthetic "
                     "stand-in is substituted"),
        },
        "item_3_standing_falsification": "KEPT_AS_RECORD_NO_RERUN",
        "item_4_nonblocking_fixes": "REPORTED_ONLY_WHERE_COUNTS_ARE_QUOTED",
        "item_5_no_new_same_question_cycle": (
            "this cycle does not repeat the frozen bench, the D2 profile, the "
            "bypass diagnosis or the standing falsification; it builds the "
            "multilingual population the 48445475600 validity finding named "
            "as missing"),
    }


# --------------------------------------------------------------------------
# freeze
# --------------------------------------------------------------------------
def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(_REPO_ROOT))
    except ValueError:
        return str(path)


def write_freeze(run_id: int, hypothesis_path: Path, out_path: Path) -> dict:
    instrument_sha = sha256_file(Path(__file__))
    record = {
        "lane": "evaluation",
        "direction_version": 68,
        "github_run": run_id,
        "hypothesis_file": _display_path(hypothesis_path),
        "hypothesis_sha256_at_freeze": sha256_file(hypothesis_path),
        "instrument": "evaluation/multilingual_counter_probe_benchmark.py",
        "instrument_sha256_at_freeze_REPORTED_ONLY": instrument_sha,
        "frozen_spec": str(DEFAULT_SPEC.relative_to(_REPO_ROOT)),
        "frozen_spec_sha256": FROZEN_SPEC_SHA256,
        "cache_dir": str(DEFAULT_CACHE.relative_to(_REPO_ROOT)),
        "required_languages": list(REQUIRED_LANGUAGES),
        "freeze_discipline": (
            "This record and the hypothesis are committed BEFORE this cycle's "
            "claim-bearing execution under run id %d. No predicate, control, "
            "success rule or expected-digest value may be edited after execution "
            "begins. The instrument digest is provenance only and is deliberately "
            "not enforced against its own file." % run_id),
        "freeze_recorded_at_utc": utc_now(),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return record


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", type=int, required=True)
    ap.add_argument("--freeze-only", action="store_true")
    ap.add_argument("--hypothesis", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    ap.add_argument("--mount", type=Path, default=DEFAULT_MOUNT)
    args = ap.parse_args(argv)

    if args.freeze_only:
        hypothesis = args.hypothesis
        if hypothesis is None:
            hypothesis = (_REPO_ROOT / "evaluation"
                          / f"MULTILINGUAL_COUNTER_PROBE_BENCHMARK_{args.run_id}_HYPOTHESIS_V1.json")
        out = (_REPO_ROOT / "evaluation"
               / f"MULTILINGUAL_COUNTER_PROBE_BENCHMARK_{args.run_id}_FREEZE_V1.json")
        record = write_freeze(args.run_id, hypothesis, out)
        print(json.dumps(record, indent=1))
        return EXIT_MEASURED

    spec = json.loads(DEFAULT_SPEC.read_text(encoding="utf-8"))
    spec_sha_before = sha256_file(DEFAULT_SPEC)
    envelopes = read_cache(DEFAULT_CACHE)
    full_index = index_cache(envelopes, spec)

    members = []
    for question in spec["questions"]:
        for lang in REQUIRED_LANGUAGES:
            members.append(measure_member(question["slug"], lang, spec, full_index))

    control_block = controls(spec, full_index, members)
    aggregate_block = aggregate(members)
    spec_sha_after = sha256_file(DEFAULT_SPEC)
    pins_match = spec_sha_before == spec_sha_after == FROZEN_SPEC_SHA256

    measured = pins_match and control_block["all_hold"]
    hypotheses = aggregate_block["hypotheses"]
    if not measured:
        verdict = "NOT_MEASURED_VACUOUS"
    elif hypotheses["H4_probe_valid_every_language_counter_discriminating"]:
        verdict = "MULTILINGUAL_COUNTER_PROBE_VALID"
    else:
        verdict = "MULTILINGUAL_COUNTER_PROBE_INVALID_LANGUAGE_GAP"

    result = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": args.run_id,
        "github_run": args.run_id,
        "generated_at_utc": utc_now(),
        "verdict": verdict,
        "measured": measured,
        "falsification_proven": bool(
            measured
            and hypotheses["H1_retrieval_valid_all_members"]
            and not hypotheses["H4_probe_valid_every_language_counter_discriminating"]
        ),
        "pins": {
            "frozen_spec_before": spec_sha_before,
            "frozen_spec_after": spec_sha_after,
            "frozen_spec_expected": FROZEN_SPEC_SHA256,
            "match": pins_match,
            "cache_envelopes": len(envelopes),
            "cache_envelope_sha256": sorted(
                sha256_file(p) for p in sorted(DEFAULT_CACHE.glob("*/*.json"))),
        },
        "hypotheses": hypotheses,
        "aggregate": aggregate_block,
        "controls": control_block,
        "members": members,
        "ordered_work_status": ordered_work_status(args.mount),
        "claim_ceiling": (
            "ONE narrowly scoped measurement: per-language retrieval/counter "
            "validity and frozen-marker-rule yield of the 24 committed cached "
            "OpenCaseLaw envelopes replayed through the accepted evaluation "
            "producer and harness. It is NOT Core Product's counter channel, NOT "
            "a serve verdict, NOT a packet admission, NOT a claim that the map "
            "helps a jurist. No frozen bar/rubric/threshold/predicate is edited; "
            "no 174k benchmark and no standing falsification is re-run."),
        "posture": {
            "packet_admitted": False,
            "machine_gate_ready": False,
            "human_gate_ready": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "no_network_calls": True,
        "no_174k_benchmark_rerun": True,
        "no_new_thresholds": True,
    }

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.out_dir / f"{args.run_id}.json"
    out_path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": verdict,
        "hypotheses": hypotheses,
        "counter_vacuous_languages": aggregate_block["counter_vacuous_languages"],
        "out": str(out_path),
    }, indent=1))
    return EXIT_MEASURED if measured else EXIT_VACUOUS


if __name__ == "__main__":
    raise SystemExit(main())
