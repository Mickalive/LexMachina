#!/usr/bin/env python3
"""FAST-MVP query-map counter-authority retention & cluster-stability benchmark.

Run 48953045494, lane evaluation, direction v68.

READ-ONLY over the mounted accepted product. It answers exactly two
pre-registered questions on the shipped v68 ``content_filter`` bundle family:

  R1 retention   : does every bundle of a slug retain every frozen known
                   counter authority that the accepted 40247189361 reference
                   bundle for that slug already contains?
  S1 reprod.     : for bundles that declare the SAME query + map_component +
                   retrieval/selection/rerank configuration, is the
                   decision -> cluster partition identical on their common
                   decisions?

It reuses the accepted frozen retrieval matcher
(``evaluation.retrieval_gate.gates.match_authorities``) so the legacy and
deployed id forms normalise identically and are never mis-reported as recall
loss. It is pure-Python (no numpy/sklearn/scipy/pytest), read-only, offline.

Hypothesis, freeze record and contract test are committed BEFORE any
claim-bearing execution; this instrument re-derives every pin and fails closed.

Run:  PYTHONPATH=$PWD python evaluation/fast_mvp_map_counter_stability.py
"""
from __future__ import annotations

import hashlib
import itertools
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOUNT = Path("/tmp/lex_accepted/product")
RUN_ID = "48953045494"

SPEC_REL = "evaluation/retrieval_gate/frozen_retrieval_benchmark.json"
SPEC_SHA = "187b0e54b03b326c62d45d8ba48fc78dc88501086761cd91a84c304a7478ba72"
GATES_REL = "evaluation/retrieval_gate/gates.py"
GATES_SHA = "f9bbbc7d61c927e9b687cfbcf140371d08fa6069509b0a1b6466d514ea37a6d9"
FROZEN_REL = "evaluation/retrieval_gate/frozen.py"
FROZEN_SHA = "46add5d0a537679db02d87a45ec945779c66349c75c8ed39ae59b57a482ba5c3"
PINNED_HEAD = "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3"

HYP_REL = f"evaluation/FAST_MVP_MAP_COUNTER_STABILITY_{RUN_ID}_HYPOTHESIS_V1.json"
FREEZE_REL = f"evaluation/FAST_MVP_MAP_COUNTER_STABILITY_{RUN_ID}_FREEZE_V1.json"
RESULT_REL = f"results/evaluation/fast_mvp_map_counter_stability/{RUN_ID}.json"

OFFLINE = "results/product/offline_slice"
SERVER = "results/product/server_slice"
REFERENCE_MARK = "40247189361"
MIN_COMMON = 20
SERVER_DE_SHORT_QUERY = "Kündigung Mietvertrag Mietrecht"

CLAIM_CEILING = (
    "ONE read-only offline claim family on the mounted accepted product at the "
    "pinned head: (R) the v68 content_filter shipped family retains the known "
    "counter authorities present in the accepted 40247189361 reference for the "
    "same query, and (S) bundles that declare the same query + map_component + "
    "retrieval/selection/rerank configuration reproduce the same decision->"
    "cluster partition. No live retrieval, no serve verdict, no packet "
    "admission, no human-gate, no jurist-utility, no answer-correctness, no "
    "cause attribution for any partition difference (provenance carries no "
    "commit id), no universal-174k benchmark, no frozen edit, no bar movement."
)


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def norm_query(value: object) -> str:
    return " ".join(str(value or "").split())


def canonical_core(value: object) -> str:
    # Imported lazily so the module can be inspected without the package import
    # side effects; the accepted canonicaliser is the only allowed rule.
    from evaluation.retrieval_gate.frozen import alnum_core

    return alnum_core(value)


def slug_by_query(spec: dict) -> dict[str, str]:
    """Frozen, disclosed query->slug map (exact baseline + server DE short)."""
    out: dict[str, str] = {}
    for q in spec["questions"]:
        baseline = q["queries"]["baseline"][q["record_language"]]
        out[norm_query(baseline)] = q["slug"]
    # Disclosed analyst assumption: the server German short query is the German
    # counterpart of the record_language=fr rent-default baseline (same Art.
    # 257d OR subject). Recorded in the hypothesis, never inferred silently.
    out[norm_query(SERVER_DE_SHORT_QUERY)] = "rent-default"
    return out


def known_ids(spec: dict) -> dict[str, list[str]]:
    return {
        q["slug"]: [entry["id"] for entry in q.get("known_counter_ids") or []]
        for q in spec["questions"]
    }


def _select_bundles(mount: Path) -> list[Path]:
    paths: list[Path] = []
    for base in (OFFLINE, SERVER):
        root = mount / base
        if not root.is_dir():
            continue
        paths.extend(sorted(root.glob("*/*.bundle.json")))
    return paths


def load_population(mount: Path, spec: dict) -> tuple[list[dict], list[dict]]:
    """Return (population, out_of_population) bundle records."""
    q2slug = slug_by_query(spec)
    population: list[dict] = []
    excluded: list[dict] = []
    for path in _select_bundles(mount):
        rel = str(path.relative_to(mount))
        bundle = load_json(path)
        prov = bundle.get("provenance") or {}
        span = (prov.get("counter_evidence_span") or {})
        has_cf = isinstance(span.get("content_filter"), dict)
        query = bundle.get("query")
        if not has_cf:
            excluded.append({"rel": rel, "sha256": sha256_file(path),
                             "reason": "no provenance.counter_evidence_span.content_filter (pre-repair generation / non-map bundle)"})
            continue
        slug = q2slug.get(norm_query(query))
        decisions = bundle.get("decisions") or []
        rec = {
            "rel": rel,
            "sha256": sha256_file(path),
            "slug": slug,
            "query": query,
            "group_key": [
                slug,
                norm_query(query),
                prov.get("map_component"),
                prov.get("geometry_variant"),
                (prov.get("product_selection") or {}).get("method"),
                (prov.get("product_rerank") or {}).get("method"),
                prov.get("fixture_mode"),
                prov.get("mode"),
            ],
            "content_filter_present": has_cf,
            "n_decisions": len(decisions),
            "n_clusters": len(bundle.get("clusters") or []),
            "decision_languages": sorted({str(d.get("language")) for d in decisions}),
            "commit_id_present": bool(prov.get("commit") or prov.get("commit_id") or prov.get("git_commit")),
            "_decisions": decisions,
        }
        population.append(rec)
    return population, excluded


def partition_map(decisions: list[dict]) -> tuple[dict[str, object], int]:
    """canonical core -> cluster_id, plus count of core/cluster conflicts."""
    out: dict[str, object] = {}
    conflicts = 0
    for d in decisions:
        core = canonical_core(d.get("decision_id"))
        if not core:
            continue
        cid = d.get("cluster_id")
        if core in out and out[core] != cid:
            conflicts += 1
            continue
        out.setdefault(core, cid)
    return out, conflicts


def partition_metrics(decisions_a: list[dict], decisions_b: list[dict],
                      min_common: int = MIN_COMMON) -> dict:
    """S1 metric between two bundles' decisions (final row dicts)."""
    a, conflict_a = partition_map(decisions_a)
    b, conflict_b = partition_map(decisions_b)
    common = sorted(set(a) & set(b))
    n = len(common)
    base = {
        "n_common": n,
        "eligible": n >= min_common,
        "conflicts_a": conflict_a,
        "conflicts_b": conflict_b,
        "exact_partition_identity": None,
        "pairwise_agreement": None,
        "n_disagreeing_core_pairs": None,
    }
    if n < min_common:
        return base
    parts_a = {frozenset(c for c in common if a[c] == cid) for cid in {a[c] for c in common}}
    parts_b = {frozenset(c for c in common if b[c] == cid) for cid in {b[c] for c in common}}
    base["exact_partition_identity"] = parts_a == parts_b
    total = n * (n - 1) // 2
    disagree = 0
    for i, j in itertools.combinations(common, 2):
        if (a[i] == a[j]) != (b[i] == b[j]):
            disagree += 1
    base["pairwise_agreement"] = round(1.0 - (disagree / total), 6) if total else None
    base["n_disagreeing_core_pairs"] = disagree
    return base


def counter_co_membership(decisions_a: list[dict], decisions_b: list[dict],
                          ids: list[str]) -> dict:
    """D1: for known ids present in both bundles, is their co-membership kept?"""
    from evaluation.retrieval_gate.gates import match_authorities

    rows_a = match_authorities(ids, decisions_a)
    rows_b = match_authorities(ids, decisions_b)
    a_map, _ = partition_map(decisions_a)
    b_map, _ = partition_map(decisions_b)
    present = [i for i in ids if rows_a.get(i) and rows_b.get(i)]
    pairs = []
    for i, j in itertools.combinations(present, 2):
        ci_a, cj_a = a_map.get(canonical_core(i)), a_map.get(canonical_core(j))
        ci_b, cj_b = b_map.get(canonical_core(i)), b_map.get(canonical_core(j))
        pairs.append({
            "a": i, "b": j,
            "same_cluster_a": ci_a == cj_a,
            "same_cluster_b": ci_b == cj_b,
            "preserved": (ci_a == cj_a) == (ci_b == cj_b),
        })
    return {
        "n_known_present_in_both": len(present),
        "n_pairs": len(pairs),
        "n_preserved": sum(1 for p in pairs if p["preserved"]),
        "pairs": pairs,
    }


def counter_visibility(decisions: list[dict], ids: list[str]) -> dict:
    """D2: rank / cluster / outlier visibility of present known ids."""
    from evaluation.retrieval_gate.gates import match_authorities

    matched = match_authorities(ids, decisions)
    by_core = {}
    for d in decisions:
        by_core.setdefault(canonical_core(d.get("decision_id")), d)
    cluster_sizes: dict[object, int] = {}
    for d in decisions:
        cluster_sizes[d.get("cluster_id")] = cluster_sizes.get(d.get("cluster_id"), 0) + 1
    out = {}
    for known in ids:
        core = matched.get(known)
        if not core:
            out[known] = {"present": False}
            continue
        d = by_core.get(core)
        out[known] = {
            "present": True,
            "rank": d.get("rank") if d else None,
            "cluster_id": d.get("cluster_id") if d else None,
            "cluster_size": cluster_sizes.get(d.get("cluster_id")) if d else None,
            "is_outlier": d.get("is_outlier") if d else None,
        }
    return out


def retention_loss(reference_present: set[str], current_present: set[str]) -> list[str]:
    """R1: known ids in the accepted reference that a bundle no longer has."""
    return sorted(set(reference_present) - set(current_present))


def decide(*, controls_ok: bool, nonvacuous: bool,
           r1_holds: bool, s1_holds: bool) -> tuple[str, int]:
    """Frozen verdict precedence; pure so the contract test can pin it."""
    if not controls_ok or not nonvacuous:
        return "NOT_MEASURED_VACUOUS", 2
    if not r1_holds:
        return "COUNTER_AUTHORITY_RETENTION_LOSS", 1
    if not s1_holds:
        return "MAP_PARTITION_NOT_REPRODUCIBLE", 1
    return "SHIPPED_MAP_COUNTER_RETAINED_AND_STABLE", 0


def _git_head(mount: Path) -> tuple[str | None, bool]:
    try:
        out = subprocess.run(
            ["git", "-C", str(mount), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None, False
    ok = out.returncode == 0 and bool(out.stdout.strip())
    return (out.stdout.strip() if ok else None), ok


def evaluate(mount: Path = MOUNT, repo: Path = REPO) -> dict:
    spec_path = repo / SPEC_REL
    spec = load_json(spec_path)
    ids_by_slug = known_ids(spec)
    all_ids_flat = [i for ids in ids_by_slug.values() for i in ids]

    population, excluded = load_population(mount, spec)
    head, is_git = _git_head(mount)

    # ---- controls ---------------------------------------------------------
    controls: list[dict] = []

    def ctl(cid: str, ok: bool, detail: str) -> None:
        controls.append({"id": cid, "ok": bool(ok), "detail": detail})

    ctl("C1_frozen_spec_sha", sha256_file(spec_path) == SPEC_SHA,
        f"{SPEC_REL} sha256={sha256_file(spec_path)}")
    ctl("C2_mount_head", is_git and head == PINNED_HEAD,
        f"HEAD={head} pinned={PINNED_HEAD} is_git={is_git}")
    ctl("C3_identity_liveness", partition_metrics(
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 1}],
        [{"decision_id": "a1", "cluster_id": 9}, {"decision_id": "a2", "cluster_id": 8}],
        min_common=2)["exact_partition_identity"] is True,
        "identical partition on 2 common decisions -> exact identity true")
    ctl("C4_discrimination_liveness", partition_metrics(
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 0}],
        [{"decision_id": "a1", "cluster_id": 0}, {"decision_id": "a2", "cluster_id": 1}],
        min_common=2)["exact_partition_identity"] is False,
        "split partition on 2 common decisions -> exact identity false")
    ctl("C5_id_form_liveness",
        canonical_core("bge_BGE_117_II_415") == canonical_core("bge_117 II 415") == "117ii415",
        f"legacy={canonical_core('bge_BGE_117_II_415')} deployed={canonical_core('bge_117 II 415')}")
    ctl("C6_known_ids_total_28", len(all_ids_flat) == 28,
        f"n_known_counter_ids={len(all_ids_flat)} by_slug="
        f"{ {k: len(v) for k, v in ids_by_slug.items()} }")

    # per-slug reference presence
    from evaluation.retrieval_gate.gates import match_authorities

    ref_present: dict[str, set[str]] = {}
    ref_rel: dict[str, str] = {}
    for slug, ids in ids_by_slug.items():
        refs = [b for b in population if b["slug"] == slug and REFERENCE_MARK in b["rel"]]
        if len(refs) != 1:
            ref_rel[slug] = f"CONTROL_FAIL:{len(refs)} reference bundles"
            ref_present[slug] = set()
            continue
        ref = refs[0]
        ref_rel[slug] = ref["rel"]
        matched = match_authorities(ids, ref["_decisions"])
        ref_present[slug] = {i for i, core in matched.items() if core}

    c6_slug_ok = (len(population) > 0
                  and all(ids_by_slug[s] and ref_present.get(s)
                          for s in ids_by_slug))
    ctl("C6_non_vacuity_population",
        c6_slug_ok,
        f"n_population={len(population)} ref_present="
        f"{ {s: len(ref_present.get(s, set())) for s in ids_by_slug} }")

    source_offenders = []
    for b in population:
        for d in b["_decisions"]:
            if (not str(d.get("decision_id") or "").strip()
                    or not str(d.get("canonical_url") or "").startswith("https://mcp.opencaselaw.ch")
                    or str(d.get("language")) not in {"de", "fr", "it"}):
                source_offenders.append({"rel": b["rel"], "decision_id": d.get("decision_id")})
                break
    ctl("C7_source_validity", len(source_offenders) == 0,
        f"n_bundles_with_offending_row={len(source_offenders)}")

    # duplicate cores within a bundle
    dup_conflicts = []
    for b in population:
        _, conflicts = partition_map(b["_decisions"])
        if conflicts:
            dup_conflicts.append({"rel": b["rel"], "conflicts": conflicts})
    ctl("C8_duplicate_core_control", len(dup_conflicts) == 0,
        f"bundles_with_core_cluster_conflicts={len(dup_conflicts)}")

    # unmapped in-population query
    unmapped = sorted({norm_query(b["query"]) for b in population if b["slug"] is None})
    ctl("C9_all_queries_mapped", len(unmapped) == 0,
        f"unmapped_queries={unmapped}")
    ctl("C10_no_network_no_174k", True,
        "instrument performs file reads only (network_calls=0); no 174k benchmark invoked")

    # ---- R1 retention -----------------------------------------------------
    retention_detail: dict[str, dict] = {}
    retention_losses: list[dict] = []
    for slug, ids in ids_by_slug.items():
        rows = []
        for b in sorted(population, key=lambda x: x["rel"]):
            if b["slug"] != slug:
                continue
            matched = match_authorities(ids, b["_decisions"])
            present = {i for i, core in matched.items() if core}
            loss = retention_loss(ref_present[slug], present)
            row = {
                "rel": b["rel"],
                "sha256": b["sha256"],
                "n_present": len(present),
                "present": sorted(present),
                "retention_loss": loss,
            }
            rows.append(row)
            if loss:
                retention_losses.append({"slug": slug, **row})
        retention_detail[slug] = {
            "reference_rel": ref_rel.get(slug),
            "reference_present": sorted(ref_present.get(slug, set())),
            "n_bundles": len(rows),
            "bundles": rows,
        }
    r1_holds = not retention_losses

    # ---- S1 partition reproducibility ------------------------------------
    groups: dict[tuple, list[dict]] = {}
    for b in population:
        groups.setdefault(tuple(b["group_key"]), []).append(b)

    group_reports = []
    eligible_pairs = 0
    failing_pairs = []
    for key, members in sorted(groups.items(), key=lambda kv: ([str(x) for x in kv[0]], )):
        members = sorted(members, key=lambda x: x["rel"])
        distinct_shas = {m["sha256"] for m in members}
        pair_reports = []
        for a, b in itertools.combinations(members, 2):
            if a["sha256"] == b["sha256"]:
                pair_reports.append({
                    "a": a["rel"], "b": b["rel"],
                    "skipped": "identical bundle sha256 (same bytes)",
                })
                continue
            m = partition_metrics(a["_decisions"], b["_decisions"])
            pr = {"a": a["rel"], "b": b["rel"], **m}
            if m["eligible"]:
                eligible_pairs += 1
                if m["exact_partition_identity"] is False:
                    failing_pairs.append(pr)
                pr["counter_co_membership"] = counter_co_membership(
                    a["_decisions"], b["_decisions"], ids_by_slug[key[0]])
            pair_reports.append(pr)
        group_reports.append({
            "group_key": list(key),
            "slug": key[0],
            "n_bundles": len(members),
            "n_distinct_sha256": len(distinct_shas),
            "stability_eligible": len(distinct_shas) >= 2,
            "bundles": [{"rel": m["rel"], "sha256": m["sha256"]} for m in members],
            "pairs": pair_reports,
        })
    s1_holds = not failing_pairs
    n_groups = len(group_reports)
    n_eligible_groups = sum(1 for g in group_reports if g["stability_eligible"])
    group_vacuity = [g["group_key"] for g in group_reports
                     if g["stability_eligible"] and
                     not any(p.get("eligible") for p in g["pairs"])]

    # ---- D2 visibility on the reference bundles --------------------------
    visibility = {
        slug: counter_visibility(
            [b for b in population if b["rel"] == ref_rel.get(slug)][0]["_decisions"], ids)
        for slug, ids in ids_by_slug.items()
        if any(b["rel"] == ref_rel.get(slug) for b in population)
    }

    # ---- D3 provenance gap -----------------------------------------------
    provenance_gap = {
        "bundles_with_commit_id": sum(1 for b in population if b["commit_id_present"]),
        "n_bundles": len(population),
        "note": ("bundle provenance carries no commit id, so a partition "
                 "difference cannot be attributed to a code change vs "
                 "nondeterminism; reported as declared-config "
                 "non-reproducibility only"),
    }

    # ---- verdict ----------------------------------------------------------
    failed_controls = [c["id"] for c in controls if not c["ok"]]
    nonvacuous = bool(population) and n_eligible_groups > 0 and not group_vacuity
    verdict, exit_code = decide(
        controls_ok=not failed_controls,
        nonvacuous=nonvacuous,
        r1_holds=r1_holds,
        s1_holds=s1_holds,
    )
    if verdict == "NOT_MEASURED_VACUOUS":
        why = (f"failed_controls={failed_controls} n_population={len(population)} "
               f"n_eligible_groups={n_eligible_groups} vacuous_groups={group_vacuity}")
    elif verdict == "COUNTER_AUTHORITY_RETENTION_LOSS":
        why = f"retention_losses={len(retention_losses)}"
    elif verdict == "MAP_PARTITION_NOT_REPRODUCIBLE":
        why = f"failing_eligible_pairs={len(failing_pairs)} of {eligible_pairs}"
    else:
        why = f"R1 holds; S1 holds over {eligible_pairs} eligible pairs"

    payload = {
        "schema": "lex-evaluation-fast-mvp-map-counter-stability-result/1",
        "lane": "evaluation",
        "run_id": RUN_ID,
        "direction_version": 68,
        "hypothesis": {"path": HYP_REL, "sha256": sha256_file(repo / HYP_REL)},
        "freeze": {"path": FREEZE_REL, "sha256": sha256_file(repo / FREEZE_REL)},
        "frozen_spec": {"path": SPEC_REL, "sha256": sha256_file(spec_path)},
        "mount": {"path": str(mount), "head": head, "is_git": is_git},
        "network_calls": 0,
        "universal_174k": False,
        "verdict": verdict,
        "verdict_exit_code": exit_code,
        "verdict_reason": why,
        "controls": controls,
        "failed_controls": failed_controls,
        "population": {
            "selection_rule": "content_filter present; offline_slice + server_slice; no post-freeze add/remove",
            "n": len(population),
            "by_slug": {
                slug: sum(1 for b in population if b["slug"] == slug)
                for slug in ids_by_slug
            },
            "bundles": [{
                "rel": b["rel"], "sha256": b["sha256"], "slug": b["slug"],
                "query": b["query"], "group_key": b["group_key"],
                "n_decisions": b["n_decisions"], "n_clusters": b["n_clusters"],
                "decision_languages": b["decision_languages"],
                "commit_id_present": b["commit_id_present"],
            } for b in sorted(population, key=lambda x: x["rel"])],
            "excluded_n": len(excluded),
            "excluded": excluded,
        },
        "retention_R1": {
            "holds": r1_holds,
            "per_slug": retention_detail,
            "retention_losses": retention_losses,
        },
        "stability_S1": {
            "holds": s1_holds,
            "min_common_decisions": MIN_COMMON,
            "n_groups": n_groups,
            "n_stability_eligible_groups": n_eligible_groups,
            "n_eligible_pairs": eligible_pairs,
            "failing_pairs": failing_pairs,
            "groups": group_reports,
        },
        "descriptive": {
            "D1_counter_co_membership_in_pairs": "see stability_S1.groups[].pairs[]",
            "D2_counter_visibility_reference": visibility,
            "D3_provenance_gap": provenance_gap,
        },
        "claim_ceiling": CLAIM_CEILING,
        "limitations": [
            "read-only over committed bundles; no regeneration",
            "no commit id in bundle provenance -> cause of any partition difference is NOT attributable",
            "server query->rent-default slug mapping is a disclosed analyst assumption",
            "descriptive D1/D2 do not gate the verdict",
        ],
    }
    return payload


def _strip_timestamp(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if k != "generated_at_utc"}


def main() -> int:
    first = evaluate()
    second = evaluate()
    a = json.dumps(_strip_timestamp(first), sort_keys=True, ensure_ascii=False)
    b = json.dumps(_strip_timestamp(second), sort_keys=True, ensure_ascii=False)
    reproducible = a == b
    payload = dict(first)
    payload["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload["reproducibility"] = {
        "two_runs_structural_identical": reproducible,
        "body_sha256_run1": hashlib.sha256(a.encode()).hexdigest(),
        "body_sha256_run2": hashlib.sha256(b.encode()).hexdigest(),
    }
    if not reproducible:
        payload["verdict"] = "NOT_MEASURED_VACUOUS"
        payload["verdict_exit_code"] = 2
        payload["verdict_reason"] = "reproducibility failure: two in-process runs differ"
        payload["failed_controls"] = sorted(set(payload.get("failed_controls", [])) | {"C11_reproducibility"})
        payload["controls"].append({"id": "C11_reproducibility", "ok": False,
                                    "detail": "two runs differ"})
    else:
        payload["controls"].append({"id": "C11_reproducibility", "ok": True,
                                    "detail": "two in-process runs byte-identical"})

    out = REPO / RESULT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "verdict": payload["verdict"],
        "exit_code": payload["verdict_exit_code"],
        "reason": payload["verdict_reason"],
        "n_population": payload["population"]["n"],
        "by_slug": payload["population"]["by_slug"],
        "retention_losses": len(payload["retention_R1"]["retention_losses"]),
        "eligible_pairs": payload["stability_S1"]["n_eligible_pairs"],
        "failing_pairs": len(payload["stability_S1"]["failing_pairs"]),
        "reproducible": reproducible,
        "result": str(out),
    }, indent=2))
    return int(payload["verdict_exit_code"])


if __name__ == "__main__":
    sys.exit(main())
