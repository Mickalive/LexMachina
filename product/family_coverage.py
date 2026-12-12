#!/usr/bin/env python3
"""Flagship-family per-role coverage instrument (direction v68 ordered work 2).

Why this exists
---------------
Direction v68 ordered work item (2) orders a FULL-FAMILY REGENERATION whose
success rule is stated over *the flagship offline/server slice family the
frozen probe baselines on*.  The family definition lives in the ACCEPTED
Core Evaluation instrument ``evaluation/counter_evidence_quality_benchmark.py``
(sha256 ``aac86527...``) and is consumed here by pin + re-hash, never
re-derived: 10 offline rent-default bundles + 4 server served bundles + 1
prior-cycle offline rent-default control = **15 members** in two roles
(``offline_slice/rent-default`` 11, ``server_slice/served`` 4).

Two independent producer/evaluation readings of that family disagreed, and the
disagreement was a real population deficit rather than a prose problem:

* the product's own ``content_family_probe`` measured 0 verified+defective rows
  across the whole fixed-path family and reported the item-(2) success rule met;
* Core Evaluation's precondition gate (run 48875118218, PENDING audit at the
  time this instrument was written) reported ``NOT_YET_DISCRIMINATING`` because
  the post-repair population was short **one** ``server_slice/served`` member
  (3 present against a frozen requirement of 4).

The relation that matters is a **multiset superset per role**, never a matched
cardinality: equal overall totals can hide a role deficit, so the overall
15-vs-51 style comparison must not be allowed to satisfy the check.  This
module computes exactly that relation over bundles that actually carry
``provenance.counter_evidence_span.content_filter`` (i.e. regenerated on the
fixed path) and publishes the per-role counts, any deficit, and the frozen
D2/D3/D4 defect histogram over the same population.

What it never does
------------------
* never edits, re-derives, re-tunes or re-weights the frozen family, the frozen
  D1-D4 predicates, the rubric, a threshold or a bar;
* never runs the evaluation scorer, the standing falsification or any frozen
  bar gate, and never scores a serve verdict or packet admission;
* never rewrites or deletes a historical bundle (they are preserved evidence);
* never asserts legal usefulness, counter-recall or human-gate readiness.

Claim ceiling
-------------
REPORTED-ONLY coverage measurement of committed bundle bytes under the frozen
content predicates, for the product's own ordered-work bookkeeping.  The
headline number this instrument exists to make reproducible is the per-role
post-repair count (notably ``server_slice/served``), which is a population
fact about this repository and nothing else.

Usage
-----
    python3 product/family_coverage.py --run-id 48942447175
    python3 product/family_coverage.py --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from product.query import counter_evidence_span as ces  # noqa: E402

SCHEMA = "product-family-coverage/1"

#: The accepted Core Evaluation instrument the family is defined in.  Product
#: does not own and never edits this file; it is pinned so a reader can see
#: where the 15 paths came from.
FAMILY_SOURCE = "evaluation/counter_evidence_quality_benchmark.py"
FAMILY_SOURCE_SHA256 = (
    "aac86527e5e54f0f9c527daac7ff1016d5124731b8ce673797520ff3dd53067d"
)

#: PROBE_BUNDLES + PRIOR_CYCLE_CONTROL of the accepted instrument, copied
#: verbatim.  10 offline rent-default + 4 server served + 1 control.
FROZEN_FAMILY: dict[str, str] = {
    "results/product/offline_slice/20261023T202433Z/rent-default.bundle.json":
        "a38c757ec40d69837db83841d2e75f8ef3118ef69b0785a9ae506d36b0ca5414",
    "results/product/offline_slice/20261023T202440Z/rent-default.bundle.json":
        "d142eb07401d608481dc603889b4c3d352d034641226a52ea8d63cc6885fb64e",
    "results/product/offline_slice/20261023T203316Z/rent-default.bundle.json":
        "ed00e48752ea516b0324e5fb1522caa00526e177f8e78083fb5da25bb4e668fd",
    "results/product/offline_slice/20261023T212530Z/rent-default.bundle.json":
        "f3511534fcdc0bebfb061bc91ea1792bc19e41fdff6cd445db315ff12e3598d5",
    "results/product/offline_slice/20261023T214943Z/rent-default.bundle.json":
        "3f5cd568a70db1b452caeb390df698b5e63112060c74177785cf676561174312",
    "results/product/offline_slice/20261023T220629Z/rent-default.bundle.json":
        "5702498a77c0f7c390dcd8a71e1e12319f49564f4ffa0840f7a21c91d7cf5227",
    "results/product/offline_slice/20261023T222223Z/rent-default.bundle.json":
        "ffd615fa0042a7841796f1c11d21e3e4b620ad08050fb3ac2f20644299c1e213",
    "results/product/offline_slice/20261023T223903Z/rent-default.bundle.json":
        "9da66d2a87406e846c62a158ca047aa60f448cbc6050b14ef1aaa48a0965bdac",
    "results/product/offline_slice/20261023T224023Z/rent-default.bundle.json":
        "60f3c22323a9f216fd2e8ced52edbbdf2f0bc037f382c9ffd2323a832541901d",
    "results/product/offline_slice/20261023T224250Z/rent-default.bundle.json":
        "75d90d418cf04cc590a2ef9a3a4d42e40a2a3e7e8b2fce21c81ee0e106407334",
    "results/product/server_slice/20261023T223109Z/served.bundle.json":
        "3f259288a1818bd43bae15e8c2d43936090c8b038d152984b9aed877742ff35d",
    "results/product/server_slice/20261023T223909Z/served.bundle.json":
        "f6094589f1a775f1f0848a3aa359824fddb271e714fecdbcc953b98de3c74ff1",
    "results/product/server_slice/20261023T224031Z/served.bundle.json":
        "0173afaa0d3528a8fcb4cd3532463192a5dcc3a1934e2adaac11be2a472ac981",
    "results/product/server_slice/20261023T224255Z/served.bundle.json":
        "f362b196beb6283077be3bbc004b21d9fe6aa382b56b0827a9d6b029ab9e38da",
    "results/product/offline_slice/20261023T190402Z/rent-default.bundle.json":
        "af332f5c68b7eaa0c2648082773ef2712bb969c63fcf64c9e13cd5c3f2420470",
}

#: Defect classes ordered work item (2) is scored on.
DEFECT_CLASSES = (
    "D1_empty_evidence",
    "D2_letterhead_zone",
    "D3_markup_residue",
    "D4_language_marker_mismatch",
)

#: The confirmed content-sound row that must never be dropped by the filter.
CONFIRMED_SOUND_ROW = (
    "results/product/offline_slice/20261024T185300Z"
    "/corporate-criminal-liability.bundle.json",
    "bstger_SK.2023.49",
)

CLAIM_CEILING = (
    "REPORTED-ONLY per-role coverage and frozen-predicate defect histogram over "
    "committed bundle bytes. It re-derives no frozen family, scorer population "
    "or emission predicate, scores no frozen bar, runs no serve verdict and "
    "makes no legal-usefulness or human-gate claim."
)


def role_of(rel: str) -> str:
    """``results/product/<family>/<stamp>/<name>.bundle.json`` -> ``<family>/<name>``.

    The role is derived from the path shape only.  ``first_page.bundle.json``
    therefore classifies as its own role and can never satisfy a
    ``server_slice/served`` requirement by accident.
    """
    parts = Path(rel).parts
    if len(parts) < 5 or parts[0] != "results" or parts[1] != "product":
        raise ValueError(f"not a flagship bundle path: {rel}")
    name = parts[4]
    if not name.endswith(".bundle.json"):
        raise ValueError(f"not a bundle file: {rel}")
    return f"{parts[2]}/{name[: -len('.bundle.json')]}"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def frozen_family() -> dict:
    """Re-hash every frozen member; publish presence + bytes, never rewrite."""
    members = []
    missing = []
    mismatched = []
    for rel, want in FROZEN_FAMILY.items():
        path = ROOT / rel
        if not path.is_file():
            missing.append(rel)
            members.append({"path": rel, "role": role_of(rel), "exists": False})
            continue
        got = _sha256(path)
        ok = got == want
        if not ok:
            mismatched.append(rel)
        members.append({
            "path": rel,
            "role": role_of(rel),
            "exists": True,
            "sha256": got,
            "pinned_sha256": want,
            "sha256_matches_pin": ok,
        })
    counts = Counter(m["role"] for m in members)
    return {
        "source": FAMILY_SOURCE,
        "source_sha256_pin": FAMILY_SOURCE_SHA256,
        "n_members": len(members),
        "n_present": sum(1 for m in members if m["exists"]),
        "role_counts": dict(sorted(counts.items())),
        "members": members,
        "missing": missing,
        "sha256_mismatches": mismatched,
        "all_present_and_pinned": not missing and not mismatched,
    }


def _has_content_filter(bundle: dict) -> bool:
    prov = bundle.get("provenance") or {}
    span = prov.get("counter_evidence_span") or {}
    return bool(span.get("content_filter"))


def post_repair_population() -> dict:
    """Every committed flagship bundle regenerated on the fixed (filtered) path.

    Identified from the bytes (``provenance.counter_evidence_span.content_filter``),
    never hard-coded, so a future regeneration is picked up automatically and a
    lost member shows up as a deficit rather than being assumed present.
    """
    bundles = []
    for family in ("offline_slice", "server_slice"):
        base = ROOT / "results" / "product" / family
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.bundle.json")):
            rel = str(path.relative_to(ROOT))
            try:
                bundle = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not _has_content_filter(bundle):
                continue
            bundles.append((rel, bundle))
    counts = Counter(role_of(rel) for rel, _ in bundles)
    return {
        "n_bundles": len(bundles),
        "role_counts": dict(sorted(counts.items())),
        "paths": [rel for rel, _ in bundles],
        "_bundles": bundles,
    }


def defect_histogram(population: dict) -> dict:
    """Frozen D1-D4 histogram over verified rows of the post-repair population."""
    hist = {cls: 0 for cls in DEFECT_CLASSES}
    rows = []
    for rel, bundle in population["_bundles"]:
        for d in bundle.get("decisions") or []:
            if d.get("counter_evidence_verified") is not True:
                continue
            ev = str(d.get("counter_evidence") or "")
            defects = ces.frozen_content_defects(ev, d)
            for cls in defects:
                hist[cls] = hist.get(cls, 0) + 1
            if defects:
                rows.append({
                    "path": rel,
                    "decision_id": d.get("decision_id"),
                    "defects": defects,
                })
    return {"histogram": hist, "verified_defective_rows": rows}


def confirmed_sound_row() -> dict:
    rel, decision_id = CONFIRMED_SOUND_ROW
    path = ROOT / rel
    if not path.is_file():
        return {"path": rel, "decision_id": decision_id, "present": False,
                "still_verified": None}
    bundle = _load(rel)
    row = next(
        (d for d in bundle.get("decisions") or []
         if d.get("decision_id") == decision_id),
        None,
    )
    if row is None:
        return {"path": rel, "decision_id": decision_id, "present": False,
                "still_verified": None}
    return {
        "path": rel,
        "decision_id": decision_id,
        "present": True,
        "still_verified": row.get("counter_evidence_verified") is True,
        "defects": ces.frozen_content_defects(
            str(row.get("counter_evidence") or ""), row
        ),
    }


def multiset_superset_per_role(frozen: dict, post: dict) -> dict:
    """Per-role ``post >= frozen``.  Equal totals with a role deficit FAILS.

    This is the relation the evaluation precondition gate applies.  It is
    stated here in product-owned code so the deficit is machine-detectable
    from the product side and cannot silently re-open.
    """
    roles = sorted(set(frozen["role_counts"]) | set(post["role_counts"]))
    per_role = []
    deficits = []
    for role in roles:
        need = int(frozen["role_counts"].get(role, 0))
        have = int(post["role_counts"].get(role, 0))
        ok = have >= need
        entry = {
            "role": role,
            "frozen_required": need,
            "post_repair_present": have,
            "deficit": max(0, need - have),
            "satisfied": ok,
        }
        per_role.append(entry)
        if not ok:
            deficits.append(entry)
    # A role present only in the post-repair population (e.g. the other
    # flagship queries) never creates a deficit; it is reported for context.
    extra = [r for r in roles
             if int(frozen["role_counts"].get(r, 0)) == 0
             and int(post["role_counts"].get(r, 0)) > 0]
    return {
        "relation": "multiset_superset_per_role",
        "per_role": per_role,
        "deficits": deficits,
        "extra_post_repair_roles": extra,
        "satisfied": not deficits,
        "note": (
            "Never a matched-cardinality or overall-total comparison: equal "
            "totals across roles can hide a role deficit."
        ),
    }


def run(run_id: str | None = None, direction_version: int | None = None) -> dict:
    frozen = frozen_family()
    post = post_repair_population()
    superset = multiset_superset_per_role(frozen, post)
    defects = defect_histogram(post)
    sound = confirmed_sound_row()
    hist = defects["histogram"]

    zero_d2_d3_d4 = (
        hist["D2_letterhead_zone"] == 0
        and hist["D3_markup_residue"] == 0
        and hist["D4_language_marker_mismatch"] == 0
    )
    success = bool(
        frozen["all_present_and_pinned"]
        and superset["satisfied"]
        and zero_d2_d3_d4
        and sound.get("still_verified") is True
    )

    return {
        "schema": SCHEMA,
        "run_id": run_id,
        "direction_version": direction_version,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "claim_ceiling": CLAIM_CEILING,
        "frozen_family": frozen,
        "post_repair_population": {
            "n_bundles": post["n_bundles"],
            "role_counts": post["role_counts"],
            "paths": post["paths"],
        },
        "multiset_superset_per_role": superset,
        "defect_histogram_post_repair": defects,
        "confirmed_sound_row": sound,
        "ordered_work_2_family_rule": {
            "frozen_family_intact": frozen["all_present_and_pinned"],
            "multiset_superset_per_role": superset["satisfied"],
            "defect_histogram_zero_D2_D3_D4": zero_d2_d3_d4,
            "confirmed_sound_row_still_verified": sound.get("still_verified") is True,
            "met": success,
        },
        # Named explicitly so a reader never confuses this with the frozen
        # evaluation precondition gate, whose verdict is evaluation's to give.
        "not_an_evaluation_gate": (
            "This is the product's own coverage instrument. The evaluation "
            "precondition gate (P1/P2/P3) and every frozen bar remain "
            "Core Evaluation's instruments and verdicts."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--direction-version", type=int, default=None)
    ap.add_argument("--out", default=None, help="output json path")
    ap.add_argument("--json", action="store_true", help="print record and exit")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    rec = run(run_id=args.run_id, direction_version=args.direction_version)
    if args.json:
        print(json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True))
        return 0

    out = args.out
    if not out:
        rid = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = str(ROOT / "results" / "product" / "family_coverage"
                  / f"CYCLE_{rid}.json")
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    try:
        shown = out_path.relative_to(ROOT)
    except ValueError:
        shown = out_path

    rule = rec["ordered_work_2_family_rule"]
    sup = rec["multiset_superset_per_role"]
    hist = rec["defect_histogram_post_repair"]["histogram"]
    if not args.quiet:
        print(f"family coverage -> {shown}")
        print(f"  frozen family: {rec['frozen_family']['n_present']}/"
              f"{rec['frozen_family']['n_members']} members re-hashed "
              f"({rec['frozen_family']['all_present_and_pinned']})")
        for entry in sup["per_role"]:
            flag = "ok" if entry["satisfied"] else "DEFICIT"
            print(f"  {entry['role']}: {entry['post_repair_present']} present "
                  f"/ {entry['frozen_required']} required [{flag}]")
        print(f"  post-repair bundles: "
              f"{rec['post_repair_population']['n_bundles']}")
        print(f"  verified+defective rows: "
              f"{len(rec['defect_histogram_post_repair']['verified_defective_rows'])} "
              f"(D2={hist['D2_letterhead_zone']} "
              f"D3={hist['D3_markup_residue']} "
              f"D4={hist['D4_language_marker_mismatch']})")
        print(f"  multiset superset per role: {sup['satisfied']}")
        print(f"  ordered-work (2) family rule met: {rule['met']}")
    return 0 if rule["met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
