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
OUT = ROOT / "results" / "product" / "orchestration" / (
    f"CYCLE_{RUN_ID}_resume_diagnosis.json"
)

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


def diagnose_topology() -> dict[str, Any]:
    """Recompute the ref divergence and the exact product-owned file counts."""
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
    snapshot_is_control_only = info["prior_team_snapshot"].get("n_product_files", 0) == 0
    return {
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
            "Run 52504452719 persisted a control-plane-only producer snapshot "
            "(312b2e76, model-health refresh) with 0 product-owned files: the "
            "control root origin/main (52f2004a) has no product tree and diverges "
            "from origin/lab/product (35ebf5cce), so the team snapshot carried "
            "no lane deliverable for the independent auditor to evaluate and no "
            "product delta for integrate to promote. All valid completed work "
            "remains intact on origin/lab/product and is adopted as this "
            "operational-resume base; the lane must not be restarted from scratch."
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


def main() -> int:
    t0 = time.perf_counter()
    topology = diagnose_topology()
    p0 = verify_p0_rejection_leg()
    sl = verify_runnable_slice()
    st = verify_state_hygiene()
    artifact = {
        "schema": "product-operational-resume-diagnosis/1",
        "run_id": RUN_ID,
        "prior_snapshot_run_id": PRIOR_RUN_ID,
        "direction_version": 68,
        "lane": "product",
        "verdict": (
            "AUDIT_READY_RESTORED_ACCEPTED_TREE"
            if (topology["scope_clean"] and topology["head_descends_from_accepted_base"]
                and topology["prior_snapshot_is_control_only"]
                and p0["pass"] and sl["pass"] and st["pass"])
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
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "verdict": artifact["verdict"],
        "topology_scope_clean": topology["scope_clean"],
        "p0_pass": p0["pass"],
        "slice_pass": sl["pass"],
        "state_pass": st["pass"],
        "artifact": str(OUT.relative_to(ROOT)),
        "elapsed_seconds": artifact["elapsed_seconds"],
    }, indent=2))
    return 0 if artifact["verdict"] == "AUDIT_READY_RESTORED_ACCEPTED_TREE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
