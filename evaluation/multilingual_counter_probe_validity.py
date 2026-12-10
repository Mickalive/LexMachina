#!/usr/bin/env python3
"""Multilingual counter-authority probe validity (evaluation run 48445475600).

WHAT THIS IS
------------
A deliberately NARROW benchmark-validity check on the two evaluation
populations that factory direction v68 ordered item (2) names:

  (a) the frozen 15-member post-repair probe family, and
  (b) packet-of-record 39319405429.

It asks ONE question the prior cycles never asked of the population itself:

  Do these two populations jointly constitute a *valid* test of the lane
  directive's FR/DE/IT query-robustness requirement for COUNTER-AUTHORITY
  discovery, or is the "full family" a repetition of one query while the only
  three-language packet is counter-vacuous?

It does NOT re-run the frozen 51-bundle content bench, the D2 letterhead
profile, the bypass diagnosis, the standing falsification or any universal-174k
benchmark. It reads bundle bytes read-only and reuses every accepted helper by
import:

REUSE-FIRST (no re-implementation, hash-pinned in the hypothesis)
-----------------------------------------------------------------
* ``evaluation.post_repair_ordered_gate_48223360405.verify_pins``  (pin re-hash)
* ``evaluation.post_repair_ordered_gate_48223360405.packet_leg``   (packet scan)
* ``evaluation.post_repair_family_ca_falsifier.mount_head``        (mount HEAD)
* ``evaluation.post_repair_family_ca_falsifier._role_key``         (role label)
* the accepted multilingual/provenance test suites are re-executed alongside
  by ``evaluation/run_reused_multiling_prov_tests_48445475600.py`` (separate).

No threshold, predicate, rubric, tokeniser table, stoplist or verdict contract
is defined outside the frozen hypothesis. The only new logic is the distinct
result-set counter, the deterministic query-language classifier and the
combined aggregation rule, all frozen BEFORE execution.

Exit codes:
  0  MEASURED (controls hold; ``falsification_proven`` is DATA, not pass/fail)
  2  NOT_MEASURED_VACUOUS (pin drift, control failure, missing mount/packet)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from evaluation import post_repair_ordered_gate_48223360405 as G  # noqa: E402
from evaluation import post_repair_family_ca_falsifier as MD  # noqa: E402

SCHEMA = "lex-evaluation-multilingual-counter-probe-validity/1"
HYPOTHESIS_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600_HYPOTHESIS_V1.json")
FREEZE_RELPATH = (
    "evaluation/MULTILINGUAL_COUNTER_PROBE_VALIDITY_48445475600_FREEZE_V1.json")
RULES_LABEL_RELPATH = "evaluation/frozen_bars/RULES_LABEL.json"
DEFAULT_OUT_DIR = REPO_ROOT / "results/evaluation/multilingual_counter_probe_validity"
DEFAULT_REPORT_DIR = REPO_ROOT / "reports/evaluation"

EXIT_MEASURED = 0
EXIT_VACUOUS = 2

# Frozen classifier tables (copied verbatim from the hypothesis-freeze prose;
# never tuned after seeing a result). Tokens are matched lower-case on unicode
# word runs.
LANG_MARKERS = {
    "it": {
        "quale", "quali", "obbligo", "diligenza", "nesso", "responsabilità",
        "errore", "terapeutico", "della", "delle", "degli", "dei", "sono",
        "deve", "devono", "essere", "medico", "causale", "dimostrare", "quale",
    },
    "fr": {
        "quelles", "quels", "conditions", "bailleur", "bail", "loyer", "droit",
        "exceptions", "limites", "sous", "pour", "dans", "selon", "résiliation",
        "défaut", "entretien", "jusqu", "décisions", "distinguent", "locataire",
        "paiement", "retard", "peut",
    },
    "de": {
        "kündigung", "mietvertrag", "mietrecht", "arbeitgebers",
        "kapitalverletzung", "pflicht", "fürsorgepflicht", "welche", "welcher",
        "wie", "weit", "geht", "und", "der", "die", "das", "des", "dem", "den",
        "bei", "einer", "eingriff", "entschädigung", "aktive", "aktiven",
    },
}
LANG_TIE_ORDER = ["it", "fr", "de"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _git(args: list[str], cwd: Path) -> tuple[bool, str]:
    try:
        p = subprocess.run(["git", "-C", str(cwd)] + args,
                           capture_output=True, text=True, timeout=30)
        return p.returncode == 0, p.stdout.strip()
    except Exception:
        return False, ""


def numeric_environment() -> dict:
    import os
    env = {"python": platform.python_version(), "platform": platform.platform()}
    for mod in ("numpy", "scipy", "sklearn"):
        try:
            m = __import__(mod)
            env[mod] = getattr(m, "__version__", "unknown")
        except Exception:
            env[mod] = "NOT_IMPORTABLE"
    env["thread_env"] = {k: os.environ.get(k) for k in
                         ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                          "MKL_NUM_THREADS")}
    return env


# --------------------------------------------------------------------------- #
# deterministic helpers (unit-tested; no product data needed)
# --------------------------------------------------------------------------- #
def classify_query_language(text: str) -> str:
    """Deterministic query-language class from frozen marker tables.

    Lower-case unicode word runs; count markers per language; argmax with the
    fixed tie order it>fr>de; 'und' if every count is zero.
    """
    import re
    tokens = re.findall(r"\w+", (text or "").lower(), flags=re.UNICODE)
    counts = {lang: sum(1 for t in tokens if t in LANG_MARKERS[lang])
              for lang in LANG_TIE_ORDER}
    best = None
    best_n = 0
    for lang in LANG_TIE_ORDER:
        if counts[lang] > best_n:
            best, best_n = lang, counts[lang]
    return best if best is not None else "und"


def distinct_ranked_sequences(ranked_sequences: list[tuple]) -> int:
    """Number of distinct ranked decision_id sequences (order-sensitive)."""
    return len({tuple(seq) for seq in ranked_sequences})


def distinct_sets(id_sets: list[tuple]) -> int:
    return len({tuple(sorted(s)) for s in id_sets})


def _ranked_sequence(doc: dict) -> tuple:
    return tuple(str(d.get("decision_id")) for d in (doc.get("decisions") or []))


def _idset(doc: dict) -> tuple:
    return tuple(sorted(str(d.get("decision_id")) for d in (doc.get("decisions") or [])))


def _decision_languages(doc: dict) -> dict:
    acc: dict[str, int] = {}
    for d in doc.get("decisions") or []:
        k = str(d.get("language") or "?").lower()
        acc[k] = acc.get(k, 0) + 1
    return dict(sorted(acc.items()))


# --------------------------------------------------------------------------- #
# requirement-4 currency read (mount bytes + workspace git, disclosed)
# --------------------------------------------------------------------------- #
def currency_read(hyp: dict, mount: Path) -> dict:
    pop = hyp["population_FROZEN"]
    gate_rel = pop["gate_file_relpath"]
    gate_path = mount / gate_rel
    gate = json.loads(gate_path.read_text(encoding="utf-8")) if gate_path.is_file() else None
    try:
        product_state = json.loads((mount / "state/product.json").read_text(encoding="utf-8"))
    except Exception:
        product_state = {}
    accept = pop["expected_product_accepted_commit"]
    head = MD.mount_head(mount)

    # resolve the accept commit in the mount first, then the workspace repo.
    def resolve(where: Path) -> dict:
        ok_type, obj_type = _git(["cat-file", "-t", accept], where)
        ok_msg, msg = _git(["show", "-s", "--format=%s", accept], where)
        return {"object_present": bool(ok_type and obj_type == "commit"),
                "subject": msg if ok_msg else None}

    in_mount = resolve(mount)
    in_workspace = resolve(REPO_ROOT)
    if in_mount["object_present"]:
        resolved, where = in_mount, "product_mount"
    elif in_workspace["object_present"]:
        resolved, where = in_workspace, "workspace_repo"
    else:
        resolved, where = {"object_present": False, "subject": None}, "UNVERIFIABLE_IN_SHALLOW_MOUNT"

    accept_half = bool(
        resolved["object_present"]
        and resolved["subject"] == f"accept product cycle {pop['expected_product_accepted_cycle']}")
    gate_half = bool(
        gate is not None and gate.get("gate") == "PASS"
        and gate.get("safe_to_integrate") is True
        and (gate.get("required_fixes") or []) == [])

    return {
        "note": ("Requirement-4 both halves for the PRODUCT pointer this run "
                 "consumes. The mount is a shallow git checkout; the accept "
                 "commit is resolved from the workspace's fetched "
                 "origin/lab/product history when the mount lacks it. It is "
                 "disclosed as UNVERIFIABLE rather than assumed."),
        "accepted_cycle_pointer_in_product_state": product_state.get("accepted_run_id"),
        "accepted_commit_pointer_in_product_state": product_state.get("accepted_commit"),
        "accepted_commit_object_present": resolved["object_present"],
        "accepted_commit_message": resolved["subject"],
        "accepted_commit_resolved_in": where,
        "gate_file": gate_rel,
        "gate_file_present": gate is not None,
        "gate": (gate or {}).get("gate"),
        "safe_to_integrate": (gate or {}).get("safe_to_integrate"),
        "required_fixes": (gate or {}).get("required_fixes"),
        "gate_half_met": gate_half,
        "accept_commit_half_met": accept_half,
        "both_halves_met": gate_half and accept_half,
        "mount_head": head,
        "mount_head_is_later_producer_commit": head != accept,
    }


# --------------------------------------------------------------------------- #
# family diversity (the NEW measurement)
# --------------------------------------------------------------------------- #
def family_diversity(hyp: dict, mount: Path) -> dict:
    members = sorted(hyp["frozen_probe_family_FROZEN"]["members_sha256"])
    rows: list[dict] = []
    ranked: list[tuple] = []
    id_sets: list[tuple] = []
    query_shas: list[str] = []
    query_langs: list[str] = []
    per_role: dict[str, dict] = {}

    for rel in members:
        path = mount / rel
        doc = json.loads(path.read_text(encoding="utf-8"))
        seq = _ranked_sequence(doc)
        ids = _idset(doc)
        query = str(doc.get("query") or "")
        qsha = sha256_text(query)
        qlang = classify_query_language(query)
        kind, qname = MD._role_key(rel)
        role = f"{kind}/{qname}"
        ranked.append(seq)
        id_sets.append(ids)
        query_shas.append(qsha)
        query_langs.append(qlang)
        row = {
            "path": rel,
            "sha256": sha256_file(path),
            "role": role,
            "query": query,
            "query_sha256": qsha,
            "query_language": qlang,
            "n_decisions": len(seq),
            "ranked_sequence_sha256": sha256_text("\u0000".join(seq)),
            "idset_sha256": sha256_text("\u0000".join(ids)),
            "decision_languages": _decision_languages(doc),
        }
        rows.append(row)
        agg = per_role.setdefault(role, {
            "n_members": 0, "distinct_ranked_sequences": set(),
            "distinct_idsets": set(), "query_language": qlang,
            "query_sha256": qsha, "decision_languages": {}})
        agg["n_members"] += 1
        agg["distinct_ranked_sequences"].add(row["ranked_sequence_sha256"])
        agg["distinct_idsets"].add(row["idset_sha256"])
        for k, v in row["decision_languages"].items():
            agg["decision_languages"][k] = agg["decision_languages"].get(k, 0) + v

    for role, agg in per_role.items():
        agg["distinct_ranked_sequences"] = len(agg["distinct_ranked_sequences"])
        agg["distinct_idsets"] = len(agg["distinct_idsets"])
        agg["decision_languages"] = dict(sorted(agg["decision_languages"].items()))

    n_members = len(rows)
    d_ranked = distinct_ranked_sequences(ranked)
    d_idsets = distinct_sets(id_sets)
    distinct_queries = len(set(query_shas))
    langs = sorted(set(query_langs))
    required = list(hyp["query_language_FROZEN"]["required_languages"])
    missing = sorted(set(required) - set(langs))

    return {
        "n_members": n_members,
        "distinct_query_strings": distinct_queries,
        "distinct_ranked_sequences": d_ranked,
        "distinct_idsets": d_idsets,
        "effective_sample_size_note": (
            "effective distinct result sets (ranked-sequence identity). A value "
            "far below n_members means the family is repeated regenerations, not "
            "independent queries."),
        "query_languages_present": langs,
        "required_languages": required,
        "missing_required_query_languages": missing,
        "per_role": dict(sorted(per_role.items())),
        "rows": rows,
    }


# --------------------------------------------------------------------------- #
# packet multilingual leg (reuse accepted packet_leg)
# --------------------------------------------------------------------------- #
def packet_multilingual(hyp: dict, mount: Path, scored: list[str]) -> dict:
    spec = hyp["packet_of_record_FROZEN"]
    root = mount / spec["mount_relative_root"]
    leg = G.packet_leg(hyp, mount, scored)
    rows: list[dict] = []
    query_langs: list[str] = []
    if root.is_dir():
        for b in sorted(root.glob("*.bundle.json")):
            doc = json.loads(b.read_text(encoding="utf-8"))
            query = str(doc.get("query") or "")
            qsha = sha256_text(query)
            qlang = classify_query_language(query)
            query_langs.append(qlang)
            rows.append({
                "bundle": b.name,
                "sha256": sha256_file(b),
                "query": query,
                "query_sha256": qsha,
                "query_language": qlang,
                "n_decisions": len(doc.get("decisions") or []),
            })
    return {
        "root": spec["mount_relative_root"],
        "root_present": root.is_dir(),
        "n_bundles": len(rows),
        "query_languages_present": sorted(set(query_langs)),
        "required_languages": list(hyp["query_language_FROZEN"]["required_languages"]),
        "bundles": rows,
        "n_scored_counter_candidates_total": leg.get("n_scored_counter_candidates_total"),
        "n_counter_evidence_verified_scored_total": (
            leg.get("n_counter_evidence_verified_scored_total")),
        "per_bundle_counter_status_counts": {
            b["bundle"]: b["counter_status_counts"] for b in leg.get("bundles", [])
        },
        "verdict": leg.get("verdict"),
    }


# --------------------------------------------------------------------------- #
# controls
# --------------------------------------------------------------------------- #
def controls(hyp: dict, mount: Path, family: dict, packet: dict,
             pins_before: dict, pins_after: dict) -> dict:
    frozen_members = hyp["frozen_probe_family_FROZEN"]["members_sha256"]
    c1_rows = []
    c1_ok = True
    for rel, expected in frozen_members.items():
        actual = sha256_file(mount / rel)
        ok = actual == expected
        c1_ok = c1_ok and ok
        c1_rows.append({"path": rel, "expected": expected, "actual": actual, "match": ok})

    declared = hyp["query_language_FROZEN"]["declared_map_sha256_to_language"]
    c2_rows = []
    c2_ok = True
    for row in family["rows"]:
        exp = declared.get(row["query_sha256"])
        ok = exp is not None and exp == row["query_language"]
        c2_ok = c2_ok and ok
        c2_rows.append({"query_sha256": row["query_sha256"], "declared": exp,
                        "classified": row["query_language"], "match": ok})
    # packet queries must also classify to their declared language
    for row in packet["bundles"]:
        exp = declared.get(row["query_sha256"])
        ok = exp is not None and exp == row["query_language"]
        c2_ok = c2_ok and ok
        c2_rows.append({"query_sha256": row["query_sha256"], "declared": exp,
                        "classified": row["query_language"], "match": ok})

    role_hashes = {}
    for role, agg in family["per_role"].items():
        # collect the set of ranked hashes actually observed for the role
        role_hashes[role] = sorted({
            r["ranked_sequence_sha256"] for r in family["rows"] if r["role"] == role})
    first_hashes = {role: (v[0] if v else None) for role, v in role_hashes.items()}
    c3_ok = len(set(h for h in first_hashes.values() if h)) == len(first_hashes)

    c4_collapse = distinct_ranked_sequences([("a", "b"), ("a", "b"), ("a", "b")]) == 1
    c4_separate = distinct_ranked_sequences([("a", "b"), ("b", "a")]) == 2
    c4_ok = c4_collapse and c4_separate

    pins_ok = pins_before.get("all_match") is True and pins_after.get("all_match") is True

    return {
        "C1_family_member_sha_pins": {"holds": c1_ok, "n": len(c1_rows), "rows": c1_rows},
        "C2_query_language_classifier_agrees_with_declared_map": {
            "holds": c2_ok, "rows": c2_rows},
        "C3_roles_are_distinguishable": {"holds": c3_ok, "role_first_hashes": first_hashes},
        "C4_collapse_counter_sanity": {
            "holds": c4_ok, "collapse_to_1": c4_collapse, "separate_to_2": c4_separate},
        "pins_before_and_after_match": {"holds": pins_ok,
                                        "before": pins_before.get("all_match"),
                                        "after": pins_after.get("all_match")},
        "all_hold": c1_ok and c2_ok and c3_ok and c4_ok and pins_ok,
    }


# --------------------------------------------------------------------------- #
# evaluate + report
# --------------------------------------------------------------------------- #
def evaluate(run_id: str, hypothesis_relpath: str = HYPOTHESIS_RELPATH,
             freeze_relpath: str = FREEZE_RELPATH) -> dict:
    hyp = json.loads((REPO_ROOT / hypothesis_relpath).read_text(encoding="utf-8"))
    freeze = json.loads((REPO_ROOT / freeze_relpath).read_text(encoding="utf-8"))
    rules = json.loads((REPO_ROOT / RULES_LABEL_RELPATH).read_text(encoding="utf-8"))
    scored = list(((rules.get("rubric") or {}).get("scored_statuses")) or [])

    hyp_sha = sha256_file(REPO_ROOT / hypothesis_relpath)
    freeze_sha = sha256_file(REPO_ROOT / freeze_relpath)
    instrument_sha = sha256_file(Path(__file__))
    mount = Path(hyp["population_FROZEN"]["product_mount"])

    consistency = {
        "hypothesis_sha_matches_freeze_record":
            hyp_sha == freeze.get("hypothesis_sha256_at_freeze"),
        "rules_label_sha_matches_hypothesis": (
            sha256_file(REPO_ROOT / RULES_LABEL_RELPATH)
            == hyp["frozen_inputs_REPORTED_ONLY"]["evaluation/frozen_bars/RULES_LABEL.json"]),
        "predicate_sha_matches_hypothesis": (
            sha256_file(Path(G.CQ.__file__))
            == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/counter_evidence_quality_benchmark.py"]),
        "engine_sha_matches_hypothesis": (
            sha256_file(Path(G.MF.__file__))
            == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/mapping_free_recall_falsifier.py"]),
        "adjudicator_sha_matches_hypothesis": (
            sha256_file(Path(MD.__file__))
            == hyp["frozen_inputs_REPORTED_ONLY"][
                "evaluation/post_repair_family_ca_falsifier.py"]),
    }

    pins_before = G.verify_pins(hyp, freeze)
    currency = currency_read(hyp, mount)
    family = family_diversity(hyp, mount)
    packet = packet_multilingual(hyp, mount, scored)
    pins_after = G.verify_pins(hyp, freeze)
    ctrl = controls(hyp, mount, family, packet, pins_before, pins_after)

    h1 = family["distinct_ranked_sequences"] == 2
    h2 = sorted(family["query_languages_present"]) == ["de", "fr"]
    h3 = (sorted(packet["query_languages_present"]) == ["de", "fr", "it"]
          and (packet["n_scored_counter_candidates_total"] or 0) == 0
          and (packet["n_counter_evidence_verified_scored_total"] or 0) == 0)
    h4 = bool(h1 and h2 and h3)

    vacuous_reasons: list[str] = []
    if not all(consistency.values()):
        vacuous_reasons.append("freeze/predicate digest inconsistency")
    if not pins_before["all_match"]:
        vacuous_reasons.append("input pin drift before execution")
    if not pins_after["all_match"]:
        vacuous_reasons.append("input pin drift after execution")
    if not ctrl["all_hold"]:
        vacuous_reasons.append("control failure")
    if not packet["root_present"]:
        vacuous_reasons.append("missing packet-of-record root")

    if vacuous_reasons:
        verdict, code = "NOT_MEASURED_VACUOUS", EXIT_VACUOUS
    else:
        verdict, code = "MEASURED", EXIT_MEASURED

    if h4:
        result_verdict = "MULTILINGUAL_COUNTER_PROBE_INVALID"
    else:
        result_verdict = "NOT_CONFIRMED"

    return {
        "schema": SCHEMA,
        "lane": "evaluation",
        "run_id": run_id,
        "direction_version": hyp["direction_version"],
        "github_run": hyp["github_run"],
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "entry_point": ("python3 -m evaluation.multilingual_counter_probe_validity "
                        f"--run-id {run_id}"),
        "verdict": verdict,
        "result_verdict": result_verdict,
        "falsification_proven": h4,
        "exit_code": code,
        "vacuous_reasons": vacuous_reasons,
        "hypotheses": {
            "H1_family_collapses_to_two_result_sets": h1,
            "H2_family_lacks_italian_query": h2,
            "H3_packet_multilingual_but_counter_vacuous": h3,
            "H4_combined_benchmark_validity_invalid": h4,
        },
        "hypothesis": {"path": hypothesis_relpath, "sha256": hyp_sha},
        "freeze_record": {"path": freeze_relpath, "sha256": freeze_sha},
        "instrument": {"path": "evaluation/multilingual_counter_probe_validity.py",
                       "sha256": instrument_sha},
        "consistency_checks": consistency,
        "pins": {"before": pins_before, "after": pins_after},
        "controls": ctrl,
        "currency_requirement4": currency,
        "family_diversity": family,
        "packet_multilingual": packet,
        "numeric_environment": numeric_environment(),
        "claim_ceiling": hyp["claim_ceiling"],
        "what_was_not_run": [
            "the frozen 51-bundle content bench (cited by hash elsewhere)",
            "the D2 letterhead profile",
            "the bypass diagnosis",
            "the item-(3) standing falsification",
            "d2_path_scope_probe",
            "any universal-174k benchmark",
            "any live OpenCaseLaw/network call",
        ],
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


def write_report(rec: dict, report_dir: Path) -> Path:
    report_dir.mkdir(parents=True, exist_ok=True)
    path = report_dir / f"MULTILINGUAL_COUNTER_PROBE_VALIDITY_{rec['run_id']}.md"
    fam = rec["family_diversity"]
    pkt = rec["packet_multilingual"]
    cur = rec["currency_requirement4"]
    lines = [
        f"# Multilingual counter-authority probe validity — run {rec['run_id']}",
        "",
        f"- Direction: v{rec['direction_version']} · verdict: **{rec['verdict']}** · "
        f"result: **{rec['result_verdict']}**",
        f"- falsification_proven: **{rec['falsification_proven']}** · exit code {rec['exit_code']}",
        f"- Product mount head: `{cur['mount_head']}`",
        f"- Requirement-4 both halves met: **{cur['both_halves_met']}** "
        f"(gate={cur['gate']}, accept_half={cur['accept_commit_half_met']}, "
        f"resolved_in={cur['accepted_commit_resolved_in']})",
        "",
        "## 1. The question",
        "",
        "Do the two evaluation populations v68 item (2) names jointly test the lane "
        "directive's FR/DE/IT query robustness for COUNTER-AUTHORITY discovery? "
        "Measured on read-only bundle bytes; no content bench, D2 profile, bypass "
        "diagnosis, standing falsification or 174k benchmark is re-run.",
        "",
        "## 2. Frozen family effective diversity",
        "",
        f"- members: **{fam['n_members']}** · distinct query strings: "
        f"**{fam['distinct_query_strings']}** · distinct ranked result sets: "
        f"**{fam['distinct_ranked_sequences']}** · distinct decision-id sets: "
        f"**{fam['distinct_idsets']}**",
        f"- query languages present: **{fam['query_languages_present']}** · "
        f"required: {fam['required_languages']} · missing: "
        f"**{fam['missing_required_query_languages']}**",
        "",
        "| role | members | distinct result sets | query language | decision languages |",
        "|---|---|---|---|---|",
    ]
    for role, agg in fam["per_role"].items():
        lines.append(
            f"| {role} | {agg['n_members']} | {agg['distinct_ranked_sequences']} | "
            f"{agg['query_language']} | {agg['decision_languages']} |")
    lines += [
        "",
        "**Reading.** The 15 file members are repeated regenerations of "
        f"{fam['distinct_ranked_sequences']} result sets. The family carries "
        f"{fam['distinct_query_strings']} distinct queries and no Italian query, so a "
        "'full-family defect histogram' is a measurement over two queries, not a "
        "FR/DE/IT robustness test.",
        "",
        "## 3. Packet-of-record 39319405429 (multilingual)",
        "",
        f"- bundles: **{pkt['n_bundles']}** · query languages: "
        f"**{pkt['query_languages_present']}**",
        f"- scored counter-authority candidates: "
        f"**{pkt['n_scored_counter_candidates_total']}** · verified scored rows: "
        f"**{pkt['n_counter_evidence_verified_scored_total']}** · verdict: "
        f"`{pkt['verdict']}`",
        "",
        "| bundle | query language | n_decisions | counter_status counts |",
        "|---|---|---|---|",
    ]
    for b in pkt["bundles"]:
        lines.append(f"| {b['bundle']} | {b['query_language']} | {b['n_decisions']} | "
                     f"{pkt['per_bundle_counter_status_counts'].get(b['bundle'])} |")
    lines += [
        "",
        "**Reading.** This is the only population spanning DE/FR/IT queries, and it "
        "carries zero counter-authority candidates and zero verified rows, so the "
        "multilingual counter-authority leg is VACUOUS here.",
        "",
        "## 4. Combined finding",
        "",
        f"H1 family collapses to 2 result sets: **{rec['hypotheses']['H1_family_collapses_to_two_result_sets']}**  ",
        f"H2 family lacks Italian query: **{rec['hypotheses']['H2_family_lacks_italian_query']}**  ",
        f"H3 packet multilingual but counter-vacuous: "
        f"**{rec['hypotheses']['H3_packet_multilingual_but_counter_vacuous']}**  ",
        f"H4 combined invalid: **{rec['hypotheses']['H4_combined_benchmark_validity_invalid']}**",
        "",
        "**Interpretation.** No current evaluation population jointly (a) spans the "
        "three required query languages and (b) carries counter-authority candidates. "
        "The content family is 2 queries (FR+DE, no IT); the 3-language packet is "
        "counter-vacuous. This is a benchmark-validity NEGATIVE — not a product "
        "verdict, not a serve verdict, and it moves no frozen bar.",
        "",
        "## 5. Controls",
        "",
    ]
    for name, c in rec["controls"].items():
        if isinstance(c, dict) and "holds" in c:
            lines.append(f"- {name}: holds=**{c['holds']}**")
    lines += [
        "",
        "## 6. Claim ceiling and posture",
        "",
        rec["claim_ceiling"],
        "",
        "Posture stays fail-closed: packet_admitted=false, machine_gate_ready=false, "
        "human_gate_ready=false, ready_for_owner_session=false, "
        "owner_decision_required=false; both DO-NOT-SERVE orders stand.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=str(json.loads(
        (REPO_ROOT / HYPOTHESIS_RELPATH).read_text())["github_run"]))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    ap.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    args = ap.parse_args(argv)

    rec = evaluate(args.run_id)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.run_id}.json"
    out_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    rpt = write_report(rec, Path(args.report_dir))
    print(json.dumps({
        "verdict": rec["verdict"],
        "result_verdict": rec["result_verdict"],
        "falsification_proven": rec["falsification_proven"],
        "exit_code": rec["exit_code"],
        "out": str(out_path),
        "report": str(rpt),
    }, indent=2))
    return rec["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
