#!/usr/bin/env python3
"""v68 ordered item-(2) PRECONDITION GATE v2 (C1-split successor) for the evaluation lane.

SUCCESSOR INSTRUMENT, NOT AN EDIT OF THE ACCEPTED v1 GATE. The v1 gate
(evaluation/v68_item2_precondition_gate.py, sha256 9c2b78c8...) and its
result of record (results/evaluation/v68_item2_precondition_gate/50233797072.json,
verdict INTEGRITY_FAILURE on control C1, decision NOT_YET_DISCRIMINATING) are
PRESERVED UNMODIFIED. v1 control C1 conflated two properties: execution
stability (pins identical before and after execution - held) and hypothesis
pin currency against a moving accepted product mount (failed on exactly one
pin, mount state/product.json, advanced by later accepted product cycles).

This v2 instrument applies the sanctioned fix recorded in
results/evaluation/v68_item2_precondition_gate/50233797072_C1_pin_diagnosis.json:
a NEW hypothesis/freeze pair under a NAMED run id re-pins the current accepted
mount, and the C1 split is stated in that hypothesis BEFORE execution:
  C1a_execution_stability          pins_before == pins_after
  C1b_hypothesis_currency_at_freeze  every pin in THIS hypothesis equals the
                                    live mount at execution time

The P1/P2/P3 decision rule, the frozen 15-member family (taken from the
accepted instrument evaluation/counter_evidence_quality_benchmark.py by
hash-verified import, never re-typed), the frozen RULES_LABEL vocabulary and
the verdict vocabulary are BYTE-FOR-BYTE the v1 rules; no threshold, bar,
rubric or predicate is changed.

Usage:
  python3 -m evaluation.v68_item2_precondition_gate_v2 \
      --out results/evaluation/v68_item2_precondition_gate/50239776208.json
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCHEMA = "lex-evaluation-v68-item2-precondition-gate/2"
RUN_ID = "50239776208"
HYP_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_HYPOTHESIS_V1.json"
FREEZE_REL = "evaluation/V68_ITEM2_PRECONDITION_GATE_50239776208_FREEZE_V1.json"
MOUNT = Path("/tmp/lex_accepted/product")
ACCEPTED_INSTRUMENT_REL = "evaluation/counter_evidence_quality_benchmark.py"
ACCEPTED_INSTRUMENT_SHA = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d")
RULES_REL = "evaluation/frozen_bars/RULES_LABEL.json"
RULES_SHA = (
    "4457e971df3dc5d10af2a727aa675afc15a15564c18eed4cede0af5eb41b4608")


# --------------------------------------------------------------------------- #
# small deterministic helpers
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    return sha256_bytes(path.read_bytes()) if path.is_file() else None


def sha256_json(obj: object) -> str:
    return sha256_bytes(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def utc_now() -> str:
    return (datetime.now(timezone.utc).replace(microsecond=0)
            .isoformat().replace("+00:00", "Z"))


def git_head(repo: Path) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=30)
        return p.stdout.strip() or None if p.returncode == 0 else None
    except Exception:
        return None


def git_commit_present(repo: Path, sha: str) -> tuple[bool, str | None]:
    try:
        t = subprocess.run(["git", "-C", str(repo), "cat-file", "-t", sha],
                           capture_output=True, text=True, timeout=30)
        if t.returncode != 0 or t.stdout.strip() != "commit":
            return False, None
        m = subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%s", sha],
                           capture_output=True, text=True, timeout=30)
        return True, (m.stdout.strip() if m.returncode == 0 else None)
    except Exception:
        return False, None


def role_of(rel: str) -> str:
    """Role key of a bundle path: server/served or offline/<query>."""
    parts = rel.split("/")
    if "server_slice" in parts:
        return "server/served"
    name = parts[-1]
    return "offline/" + name.split(".bundle.json")[0]


def multiset_relation(frozen_roles: dict, post_roles: dict) -> dict:
    """Multiset superset test per role. Sets/relations, never bare totals."""
    roles = sorted(set(frozen_roles) | set(post_roles))
    per_role = {}
    superset = True
    for r in roles:
        need = int(frozen_roles.get(r, 0))
        have = int(post_roles.get(r, 0))
        ok = have >= need
        superset = superset and ok
        per_role[r] = {"frozen": need, "post_repair": have,
                       "satisfied": ok, "deficit": max(0, need - have)}
    return {
        "superset": superset,
        "per_role": per_role,
        "deficit_roles": {r: v["deficit"] for r, v in per_role.items()
                          if v["deficit"]},
        "frozen_total": sum(frozen_roles.values()),
        "post_repair_total": sum(post_roles.values()),
    }


def marker_lines(text: str, token: str) -> list[int]:
    return [i for i, line in enumerate(text.splitlines(), 1) if token in line]


LANG_PATTERNS = {
    "fr": ("quelles", "sous", "conditions", "bailleur", "résilier", "loyer",
           "droit", "suisse", "exceptions", "limites", "dans", "le", "la", "les",
           "par", "pour", "est", "un", "une", "en"),
    "de": ("unter", "welchen", "voraussetzungen", "vermieter", "kündigen",
           "kündigung", "mietvertrag", "mietrecht", "zahlungsverzug", "recht",
           "schweizer", "ausnahmen", "grenzen", "der", "die", "das", "und",
           "nach", "ist", "ein", "eine"),
    "it": ("quali", "condizioni", "locatore", "risolvere", "contratto",
           "locazione", "ritardo", "pagamento", "affitto", "diritto",
           "svizzero", "eccezioni", "limiti", "giurisprudenziali", "esistono",
           "il", "lo", "la", "e", "per", "del", "della"),
}


def classify_language(query: str) -> str:
    """Deterministic function-word vote; validated by control C7 on frozen text."""
    toks = set(re.findall(r"[a-zà-öø-ÿ]+", query.lower()))
    scores = {lang: len(toks & set(words)) for lang, words in LANG_PATTERNS.items()}
    best = max(scores, key=lambda k: (scores[k], -list(scores).index(k)))
    return best if scores[best] >= 2 else "und"


# --------------------------------------------------------------------------- #
# measurement legs
# --------------------------------------------------------------------------- #
def verify_pins(hyp: dict) -> dict:
    rows = []
    ok = True
    for rel, expected in hyp["frozen_family_FROZEN"]["members_sha256_FROZEN"].items():
        actual = sha256_file(MOUNT / rel)
        match = actual == expected
        ok = ok and match
        rows.append({"input": f"baseline_family:{rel}", "expected": expected,
                     "actual": actual, "match": match})
    st = hyp["population_FROZEN"]["mount_state_product_json"]
    actual = sha256_file(MOUNT / st["path"])
    match = actual == st["sha256"]
    ok = ok and match
    rows.append({"input": f"mount:{st['path']}", "expected": st["sha256"],
                 "actual": actual, "match": match})
    rules = sha256_file(REPO / RULES_REL)
    match = rules == RULES_SHA
    ok = ok and match
    rows.append({"input": f"repo:{RULES_REL}", "expected": RULES_SHA,
                 "actual": rules, "match": match})
    inst = sha256_file(REPO / ACCEPTED_INSTRUMENT_REL)
    match = inst == ACCEPTED_INSTRUMENT_SHA
    ok = ok and match
    rows.append({"input": f"repo:{ACCEPTED_INSTRUMENT_REL}",
                 "expected": ACCEPTED_INSTRUMENT_SHA, "actual": inst,
                 "match": match})
    return {"all_match": ok, "checks": rows}


def load_accepted_family() -> tuple[dict, dict]:
    """Import the accepted instrument only after hash verification."""
    src = REPO / ACCEPTED_INSTRUMENT_REL
    actual = sha256_file(src)
    if actual != ACCEPTED_INSTRUMENT_SHA:
        raise RuntimeError(f"accepted instrument sha mismatch: {actual}")
    spec = importlib.util.spec_from_file_location(
        "_v68_gate_accepted_cq", src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    family: dict[str, str] = {}
    for family_name, rels in mod.PROBE_BUNDLES.items():
        for rel in rels:
            family[rel] = role_of(rel)
    family[mod.PRIOR_CYCLE_CONTROL] = role_of(mod.PRIOR_CYCLE_CONTROL)
    return family, {"PROBE_BUNDLES": {k: list(v) for k, v in mod.PROBE_BUNDLES.items()},
                    "PRIOR_CYCLE_CONTROL": mod.PRIOR_CYCLE_CONTROL}


def post_repair_inventory() -> list[dict]:
    out = []
    for slice_dir in ("offline_slice", "server_slice"):
        base = MOUNT / "results" / "product" / slice_dir
        if not base.is_dir():
            continue
        for bundle in sorted(base.glob("*/*.bundle.json")):
            try:
                doc = load_json(bundle)
            except Exception:
                continue
            ces = ((doc.get("provenance") or {}).get("counter_evidence_span") or {})
            if "content_filter" not in ces:
                continue
            rel = str(bundle.relative_to(MOUNT))
            out.append({"path": rel, "role": role_of(rel),
                        "n_downgraded": ces.get("n_downgraded"),
                        "n_incumbent_downgraded": ces.get("n_incumbent_downgraded")})
    return out


def leg_markers(hyp: dict) -> dict:
    spec = hyp["leg_markers_FROZEN"]
    p = MOUNT / spec["path"]
    text = p.read_text(encoding="utf-8") if p.is_file() else ""
    found = {t: marker_lines(text, t) for t in spec["tokens"]}
    product = load_json(MOUNT / "state/product.json")
    delivery = product.get("v68_delivery") or {}
    return {
        "path": spec["path"],
        "sha256": sha256_file(p),
        "expected_sha256": spec["sha256_at_mount"],
        "markers": found,
        "all_markers_found": all(v for v in found.values()),
        "v68_delivery_status": delivery.get("status"),
        "v68_delivery_component": delivery.get("component"),
        "landed": bool(all(v for v in found.values())
                       and delivery.get("status") == "LANDED"),
    }


def scored_statuses() -> list[str]:
    rules = load_json(REPO / RULES_REL)
    return list(((rules.get("rubric") or {}).get("scored_statuses")) or [])


def packet_leg(hyp: dict) -> dict:
    root_rel = hyp["population_FROZEN"]["packet_root"]
    root = MOUNT / root_rel
    scored = {str(s).strip().lower() for s in scored_statuses()}
    bundles = []
    total_c = total_v = 0
    if root.is_dir():
        for b in sorted(root.glob("*.bundle.json")):
            doc = load_json(b)
            rows = doc.get("decisions") or []
            status = {}
            for r in rows:
                s = str(r.get("counter_status"))
                status[s] = status.get(s, 0) + 1
            cand = [r for r in rows
                    if str(r.get("counter_status") or "").strip().lower() in scored]
            ver = [r for r in cand if r.get("counter_evidence_verified") is True]
            total_c += len(cand)
            total_v += len(ver)
            bundles.append({
                "bundle": b.name,
                "query": doc.get("query"),
                "query_language": classify_language(str(doc.get("query") or "")),
                "n_decisions": len(rows),
                "counter_status_counts": status,
                "n_scored_counter_candidates": len(cand),
                "n_counter_evidence_verified_scored": len(ver),
            })
    return {
        "root": root_rel,
        "root_present": root.is_dir(),
        "scored_statuses": sorted(scored),
        "bundles": bundles,
        "n_scored_counter_candidates_total": total_c,
        "n_counter_evidence_verified_scored_total": total_v,
        "non_vacuous": total_c >= 1,
        "verdict": ("NON_VACUOUS" if total_c >= 1 else "VACUOUS_NO_COUNTER_CANDIDATES"),
    }


def language_ledger(family: dict) -> dict:
    queries = {}
    for rel in family:
        doc = load_json(MOUNT / rel)
        q = str(doc.get("query") or "")
        queries.setdefault(q, {"n": 0, "language": classify_language(q)})
        queries[q]["n"] += 1
    languages = sorted({v["language"] for v in queries.values()})
    return {
        "n_members": len(family),
        "distinct_query_strings": len(queries),
        "query_languages_present": languages,
        "missing_required_query_languages": [l for l in ("de", "fr", "it")
                                             if l not in languages],
        "queries": [{"query": q, **v} for q, v in sorted(queries.items())],
    }


def requirement4_read(hyp: dict) -> dict:
    pop = hyp["population_FROZEN"]
    accept = pop["accepted_product_commit_pointer"]
    present, msg = git_commit_present(MOUNT, accept)
    product = load_json(MOUNT / "state/product.json")
    head = git_head(MOUNT)
    return {
        "accepted_cycle_pointer_in_product_state": product.get("accepted_run_id"),
        "accepted_commit_pointer_in_product_state": product.get("accepted_commit"),
        "expected_cycle_pointer": pop["accepted_product_cycle_pointer"],
        "expected_commit_pointer": accept,
        "accept_commit_object_present": present,
        "accept_commit_message": msg,
        "mount_head": head,
        "mount_head_is_later_producer_commit": head != accept,
        "note": ("Both halves read, not assumed. The mount HEAD may be a later "
                 "producer commit; the accepted pointer halves are the "
                 "state pointers plus the existing accept-commit object."),
    }


def controls(family: dict, rel: dict, packet: dict) -> dict:
    c = {}
    # C1 is SPLIT in v2 (stated in the hypothesis BEFORE execution):
    #   C1a execution stability         - pins identical before and after
    #   C1b hypothesis currency at freeze - this hypothesis's pins equal the
    #                                     live mount at execution time
    c["C1a_execution_stability"] = {"holds": None, "detail": "set by caller"}
    c["C1b_hypothesis_currency_at_freeze"] = {"holds": None,
                                             "detail": "set by caller"}
    # C2: planted-negative detector control.
    absent = "TOKEN_ABSENT_FROM_THIS_TEXT_9f3a"
    c["C2_marker_detector_must_not_fire_on_absent_text"] = {
        "holds": marker_lines("some text\nwithout the token", absent) == [],
        "detail": "absent token -> []",
    }
    # C3: multiset relation on synthetic roles.
    a = multiset_relation({"a": 4}, {"a": 3})
    b = multiset_relation({"a": 4}, {"a": 5})
    d = multiset_relation({"a": 1, "b": 1}, {"a": 2})
    c["C3_multiset_relation_synthetic"] = {
        "holds": (a["superset"] is False and a["deficit_roles"] == {"a": 1}
                  and b["superset"] is True
                  and d["superset"] is False and d["deficit_roles"] == {"b": 1}),
        "detail": {"{a:4} vs {a:3}": a, "{a:4} vs {a:5}": b,
                   "{a:1,b:1} vs {a:2}": d},
    }
    # C4: empty packet -> zero candidates.
    empty_rows = []
    scored = {s.lower() for s in packet["scored_statuses"]}
    n_empty = sum(1 for r in empty_rows
                  if str(r.get("counter_status") or "").lower() in scored)
    c["C4_empty_packet_must_have_zero_candidates"] = {
        "holds": n_empty == 0, "detail": "empty bundle -> 0 scored candidates"}
    # C5: frozen rules sha.
    rules = sha256_file(REPO / RULES_REL)
    c["C5_frozen_rules_sha_matches_disk"] = {
        "holds": rules == RULES_SHA, "detail": {"expected": RULES_SHA,
                                                "actual": rules}}
    # C6: no forbidden invocation in this instrument's own source.
    src = Path(__file__).read_text(encoding="utf-8")
    import_hits = re.findall(
        r"(?m)^\s*(?:from|import)\s+.*(fast_mvp_current_head_ca_falsifier|"
        r"mapping_free_recall_falsifier|d2_path_scope_probe)", src)
    call_hits = re.findall(r"classify_verified_row\s*\(", src)
    c["C6_no_forbidden_invocation"] = {
        "holds": (not import_hits and not call_hits),
        "detail": ("no import/invocation of the standing falsification, the "
                   "D1-D4 classifier, d2_path_scope_probe or the 174k "
                   "benchmark; the accepted instrument is loaded only for its "
                   "frozen family constants"),
        "import_hits": import_hits,
        "classifier_call_hits": call_hits,
    }
    # C7: language classifier on the frozen query texts.
    fr = ("Sous quelles conditions un bailleur peut-il résilier un bail "
          "d'habitation pour retard dans le paiement du loyer selon le droit "
          "suisse, et quelles exceptions ou limites jurisprudentielles existent ?")
    de = "Kündigung Mietvertrag Mietrecht"
    it = ("In quali condizioni il locatore può risolvere un contratto di "
          "locazione per ritardo nel pagamento dell'affitto secondo il diritto "
          "svizzero, e quali eccezioni o limiti giurisprudenziali esistono?")
    got = [classify_language(fr), classify_language(de), classify_language(it)]
    c["C7_language_classifier_on_frozen_text"] = {
        "holds": got == ["fr", "de", "it"],
        "detail": {"expected": ["fr", "de", "it"], "actual": got},
    }
    return c


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def run(out_path: Path) -> int:
    started = time.time()
    hyp = load_json(REPO / HYP_REL)
    freeze = load_json(REPO / FREEZE_REL)

    pins_before = verify_pins(hyp)
    family, family_source = load_accepted_family()
    frozen_roles: dict[str, int] = {}
    for role in family.values():
        frozen_roles[role] = frozen_roles.get(role, 0) + 1

    inventory = post_repair_inventory()
    post_roles: dict[str, int] = {}
    for row in inventory:
        post_roles[row["role"]] = post_roles.get(row["role"], 0) + 1

    relation = multiset_relation(frozen_roles, post_roles)
    leg = leg_markers(hyp)
    packet = packet_leg(hyp)
    lang = language_ledger(family)
    r4 = requirement4_read(hyp)
    ctrl = controls(family, relation, packet)

    pins_after = verify_pins(hyp)
    ctrl["C1a_execution_stability"] = {
        "holds": bool(pins_before["checks"] == pins_after["checks"]),
        "detail": "every pin record identical before and after execution",
    }
    ctrl["C1b_hypothesis_currency_at_freeze"] = {
        "holds": bool(pins_before["all_match"]),
        "detail": "every pin in THIS hypothesis (frozen before execution) "
                  "matches the live accepted mount at execution time",
    }
    ctrl["C8_hypothesis_and_freeze_pins"] = {
        "holds": (sha256_file(REPO / HYP_REL) == (
                      freeze.get("hypothesis_sha256")
                      or (freeze.get("hypothesis") or {}).get("sha256"))
                  and sha256_file(REPO / FREEZE_REL) is not None),
        "detail": {"hypothesis_sha256": sha256_file(REPO / HYP_REL),
                   "frozen_hypothesis_sha256": (
                       freeze.get("hypothesis_sha256")
                       or (freeze.get("hypothesis") or {}).get("sha256"))},
    }
    ctrl["C9_mount_head_is_git_resolved"] = {
        "holds": r4["mount_head"] is not None,
        "detail": r4["mount_head"],
    }

    p1 = leg["landed"]
    p2 = relation["superset"]
    p3 = packet["non_vacuous"]
    execute = bool(p1 and p2 and p3)
    verdict = "EXECUTE_ITEM2" if execute else "NOT_YET_DISCRIMINATING"

    failed_controls = [k for k, v in ctrl.items() if v.get("holds") is not True]
    integrity_fail = bool(failed_controls)

    record = {
        "schema": SCHEMA,
        "lane": "evaluation",
        "direction_version": 68,
        "run_id": RUN_ID,
        "generated_at_utc": utc_now(),
        "elapsed_s": round(time.time() - started, 3),
        "verdict": verdict if not integrity_fail else "INTEGRITY_FAILURE",
        "exit_code": 2 if integrity_fail else 0,
        "ordered_work_item": hyp["ordered_work_item"],
        "hypothesis": {"path": HYP_REL, "sha256": sha256_file(REPO / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_file(REPO / FREEZE_REL)},
        "product_mount": str(MOUNT),
        "product_mount_head": r4["mount_head"],
        "requirement4_both_halves": r4,
        "frozen_family_source": {
            "instrument": ACCEPTED_INSTRUMENT_REL,
            "sha256_verified": ACCEPTED_INSTRUMENT_SHA,
            **family_source,
            "roles": frozen_roles,
        },
        "post_repair_inventory": {
            "n_bundles": len(inventory),
            "roles": post_roles,
            "bundles": inventory,
        },
        "set_relation_REQUIREMENT_16": relation,
        "preconditions": {
            "P1_rejection_incumbent_leg_landed": p1,
            "P2_full_flagship_family_regenerated": p2,
            "P3_packet_of_record_non_vacuous": p3,
            "decision_rule": hyp["preconditions_FROZEN"]["decision_rule"],
        },
        "leg_markers": leg,
        "packet_of_record": packet,
        "language_ledger_REPORTED_ONLY": lang,
        "controls": ctrl,
        "failed_controls": failed_controls,
        "pins_before": pins_before,
        "pins_after": pins_after,
        "falsifier_reexecuted": False,
        "d2_path_scope_probe_reexecuted": False,
        "universal_174k_benchmark_rerun": False,
        "network_calls": 0,
        "frozen_bar_moved": False,
        "frozen_edit": False,
        "serve_verdict_issued": False,
        "numeric_environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "posture": hyp["posture"],
        "claim_ceiling": hyp["claim_ceiling"],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "verdict": record["verdict"],
        "P1": p1, "P2": p2, "P3": p3,
        "matched_per_role": relation["per_role"],
        "deficit_roles": relation["deficit_roles"],
        "packet_candidates": packet["n_scored_counter_candidates_total"],
        "failed_controls": failed_controls,
        "out": str(out_path),
    }, indent=1))
    return record["exit_code"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    return run(Path(args.out))


if __name__ == "__main__":
    raise SystemExit(main())
