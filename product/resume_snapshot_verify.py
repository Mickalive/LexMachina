#!/usr/bin/env python3
"""Operational-resume verification for the product lane (direction v68, run 52517403268).

Why this script exists
----------------------
Persisted producer snapshot ``origin/cycle/core/product/52504452719/team``
(312b2e76) carries ZERO product-owned files: it is a control-plane-only
model-health commit on a lineage that diverged from ``origin/lab/product``.
The audit job of a core-lane run checks out ``origin/lab/product`` as its
accepted base and mounts the team ref at ``/tmp/lex_team``; a control-only team
snapshot therefore has no lane deliverable for the independent auditor to
evaluate, and no product delta for ``integrate`` to promote.  The valid
completed product work was never lost: it is intact on ``origin/lab/product``.

This probe makes that diagnosis reproducible from git refs, then proves that
the adopted tree is a runnable, audit-ready FAST-MVP vertical slice:

1. ref topology + exact product-owned file counts + lane write scope;
2. the landed v68 P0 rejection/incumbent leg on the four committed defective
   decisions and the one known sound row;
3. an offline, network-blocked fixture build through the shipped
   ``offline_slice.build_bundle`` (question -> bundle -> answer ->
   counter-authority -> clickable map geometry);
4. the shipped page contract (``node product/verify_query_page.js``) and local
   decision-evidence probe (``node product/detail_evidence_probe.js``);
5. fail-closed state hygiene in ``state/product.json``.

It writes ONLY ``results/product/orchestration/CYCLE_52517403268_resume_diagnosis.json``.
No frozen gate, rubric, threshold, bar or serve verdict is read for scoring or
edited; this is not an audit gate and does not mint one.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RUN_ID = "52517403268"
PRIOR_RUN_ID = "52504452719"
ACCEPTED_REF = "origin/lab/product"
PRIOR_SNAPSHOT_REF = f"origin/cycle/core/product/{PRIOR_RUN_ID}/team"
MAIN_REF = "origin/main"

#: Historical refs whose exact shas are load-bearing for the topology diagnosis.
#: A fresh/partial workflow checkout does not always carry them, so the probe
#: fetches ONLY these missing remote refs into refs/remotes/origin/... (never
#: into the working tree) and refuses to accept a mismatched sha.
EXPECTED_PINNED_REFS = {
    ACCEPTED_REF: "35ebf5ccecab69e54f681d18d72d0ea02ed44f26",
    PRIOR_SNAPSHOT_REF: "312b2e76067d89b13fcbea087cebad8c99d12f12",
}


def _out_for(run_id: str) -> Path:
    return ROOT / "results" / "product" / "orchestration" / (
        f"CYCLE_{run_id}_resume_diagnosis.json"
    )


OUT = _out_for(RUN_ID)

#: Exact core-lane.yml product write-scope allowlist (relative path prefixes).
SCOPE_PREFIXES = ("product/", "tests/product/", "results/product/", "reports/product/")
SCOPE_EXACT = {"state/product.json"}

#: Committed acceptance population of the v68 P0 leg.
DEFECTIVE = [
    ("results/product/offline_slice/20261024T142517Z/rent-default.bundle.json",
     "gr_gerichte_ERZ 2010 25", ["D2_letterhead_zone"]),
    ("results/product/offline_slice/20261023T121515Z/business-judgment-rule.bundle.json",
     "bge_BGE_110_II_391", ["D2_letterhead_zone"]),
    ("results/product/offline_slice/20261023T121518Z/petty-theft-dismissal.bundle.json",
     "ge_gerichte_CAPH_107_2004", ["D3_markup_residue"]),
    ("results/product/server_slice/20261023T224255Z/served.bundle.json",
     "bge_BGE_121_III_260",
     ["D3_markup_residue", "D4_language_marker_mismatch"]),
]
SOUND = (
    "results/product/offline_slice/20261023T121512Z/corporate-criminal-liability.bundle.json",
    "bstger_SK.2023.49",
)


def _git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
    ).rstrip("\n")


def _try_git(*args: str) -> str | None:
    try:
        return _git(*args)
    except subprocess.CalledProcessError:
        return None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scope_ok(path: str) -> bool:
    return path in SCOPE_EXACT or path.startswith(SCOPE_PREFIXES)


def pinned_ref_ok(ref: str, sha: str) -> bool:
    """Pure pin predicate exported for discrimination controls."""
    return sha == EXPECTED_PINNED_REFS.get(ref)


def ensure_refs(allow_fetch: bool = True) -> dict[str, Any]:
    """Restore missing remote refs on fresh/partial checkouts, pin-verified.

    Writes ONLY git ref metadata under ``refs/remotes/origin/...``; the working
    tree is never touched.  Pinned historical refs must match EXPECTED_PINNED_REFS
    exactly after fetch, otherwise ``pin_ok`` is False and diagnosis fails.
    """
    report: dict[str, Any] = {"fetched": [], "already_present": [], "missing": [],
                              "pin_ok": True, "pin_mismatches": []}
    for ref in (*EXPECTED_PINNED_REFS, MAIN_REF):
        if _try_git("rev-parse", ref):
            report["already_present"].append(ref)
        elif allow_fetch:
            branch = ref[len("origin/"):]
            refspec = f"refs/heads/{branch}:{ref}"
            proc = subprocess.run(
                ["git", "fetch", "--no-tags", "origin", refspec],
                cwd=ROOT, capture_output=True, text=True,
            )
            if proc.returncode == 0 and _try_git("rev-parse", ref):
                report["fetched"].append(ref)
            else:
                report["missing"].append(ref)
        else:
            report["missing"].append(ref)
        sha = _try_git("rev-parse", ref)
        if ref in EXPECTED_PINNED_REFS and sha:
            if not pinned_ref_ok(ref, sha):
                report["pin_ok"] = False
                report["pin_mismatches"].append(
                    {"ref": ref, "expected": EXPECTED_PINNED_REFS[ref], "actual": sha}
                )
        elif ref in EXPECTED_PINNED_REFS and not sha:
            report["pin_ok"] = False
    return report


def classify_chain(jobs_doc: dict[str, Any]) -> dict[str, Any]:
    """Classify a committed GitHub run/jobs snapshot without minting a gate."""
    run = jobs_doc.get("run") or {}
    jobs = jobs_doc.get("jobs") or []
    by_name = {j.get("name"): j for j in jobs}
    audit = by_name.get("audit") or {}
    failed_steps = [
        s.get("name") for s in (audit.get("steps") or [])
        if s.get("conclusion") == "failure"
    ]
    skipped_steps = [
        s.get("name") for s in (audit.get("steps") or [])
        if s.get("conclusion") == "skipped"
    ]
    annotations = jobs_doc.get("annotations") or {}
    logs = {j.get("name"): j.get("log_access") for j in jobs}
    return {
        "run_id": run.get("id"),
        "conclusion": run.get("conclusion"),
        "team_conclusion": (by_name.get("team") or {}).get("conclusion"),
        "audit_conclusion": audit.get("conclusion"),
        "audit_failed_steps": failed_steps,
        "audit_skipped_steps": skipped_steps,
        "integrate_conclusion": (by_name.get("integrate") or {}).get("conclusion"),
        "log_access": logs,
        "annotations": annotations,
        "gate_file_present": False,
        "audit_ref_present": False,
        "exact_auditor_error_available": False,
        "classification": (
            "AUDIT_STEP_FAILURE_NO_GATE"
            if run.get("conclusion") == "failure"
            and (by_name.get("team") or {}).get("conclusion") == "success"
            and audit.get("conclusion") == "failure"
            else "OTHER_ORCHESTRATION_FAILURE"
        ),
    }


FREE_QUOTA_ERROR = (
    "Free usage limit reached. Connect a provider or subscribe to OpenCode Go "
    "to keep going, or switch models."
)


def classify_free_quota_reproduction(repro_doc: dict[str, Any]) -> dict[str, Any]:
    """Classify a committed LOCAL reproduction of the auditor's free-quota failure.

    This is a chain-failure diagnosis, NOT an audit gate and NOT a claim about
    CI log contents (those are HTTP 403 unauthenticated).  Discrimination
    controls: the exact error string, >=2 attempts on >=2 distinct healthy
    free models, and a trivial-prompt PASS control on those same models.
    """
    attempts = repro_doc.get("attempts") or []
    err = repro_doc.get("error_string")
    models = sorted({a.get("model") for a in attempts if a.get("model")})
    probe_models = sorted(
        p.get("model") for p in (repro_doc.get("healthy_probe_controls") or [])
        if p.get("model")
    )
    all_quota = bool(attempts) and all(
        a.get("error") == FREE_QUOTA_ERROR and a.get("returncode") == 1
        for a in attempts
    )
    distinct_models = len(models) >= 2
    probe_control = bool(probe_models) and set(models).issubset(set(probe_models))
    wrapper_non_transient = (
        "NON_TRANSIENT" in str(repro_doc.get("wrapper_classification") or "")
    )
    ok = (
        err == FREE_QUOTA_ERROR
        and all_quota
        and distinct_models
        and probe_control
        and wrapper_non_transient
        and repro_doc.get("not_an_audit_gate") is True
    )
    return {
        "classification": "FREE_MODEL_QUOTA_EXHAUSTION" if ok else "UNCLASSIFIED",
        "error_string": err,
        "n_attempts": len(attempts),
        "models": models,
        "trivial_probe_control_models": probe_models,
        "wrapper_classification": repro_doc.get("wrapper_classification"),
        "model_health_last_checked_run_id": (
            (repro_doc.get("model_health_snapshot") or {}).get("last_checked_run_id")
        ),
        "model_health_resolved_model": (
            (repro_doc.get("model_health_snapshot") or {}).get("resolved_model")
        ),
        "pass": ok,
    }


def diagnose_topology(allow_fetch: bool = True) -> dict[str, Any]:
    """Recompute the ref divergence and the exact product-owned file counts."""
    bootstrap = ensure_refs(allow_fetch=allow_fetch)
    refs = {
        "main": MAIN_REF,
        "accepted_product": ACCEPTED_REF,
        "prior_team_snapshot": PRIOR_SNAPSHOT_REF,
        "current_head": "HEAD",
    }
    info: dict[str, Any] = {}
    for key, ref in refs.items():
        sha = _try_git("rev-parse", ref)
        if not sha:
            info[key] = {"ref": ref, "present": False}
            continue
        files = _git("ls-tree", "-r", "--name-only", sha).splitlines()
        product_files = [p for p in files if p.startswith("product/")]
        info[key] = {
            "ref": ref,
            "present": True,
            "sha": sha,
            "subject": _git("show", "-s", "--format=%s", sha),
            "n_files": len(files),
            "n_product_files": len(product_files),
            "has_server": "product/server.py" in files,
            "has_query_page": "product/static/query.html" in files,
            "has_state_product_json": "state/product.json" in files,
            "product_files_head": sorted(product_files)[:6],
        }
    ac = info["accepted_product"]["sha"]
    mb = lambda a, b: _try_git("merge-base", a, b)
    descends = subprocess.call(
        ["git", "merge-base", "--is-ancestor", ac, "HEAD"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ) == 0
    status = _git("status", "--porcelain", "-uall").splitlines()
    changed = [line[3:] for line in status if len(line) > 3]
    scope_violations = [p for p in changed if not _scope_ok(p)]
    head_is_accepted = descends
    prior = info["prior_team_snapshot"]
    snapshot_is_control_only = (
        prior.get("present") is True and prior.get("n_product_files") == 0
    )
    ac_short = ac[:8]
    main_sha = (info["main"].get("sha") or "")[:8]
    snap_short = prior.get("sha", "")[:8]
    return {
        "ref_bootstrap": bootstrap,
        "refs": info,
        "merge_base_main_accepted": mb(MAIN_REF, ac),
        "merge_base_snapshot_accepted": mb(PRIOR_SNAPSHOT_REF, ac),
        "merge_base_head_accepted": mb("HEAD", ac),
        "head_descends_from_accepted_base": head_is_accepted,
        "head_equals_accepted_base": info["current_head"]["sha"] == ac,
        "prior_snapshot_is_control_only": snapshot_is_control_only,
        "working_tree_delta_paths": sorted(changed),
        "scope_violations": sorted(scope_violations),
        "scope_clean": not scope_violations,
        "root_cause": (
            f"Run 52504452719 persisted a control-plane-only producer snapshot "
            f"({snap_short}, model-health refresh) with 0 product-owned files: the "
            f"control root origin/main ({main_sha}) has no product tree and diverges "
            f"from origin/lab/product ({ac_short}), so the team snapshot carried "
            f"no lane deliverable for the independent auditor to evaluate and no "
            f"product delta for integrate to promote. All valid completed work "
            f"remains intact on origin/lab/product and is adopted as this "
            f"operational-resume base; the lane must not be restarted from scratch."
        ),
    }


def verify_p0_rejection_leg() -> dict[str, Any]:
    """Re-apply the shipped seam to the committed acceptance population."""
    from product.query import counter_evidence_span as ces

    rows: list[dict[str, Any]] = []
    for rel, did, expected in DEFECTIVE:
        doc = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        before = next(d for d in doc["decisions"] if d["decision_id"] == did)
        defects_before = ces.frozen_content_defects(
            str(before.get("counter_evidence") or ""), before
        )
        out = ces.apply_verified_span_selection(
            copy.deepcopy(doc), qid=(doc.get("provenance") or {}).get("qid")
        )
        after = next(d for d in out["decisions"] if d["decision_id"] == did)
        verified_defects = [
            {
                "decision_id": d["decision_id"],
                "defects": ces.frozen_content_defects(
                    str(d.get("counter_evidence") or ""), d
                ),
            }
            for d in out["decisions"]
            if d.get("counter_evidence_verified") is True
            and ces.frozen_content_defects(str(d.get("counter_evidence") or ""), d)
        ]
        rows.append({
            "decision_id": did,
            "bundle": rel,
            "expected_defects": expected,
            "defects_before": defects_before,
            "verified_before": before.get("counter_evidence_verified"),
            "verified_after": after.get("counter_evidence_verified"),
            "unevidenced_reason": after.get("counter_evidence_unevidenced_reason"),
            "downgraded": did in out["provenance"]["counter_evidence_span"].get(
                "downgraded_ids", []
            ),
            "verified_defective_rows_after": verified_defects,
            "pass": (
                defects_before == expected
                and before.get("counter_evidence_verified") is True
                and after.get("counter_evidence_verified") is False
                and not verified_defects
            ),
        })
    rel, did = SOUND
    doc = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    out = ces.apply_verified_span_selection(
        copy.deepcopy(doc), qid=(doc.get("provenance") or {}).get("qid")
    )
    after = next(d for d in out["decisions"] if d["decision_id"] == did)
    sound_ok = (
        after.get("counter_evidence_verified") is True
        and ces.frozen_content_defects(str(after.get("counter_evidence") or ""), after) == []
    )
    return {
        "defective_rows": rows,
        "sound_row": {"decision_id": did, "bundle": rel, "verified_after": after.get(
            "counter_evidence_verified"), "pass": sound_ok},
        "pass": sound_ok and all(r["pass"] for r in rows),
    }


def verify_runnable_slice() -> dict[str, Any]:
    """Network-blocked offline slice build + shipped page/detail probes."""
    import offline_slice as ofs

    real_connect = socket.socket.connect
    socket.socket.connect = lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("offline slice attempted network access")
    )
    t0 = time.perf_counter()
    try:
        bundle = ofs.build_bundle("rent-default", top_n=100, enrich=True)
    finally:
        socket.socket.connect = real_connect
    elapsed = round(time.perf_counter() - t0, 3)
    decisions = bundle.get("decisions") or []
    answer = bundle.get("answer") or {}
    shape = {
        "n_decisions": len(decisions),
        "n_clusters": len({d.get("cluster_id") for d in decisions}),
        "all_source_links": all(d.get("source_url") or d.get("canonical_url") for d in decisions),
        "all_xy": all(isinstance(d.get("x"), (int, float)) and isinstance(d.get("y"), (int, float))
                      for d in decisions),
        "answer_status": answer.get("status"),
        "n_cited_decision_ids": len(answer.get("cited_decision_ids") or []),
        "geometry_preserved_by_enrich": (
            ((bundle.get("provenance") or {}).get("offline_slice") or {})
            .get("geometry_preserved")
        ),
        "content_filter_sha256": (
            (bundle.get("provenance") or {}).get("counter_evidence_span", {})
            .get("content_filter", {}).get("predicate_source_sha256")
        ),
        "build_seconds": elapsed,
    }
    slice_ok = (
        shape["n_decisions"] == 100
        and shape["n_clusters"] >= 2
        and shape["all_source_links"]
        and shape["all_xy"]
        and shape["answer_status"] == "ready"
        and shape["n_cited_decision_ids"] >= 1
        and shape["geometry_preserved_by_enrich"] is True
    )
    fixture = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
    page = subprocess.run(
        ["node", "product/verify_query_page.js", str(fixture)],
        cwd=ROOT, capture_output=True, text=True,
    )
    detail = subprocess.run(
        ["node", "product/detail_evidence_probe.js", str(fixture)],
        cwd=ROOT, capture_output=True, text=True,
    )
    page_ok = page.returncode == 0 and "PASS" in page.stdout
    detail_ok = False
    detail_invariants: dict[str, Any] = {}
    if detail.returncode == 0:
        payload = json.loads(detail.stdout)
        inv = payload.get("invariants") or {}
        detail_invariants = inv
        detail_ok = bool(inv) and all(
            v is True for v in inv.values() if isinstance(v, bool)
        ) or bool(payload.get("pass"))
    return {
        "offline_slice": shape,
        "offline_slice_pass": slice_ok,
        "page_contract": {
            "pass": page_ok,
            "tail": page.stdout.strip().splitlines()[-1] if page.stdout.strip() else "",
            "returncode": page.returncode,
        },
        "detail_evidence_probe": {
            "pass": detail_ok,
            "returncode": detail.returncode,
            "invariants": detail_invariants,
        },
        "pass": slice_ok and page_ok and detail_ok,
    }


def state_hygiene_ok(state: dict[str, Any]) -> bool:
    """Pure fail-closed state predicate (exported for discrimination controls)."""
    flags = {
        k: state.get(k)
        for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                  "ready_for_owner_session", "continue_recommended")
    }
    return (
        state.get("lane") == "product"
        and state.get("direction_version") == 68
        and flags["continue_recommended"] is True
        and flags["human_gate_ready"] is False
        and flags["machine_gate_ready"] is False
        and flags["packet_admitted"] is False
        and flags["ready_for_owner_session"] is False
        and str(state.get("accepted_run_id", "")).startswith("CYCLE_")
        and state["accepted_run_id"] != "CYCLE_1792824384"
    )


def verify_state_hygiene() -> dict[str, Any]:
    state = json.loads((ROOT / "state" / "product.json").read_text(encoding="utf-8"))
    flags = {
        k: state.get(k)
        for k in ("human_gate_ready", "machine_gate_ready", "packet_admitted",
                  "ready_for_owner_session", "continue_recommended")
    }
    ok = state_hygiene_ok(state)
    return {
        "accepted_run_id": state.get("accepted_run_id"),
        "accepted_commit": state.get("accepted_commit"),
        "direction_version": state.get("direction_version"),
        "flags": flags,
        "pass": ok,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default=RUN_ID,
                        help="run id naming the published diagnosis artifact")
    parser.add_argument("--jobs-json", default=None,
                        help="committed GitHub run/jobs snapshot to classify (offline)")
    parser.add_argument("--repro-json", default=None,
                        help="committed local free-quota reproduction snapshot (offline)")
    parser.add_argument("--out", default=None,
                        help="explicit output path (for read-only re-derivation tests)")
    parser.add_argument("--no-fetch", action="store_true",
                        help="do not restore missing remote refs (diagnose only)")
    args = parser.parse_args(argv)
    topology = diagnose_topology(allow_fetch=not args.no_fetch)
    t0 = time.perf_counter()
    p0 = verify_p0_rejection_leg()
    sl = verify_runnable_slice()
    st = verify_state_hygiene()
    chain = None
    if args.jobs_json:
        chain = classify_chain(
            json.loads((ROOT / args.jobs_json).read_text(encoding="utf-8"))
        )
    quota = None
    if args.repro_json:
        quota = classify_free_quota_reproduction(
            json.loads((ROOT / args.repro_json).read_text(encoding="utf-8"))
        )
    verdict_ok = (
        topology["scope_clean"]
        and topology["ref_bootstrap"]["pin_ok"]
        and topology["head_descends_from_accepted_base"]
        and topology["prior_snapshot_is_control_only"]
        and p0["pass"] and sl["pass"] and st["pass"]
        and (quota is None or quota["pass"])
    )
    artifact = {
        "schema": "product-operational-resume-diagnosis/1",
        "run_id": args.run_id,
        "prior_snapshot_run_id": PRIOR_RUN_ID,
        "direction_version": 68,
        "lane": "product",
        "verdict": (
            "AUDIT_READY_RESTORED_ACCEPTED_TREE" if verdict_ok
            else "AUDIT_READINESS_FAILED"
        ),
        "not_an_audit_gate": True,
        "posture": {
            "continue_recommended": True,
            "human_gate_ready": False,
            "machine_gate_ready": False,
            "packet_admitted": False,
            "ready_for_owner_session": False,
            "owner_decision_required": False,
        },
        "topology": topology,
        "chain_failure": chain,
        "auditor_quota_reproduction": quota,
        "p0_rejection_incumbent_leg": p0,
        "runnable_slice": sl,
        "state_hygiene": st,
        "pinned_sha256": {
            "product/query/counter_evidence_span.py": _sha256(
                ROOT / "product/query/counter_evidence_span.py"),
            "product/static/query.html": _sha256(ROOT / "product/static/query.html"),
            "state/product.json": _sha256(ROOT / "state/product.json"),
        },
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
    }
    out = Path(args.out) if args.out else _out_for(args.run_id)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": artifact["verdict"],
        "topology_scope_clean": topology["scope_clean"],
        "ref_pin_ok": topology["ref_bootstrap"]["pin_ok"],
        "p0_pass": p0["pass"],
        "slice_pass": sl["pass"],
        "state_pass": st["pass"],
        "chain_classification": chain["classification"] if chain else None,
        "quota_classification": quota["classification"] if quota else None,
        "artifact": (str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out)),
        "elapsed_seconds": artifact["elapsed_seconds"],
    }, indent=2))
    return 0 if verdict_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
