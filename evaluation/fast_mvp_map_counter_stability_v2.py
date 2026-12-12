#!/usr/bin/env python3
"""FAST-MVP query-map counter retention & same-input cluster reproducibility (v2).

Run 48953045494, lane evaluation, direction v68.

V1 (``evaluation/fast_mvp_map_counter_stability.py``) is preserved untouched and
returned NOT_MEASURED_VACUOUS. V2 corrects two v1 control-scope defects that are
disclosed and frozen in the v2 hypothesis:

  * reference selection is per (slug, query) group, not per slug, so a FR
    offline bundle is never compared to a DE server bundle;
  * the frozen source-validity LANGUAGE clause is scoped to the retrieval
    baseline pool and is reported (D4), not used to void a map measurement; the
    id/url clauses remain gating.

The substantive metric R1 is unchanged. S1 is NARROWED to bundle pairs with the
IDENTICAL canonical decision set, so a partition difference cannot be blamed on
a different retrieved input set; exact partition identity, zero tolerance.

Pure-Python, read-only, offline.

Run:  PYTHONPATH=$PWD python evaluation/fast_mvp_map_counter_stability_v2.py
"""
from __future__ import annotations

import hashlib
import itertools
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOUNT = Path("/tmp/lex_accepted/product")
RUN_ID = "48953045494"

from evaluation import fast_mvp_map_counter_stability as V1  # noqa: E402

SPEC_REL = V1.SPEC_REL
SPEC_SHA = V1.SPEC_SHA
PINNED_HEAD = V1.PINNED_HEAD
MIN_COMMON = V1.MIN_COMMON

HYP_REL = f"evaluation/FAST_MVP_MAP_COUNTER_STABILITY_{RUN_ID}_V2_HYPOTHESIS_V1.json"
FREEZE_REL = f"evaluation/FAST_MVP_MAP_COUNTER_STABILITY_{RUN_ID}_V2_FREEZE_V1.json"
RESULT_REL = f"results/evaluation/fast_mvp_map_counter_stability/{RUN_ID}_v2.json"

CLAIM_CEILING = (
    "ONE read-only offline claim family on the mounted accepted product at the "
    "pinned head: (R) the v68 content_filter shipped family retains the known "
    "counter authorities present in the same-query accepted 40247189361 "
    "reference, and (S) within the same declared map_component/retrieval/"
    "selection/rerank configuration AND the identical retrieved decision set, "
    "the shipped decision->cluster partition reproduces exactly. No live "
    "retrieval, no serve verdict, no packet admission, no human-gate, no "
    "jurist-utility, no answer-correctness, no cause attribution (provenance "
    "carries no commit id), no universal-174k benchmark, no frozen edit, no "
    "bar movement."
)


def _same_set(pa: dict, pb: dict) -> bool:
    return set(pa) == set(pb)


def evaluate(mount: Path = MOUNT, repo: Path = REPO) -> dict:
    spec = V1.load_json(repo / SPEC_REL)
    ids_by_slug = V1.known_ids(spec)
    all_ids = [i for v in ids_by_slug.values() for i in v]

    population, excluded = V1.load_population(mount, spec)
    head, is_git = V1._git_head(mount)
    from evaluation.retrieval_gate.gates import match_authorities

    # ---- query groups & references ---------------------------------------
    qgroups: dict[tuple, list[dict]] = {}
    for b in population:
        qgroups.setdefault((b["slug"], V1.norm_query(b["query"])), []).append(b)

    qgroup_report: dict[str, dict] = {}
    ref_present: dict[tuple, set[str]] = {}
    ref_rel: dict[tuple, str] = {}
    ref_failures: list[dict] = []
    for key, members in sorted(qgroups.items(), key=lambda kv: ([str(x) for x in kv[0]],)):
        slug, query = key
        ids = ids_by_slug.get(slug, [])
        refs = [b for b in members if V1.REFERENCE_MARK in b["rel"]]
        label = f"{slug} :: {query[:48]}"
        if len(refs) != 1:
            ref_rel[key] = f"CONTROL_FAIL:{len(refs)} reference bundles"
            ref_present[key] = set()
            ref_failures.append({"group": label, "n_reference": len(refs)})
            qgroup_report[label] = {"n_bundles": len(members),
                                    "reference_rel": ref_rel[key],
                                    "reference_present": []}
            continue
        ref = refs[0]
        ref_rel[key] = ref["rel"]
        matched = match_authorities(ids, ref["_decisions"]) if ids else {}
        ref_present[key] = {i for i, core in matched.items() if core}
        qgroup_report[label] = {"n_bundles": len(members),
                                "reference_rel": ref["rel"],
                                "reference_present": sorted(ref_present[key])}

    # ---- controls ---------------------------------------------------------
    controls: list[dict] = []

    def ctl(cid: str, ok: bool, detail: str) -> None:
        controls.append({"id": cid, "ok": bool(ok), "detail": detail})

    ctl("C1_frozen_spec_sha", V1.sha256_file(repo / SPEC_REL) == SPEC_SHA,
        f"sha256={V1.sha256_file(repo / SPEC_REL)}")
    ctl("C2_mount_head", is_git and head == PINNED_HEAD,
        f"HEAD={head} pinned={PINNED_HEAD} is_git={is_git}")
    ctl("C3_identity_liveness", V1.partition_metrics(
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 1}],
        [{"decision_id": "a1", "cluster_id": 9}, {"decision_id": "a2", "cluster_id": 8}],
        min_common=2)["exact_partition_identity"] is True, "identical -> true")
    ctl("C4_discrimination_liveness", V1.partition_metrics(
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 0}],
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 1}],
        min_common=2)["exact_partition_identity"] is False, "split -> false")
    ctl("C5_id_form_liveness",
        V1.canonical_core("bge_BGE_117_II_415") == V1.canonical_core("bge_117 II 415") == "117ii415",
        "legacy == deployed == 117ii415")
    ctl("C6_known_ids_total_28", len(all_ids) == 28, f"n={len(all_ids)}")

    bad_rows = []
    for b in population:
        for d in b["_decisions"]:
            if (not str(d.get("decision_id") or "").strip()
                    or not str(d.get("canonical_url") or "").startswith("https://mcp.opencaselaw.ch")):
                bad_rows.append({"rel": b["rel"], "decision_id": d.get("decision_id")})
                break
    ctl("C7a_row_id_url_validity", len(bad_rows) == 0, f"bad_rows={len(bad_rows)}")

    dup = [{"rel": b["rel"], "conflicts": V1.partition_map(b["_decisions"])[1]}
           for b in population if V1.partition_map(b["_decisions"])[1]]
    ctl("C8_duplicate_core_control", len(dup) == 0, f"bundles_with_conflicts={len(dup)}")

    unmapped = sorted({V1.norm_query(b["query"]) for b in population if b["slug"] is None})
    ctl("C9_all_queries_mapped", len(unmapped) == 0, f"unmapped={unmapped}")

    c10_ok = (not ref_failures) and all(
        ref_present.get(k) for k, members in qgroups.items()
        if ids_by_slug.get(k[0]))
    ctl("C10_same_query_references", c10_ok,
        f"ref_failures={ref_failures} ref_present="
        f"{ {str(k): len(v) for k, v in ref_present.items()} }")

    # ---- R1 retention (per same-query group) ------------------------------
    retention: dict[str, dict] = {}
    retention_losses: list[dict] = []
    for key, members in sorted(qgroups.items(), key=lambda kv: ([str(x) for x in kv[0]],)):
        slug, query = key
        ids = ids_by_slug.get(slug, [])
        rows = []
        for b in sorted(members, key=lambda x: x["rel"]):
            matched = match_authorities(ids, b["_decisions"]) if ids else {}
            present = {i for i, core in matched.items() if core}
            loss = V1.retention_loss(ref_present.get(key, set()), present)
            row = {"rel": b["rel"], "sha256": b["sha256"],
                   "n_present": len(present), "present": sorted(present),
                   "retention_loss": loss}
            rows.append(row)
            if loss:
                retention_losses.append({"group": f"{slug} :: {query[:48]}", **row})
        retention[f"{slug} :: {query[:48]}"] = {
            "reference_rel": ref_rel.get(key),
            "reference_present": sorted(ref_present.get(key, set())),
            "n_bundles": len(rows),
            "bundles": rows,
        }
    r1_holds = not retention_losses

    # ---- S1 same-decision-set reproducibility ----------------------------
    groups: dict[tuple, list[dict]] = {}
    for b in population:
        groups.setdefault(tuple(b["group_key"]), []).append(b)

    group_reports = []
    eligible_pairs = 0
    failing_pairs = []
    cross_set_pairs = 0
    cross_set_fail = 0
    for key, members in sorted(groups.items(), key=lambda kv: ([str(x) for x in kv[0]],)):
        members = sorted(members, key=lambda x: x["rel"])
        same_set = []
        cross = []
        for a, b in itertools.combinations(members, 2):
            if a["sha256"] == b["sha256"]:
                continue
            pa, _ = V1.partition_map(a["_decisions"])
            pb, _ = V1.partition_map(b["_decisions"])
            m = V1.partition_metrics(a["_decisions"], b["_decisions"])
            pr = {"a": a["rel"], "b": b["rel"], **m}
            if _same_set(pa, pb):
                if m["eligible"]:
                    eligible_pairs += 1
                    if m["exact_partition_identity"] is False:
                        failing_pairs.append({**pr, "group": list(key)})
                same_set.append(pr)
            else:
                cross_set_pairs += 1
                if m["eligible"] and m["exact_partition_identity"] is False:
                    cross_set_fail += 1
                cross.append(pr)
        group_reports.append({
            "group_key": list(key),
            "slug": key[0],
            "n_bundles": len(members),
            "n_distinct_sha256": len({m["sha256"] for m in members}),
            "n_same_set_pairs": len(same_set),
            "n_same_set_diff_partition": sum(
                1 for p in same_set if p.get("exact_partition_identity") is False),
            "n_cross_set_pairs": len(cross),
            "same_set_pairs": same_set,
            "cross_set_pairs": cross,
        })
    s1_holds = not failing_pairs
    n_groups = len(group_reports)

    # ---- descriptive ------------------------------------------------------
    und_rows = 0
    und_bundles = []
    for b in population:
        n = sum(1 for d in b["_decisions"] if str(d.get("language")) not in {"de", "fr", "it"})
        if n:
            und_rows += n
            und_bundles.append({"rel": b["rel"], "n_rows_not_de_fr_it": n})
    visibility = {
        label: V1.counter_visibility(
            [b for b in population if b["rel"] == info["reference_rel"]][0]["_decisions"],
            ids_by_slug[label.split(" :: ")[0]])
        for label, info in qgroup_report.items()
        if info["reference_rel"] and any(b["rel"] == info["reference_rel"] for b in population)
    }

    failed_controls = [c["id"] for c in controls if not c["ok"]]
    nonvacuous = bool(population) and eligible_pairs > 0 and not ref_failures
    verdict, exit_code = V1.decide(
        controls_ok=not failed_controls,
        nonvacuous=nonvacuous,
        r1_holds=r1_holds,
        s1_holds=s1_holds,
    )
    # v2 verdict vocabulary (same precedence, same-input scope explicit)
    verdict = {
        "MAP_PARTITION_NOT_REPRODUCIBLE":
            "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT",
        "SHIPPED_MAP_COUNTER_RETAINED_AND_STABLE":
            "SHIPPED_MAP_COUNTER_RETAINED_AND_REPRODUCIBLE_ON_IDENTICAL_INPUT",
    }.get(verdict, verdict)
    if verdict == "NOT_MEASURED_VACUOUS":
        why = (f"failed_controls={failed_controls} n_population={len(population)} "
               f"eligible_same_set_pairs={eligible_pairs} ref_failures={ref_failures}")
    elif verdict == "COUNTER_AUTHORITY_RETENTION_LOSS":
        why = f"retention_losses={len(retention_losses)}"
    elif verdict == "MAP_PARTITION_NOT_REPRODUCIBLE_ON_IDENTICAL_INPUT":
        why = f"same-set failing_pairs={len(failing_pairs)} of {eligible_pairs}"
    else:
        why = f"R1 holds; S1 holds over {eligible_pairs} same-set eligible pairs"

    payload = {
        "schema": "lex-evaluation-fast-mvp-map-counter-stability-result/2",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "direction_version": 68,
        "hypothesis": {"path": HYP_REL, "sha256": V1.sha256_file(repo / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": V1.sha256_file(repo / FREEZE_REL)},
        "v1_result": {
            "path": "results/evaluation/fast_mvp_map_counter_stability/48953045494.json",
            "sha256": V1.sha256_file(repo / "results/evaluation/fast_mvp_map_counter_stability/48953045494.json"),
            "verdict": "NOT_MEASURED_VACUOUS",
            "preserved_untouched": True,
        },
        "frozen_spec": {"path": SPEC_REL, "sha256": V1.sha256_file(repo / SPEC_REL)},
        "mount": {"path": str(mount), "head": head, "is_git": is_git},
        "network_calls": 0,
        "universal_174k": False,
        "verdict": verdict,
        "verdict_exit_code": exit_code,
        "verdict_reason": why,
        "controls": controls,
        "failed_controls": failed_controls,
        "population": {
            "n": len(population),
            "by_slug": {s: sum(1 for b in population if b["slug"] == s) for s in ids_by_slug},
            "query_groups": qgroup_report,
            "bundles": [{
                "rel": b["rel"], "sha256": b["sha256"], "slug": b["slug"],
                "query": b["query"], "group_key": b["group_key"],
                "n_decisions": b["n_decisions"], "n_clusters": b["n_clusters"],
                "decision_languages": b["decision_languages"],
                "commit_id_present": b["commit_id_present"],
            } for b in sorted(population, key=lambda x: x["rel"])],
            "excluded_n": len(excluded), "excluded": excluded,
        },
        "retention_R1": {"holds": r1_holds, "per_group": retention,
                         "retention_losses": retention_losses},
        "stability_S1": {
            "holds": s1_holds,
            "min_common_decisions": MIN_COMMON,
            "n_groups": n_groups,
            "n_eligible_same_set_pairs": eligible_pairs,
            "n_failing_same_set_pairs": len(failing_pairs),
            "failing_pairs": failing_pairs,
            "cross_set_pairs_descriptive": {
                "n_pairs": cross_set_pairs,
                "n_diff_partition": cross_set_fail,
                "note": "different retrieved decision sets; cannot distinguish nondeterminism from input-set dependence; gates nothing",
            },
            "groups": group_reports,
        },
        "descriptive": {
            "D2_counter_visibility_reference": visibility,
            "D3_provenance_gap": {
                "bundles_with_commit_id": sum(1 for b in population if b["commit_id_present"]),
                "n_bundles": len(population),
            },
            "D4_source_language": {
                "gating": False,
                "n_rows_not_de_fr_it": und_rows,
                "n_bundles": len(und_bundles),
                "bundles": und_bundles,
                "note": "language 'und' is a metadata finding; the frozen language clause is scoped to the retrieval baseline pool, not to map cluster assignment",
            },
        },
        "claim_ceiling": CLAIM_CEILING,
        "limitations": [
            "read-only over committed bundles; no regeneration",
            "no commit id in bundle provenance -> cause of any partition difference is NOT attributable",
            "server query->rent-default slug mapping is a disclosed analyst assumption",
            "S1 is restricted to same-decision-set pairs; cross-set differences are descriptive only",
            "'und' language rows are reported, not gated",
        ],
    }
    return payload


def _strip(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if k != "generated_at_utc"}


def main() -> int:
    first = evaluate()
    second = evaluate()
    a = json.dumps(_strip(first), sort_keys=True, ensure_ascii=False)
    b = json.dumps(_strip(second), sort_keys=True, ensure_ascii=False)
    reproducible = a == b
    payload = dict(first)
    payload["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload["controls"].append({"id": "C12_reproducibility", "ok": reproducible,
                                "detail": "two in-process runs byte-identical"
                                if reproducible else "two runs differ"})
    payload["reproducibility"] = {
        "two_runs_structural_identical": reproducible,
        "body_sha256_run1": hashlib.sha256(a.encode()).hexdigest(),
        "body_sha256_run2": hashlib.sha256(b.encode()).hexdigest(),
    }
    if not reproducible:
        payload["verdict"] = "NOT_MEASURED_VACUOUS"
        payload["verdict_exit_code"] = 2
        payload["verdict_reason"] = "reproducibility failure: two in-process runs differ"
        payload["failed_controls"] = sorted(set(payload.get("failed_controls", [])) |
                                            {"C12_reproducibility"})
    out = REPO / RESULT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": payload["verdict"], "exit_code": payload["verdict_exit_code"],
        "reason": payload["verdict_reason"],
        "n_population": payload["population"]["n"],
        "by_slug": payload["population"]["by_slug"],
        "retention_losses": len(payload["retention_R1"]["retention_losses"]),
        "eligible_same_set_pairs": payload["stability_S1"]["n_eligible_same_set_pairs"],
        "failing_same_set_pairs": payload["stability_S1"]["n_failing_same_set_pairs"],
        "cross_set_pairs": payload["stability_S1"]["cross_set_pairs_descriptive"]["n_pairs"],
        "und_rows": payload["descriptive"]["D4_source_language"]["n_rows_not_de_fr_it"],
        "reproducible": reproducible, "result": str(out),
    }, indent=2))
    return int(payload["verdict_exit_code"])


if __name__ == "__main__":
    sys.exit(main())
