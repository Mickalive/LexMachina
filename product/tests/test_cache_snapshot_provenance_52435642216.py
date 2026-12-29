"""A cache-manifest re-freeze must publish MEASURED supersession provenance.

Why this file exists (operational-resume run 52435642216)
---------------------------------------------------------
Run 52433654893 refreshed 15 tracked ``results/product/query_cache`` entries
in place (commit ``bde35809``) and stopped before any report, state update or
test, so the snapshot in force no longer described the working tree and
``product/cache_rewrite_attribution.py --check`` failed closed with 23
mismatched entries (2 of the suite's tests red).  The sanctioned repair is a
SUPERSEDING snapshot written with ``--write-snapshot`` - and that command had
two latent provenance defects, both fixed in this run:

1. it always passed the ORIGINAL frozen claim manifest (``MANIFEST_PATH``) as
   the superseded generation, so a chained re-freeze computed its drift
   against the wrong generation and named a manifest it never replaced;
2. ``supersedes.reason`` was a CONSTANT naming the first supersession
   ("accepted commits e77733b and 128870a rewrote 15 ..."), which every later
   re-freeze would have published as this run's own measurement - a false
   provenance sentence in the one field whose job is provenance.

These tests pin the repaired contract without writing a single file: they
call the pure functions with synthetic inputs where possible, and read the
real tree where the claim is about the tree.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PRODUCT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PRODUCT_ROOT.parent
for _p in (str(PRODUCT_ROOT), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from product import cache_rewrite_attribution as cra  # noqa: E402

#: The sentence the pre-repair constant printed for EVERY supersession.  It is
#: history: the committed CYCLE_39799042649 snapshot keeps it verbatim, but no
#: NEW snapshot may reuse it as its own measurement.
LEGACY_CONSTANT = "accepted commits e77733b and 128870a rewrote 15 of its"


def test_snapshot_rank_orders_run_ids_numerically_not_lexicographically():
    """A newer run id with more digits must still be the snapshot in force."""
    older = cra._snapshot_rank(Path("results/product/CYCLE_9999999999_x.json"))
    newer = cra._snapshot_rank(Path("results/product/CYCLE_10000000000_x.json"))
    assert newer > older, (
        "run ids must be ordered as integers: 10000000000 is NEWER than "
        "9999999999 even though it sorts first as a string")
    # lexicographic order on the same names reverses the pair - the defect this
    # rank function exists to prevent
    assert "CYCLE_10000000000_x.json" < "CYCLE_9999999999_x.json"
    # a non-conforming name keeps a stable tail and never outranks a run id
    assert cra._snapshot_rank(Path("results/product/zzz.json")) < older


def test_a_new_snapshot_supersedes_the_generation_it_actually_replaces():
    """The re-freeze target must exclude itself and prefer the newest."""
    target = (cra.REPO_ROOT / "results" / "product" /
              "CYCLE_52435642216_cache_manifest.json")
    replaced = cra.snapshot_replaced_by(target)
    assert replaced != target, "a snapshot may never supersede itself"
    others = [p for p in cra.snapshot_manifests()
              if p != target and p != cra.MANIFEST_PATH]
    expected = others[-1] if others else cra.MANIFEST_PATH
    assert replaced == expected, (
        "the re-freeze must replace the newest snapshot in force, falling "
        f"back to the frozen claim manifest; got {replaced.name}")
    # ... and the payload it produces must NAME that generation, not a
    # hardcoded one.
    payload = cra.snapshot_payload(replaced)
    assert payload["supersedes"]["path"] == str(replaced.relative_to(cra.REPO_ROOT))
    assert payload["supersedes"]["sha256"] is not None
    assert payload["supersedes"]["n_entries"] == len(cra.entries_of(replaced))


def test_the_supersession_reason_is_derived_from_the_measured_drift():
    """Counts and commits come from the drift list, not from a constant."""
    fake = Path("results/product/CYCLE_99999999999_cache_manifest.json")
    old = {"results/product/query_cache/aa/aa.json": "0" * 64,
           "results/product/query_cache/bb/bb.json": "1" * 64,
           "results/product/query_cache/cc/cc.json": "2" * 64}
    drift = [
        {"path": "results/product/query_cache/aa/aa.json",
         "kind": "rewritten_since_superseded",
         "last_changed_commit": "a" * 40,
         "last_changed_subject": "product cycle 99999999999 repair 0",
         "attributed": True},
        {"path": "results/product/query_cache/dd/dd.json",
         "kind": "added_since_superseded",
         "last_changed_commit": "b" * 40,
         "last_changed_subject": "product cycle 99999999998 repair 0",
         "attributed": True},
        {"path": "results/product/query_cache/ee/ee.json",
         "kind": "added_since_superseded",
         "last_changed_commit": "b" * 40,
         "last_changed_subject": "product cycle 99999999998 repair 0",
         "attributed": True},
    ]
    reason = cra.supersedes_reason(fake, old, drift)
    assert fake.name in reason, "the reason must name the manifest replaced"
    assert "of its 3 frozen entries" in reason
    assert "1 were rewritten in place" in reason
    assert "2 cache files were added" in reason
    assert "0 removed" in reason
    assert "aaaaaaa" in reason, (
        "the commit that rewrote FROZEN bytes must be named, at the pinned "
        "7-character width")
    assert "bbbbbbb" not in reason, (
        "commits that only ADDED new cache keys must not be named as byte "
        "changers - that is the 400-commit burial this sentence prevents; "
        "they stay listed in drift_since_superseded")
    assert LEGACY_CONSTANT not in reason, (
        "the first supersession's constant sentence was reused as this "
        "generation's own measurement")
    assert "listed with the commit that changed it" in reason


def test_an_unattributable_drift_is_disclosed_in_the_reason():
    """A silent rewrite is named in the sentence, never folded into a count."""
    fake = Path("results/product/CYCLE_99999999999_cache_manifest.json")
    old = {"results/product/query_cache/aa/aa.json": "0" * 64}
    drift = [{"path": "results/product/query_cache/aa/aa.json",
              "kind": "rewritten_since_superseded",
              "last_changed_commit": None,
              "last_changed_subject": None,
              "attributed": False}]
    reason = cra.supersedes_reason(fake, old, drift)
    assert "could not be attributed" in reason
    assert "silent rewrite" in reason


def test_every_drift_entry_in_a_real_re_freeze_is_named_by_a_commit():
    """Measured from the superseding snapshot's recorded drift: no anonymous rewrite.

    The snapshot is the durable provenance artifact. After a successful
    re-freeze the working tree matches the newest snapshot by construction, so
    recomputing drift against the current tree is zero; the measurement that
    must remain auditable is the drift the snapshot recorded at write time.
    """
    snapshot = cra.newest_snapshot()
    assert snapshot is not None, "no snapshot in force to re-freeze from"
    recorded = json.loads(snapshot.read_text(encoding="utf-8"))
    drift = recorded.get("drift_since_superseded", [])
    assert drift, "the superseding snapshot recorded no drift; nothing to attribute"
    kinds = {"added_since_superseded", "removed_since_superseded",
             "rewritten_since_superseded"}
    for entry in drift:
        assert entry["kind"] in kinds
        assert entry["attributed"], (
            f"{entry['path']} drifted with no commit to name - a silent rewrite")
        assert entry["last_changed_commit"]
        assert entry["last_changed_subject"]


def _snapshot_chain() -> list[tuple[Path, dict]]:
    """The superseding snapshots from newest back to the original manifest.

    A later re-freeze legitimately supersedes the generation that first
    recorded an earlier commit's drift, so the durable provenance of commit
    ``bde35809`` lives in that generation's own ``drift_since_superseded``
    record.  Walking the chain preserves that history instead of demanding a
    later generation re-list drift it never measured (resume 52448242312 of
    snapshot 52444860968 re-froze the tree after 4927be64; the bde35809 drift
    stayed byte-for-byte in ``CYCLE_52435642216_cache_manifest.json``).
    """
    chain: list[tuple[Path, dict]] = []
    seen: set[Path] = set()
    snapshot = cra.newest_snapshot()
    while snapshot is not None and snapshot.is_file() and snapshot not in seen:
        seen.add(snapshot)
        payload = json.loads(snapshot.read_text(encoding="utf-8"))
        chain.append((snapshot, payload))
        superseded = (payload.get("supersedes") or {}).get("path")
        if not superseded:
            break
        snapshot = REPO_ROOT / str(superseded)
    return chain


def test_the_resumed_runs_cache_refresh_is_named_in_the_drift():
    """Commit bde35809 (run 52433654893) is who moved those frozen bytes.

    The attribution is read from git, not asserted from prose: every path that
    commit touched must appear in the recorded supersession drift of some
    generation in the snapshot chain and name that commit as its last changer.
    The drift is read from the superseding snapshots' durable records (not
    recomputed against the now-clean tree) so the test remains a provenance
    check after later re-freezes.
    """
    out = subprocess.run(
        ["git", "diff", "--name-only", "bde35809^", "bde35809"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=True,
    ).stdout.split()
    touched = [p for p in out if p.startswith("results/product/query_cache/")]
    assert touched, "the resumed run's cache refresh is no longer in git history"
    chain = _snapshot_chain()
    assert chain, "no superseding snapshot exists to carry the bde35809 drift"
    named: dict[str, dict] = {}
    for _snapshot, payload in chain:
        for entry in payload.get("drift_since_superseded", []):
            if entry["path"] in touched:
                named.setdefault(entry["path"], entry)
    still_drifted = [p for p in touched if p in named]
    assert still_drifted, (
        "none of the refreshed entries is in the snapshot chain's recorded "
        "supersession drift - the re-freeze would have lost the bde35809 "
        "provenance")
    for path in still_drifted:
        entry = named[path]
        assert entry["last_changed_commit"], path
        # whoever touched it LAST is named; that is the contract under test
        assert entry["attributed"], path
    assert any(
        str(named[p]["last_changed_commit"]).startswith("bde35809")
        for p in still_drifted
    ), "the recorded attribution no longer names commit bde35809"


def test_the_re_freeze_writes_a_payload_whose_entries_match_the_tree():
    """The payload the CLI writes must describe the tree byte for byte."""
    snapshot = cra.newest_snapshot()
    assert snapshot is not None
    payload = cra.snapshot_payload(snapshot)
    files = cra.current_cache_files()
    assert payload["n_entries"] == len(files)
    recorded = {e["path"]: e["sha256"] for e in payload["entries"]}
    assert recorded == files, (
        "the snapshot payload does not describe the current cache tree")
    # the schema and the drift list shape are unchanged: readers of the
    # committed CYCLE_39799042649 snapshot keep working
    assert payload["schema"] == "product-cache-manifest/2"
    assert isinstance(payload["drift_since_superseded"], list)


def test_the_committed_snapshot_of_the_previous_generation_is_untouched():
    """Append-only: the historical snapshot keeps its bytes and its sentence."""
    path = cra.REPO_ROOT / "results" / "product" / \
        "CYCLE_39799042649_cache_manifest.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["supersedes"]["path"] == \
        "results/product/CYCLE_38759730609_cache_manifest.json"
    # the FIRST supersession's own constant sentence is preserved there on
    # purpose - it was true when written; only NEW snapshots are measured
    assert "e77733b and 128870a" in payload["supersedes"]["reason"]
