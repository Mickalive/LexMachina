"""Contract tests for the freeze-pin materialiser (run 48946331053).

These exercise the pure helpers and the REPO-LOCAL freeze pins only. They
never touch the accepted product mount, never score a bar and never execute a
benchmark, so they are runnable in a producer image where no mount exists.

No ``tmp_path`` fixture is used on purpose: the lane's producer image has no
pytest, so these must also run under ``evaluation.no_pytest_runner``, which
supports plain zero-parameter test functions only. Temp trees are created with
``tempfile`` inside each test.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from evaluation import pin_materialize as P

REPO = Path(__file__).resolve().parents[2]
FREEZE_REL = "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_FREEZE_V1.json"
HYP_REL = "evaluation/BYPASS_CLAUSE_CORRECTION_40105794124_HYPOTHESIS_V1.json"
PINNED_HEAD = "8b5b08dddeda482961ecfd432a5b5b40675b92ab"


def _freeze() -> dict:
    return json.loads((REPO / FREEZE_REL).read_text(encoding="utf-8"))


def _plan() -> dict:
    return json.loads((REPO /
                       "evaluation/BYPASS_CLAUSE_CORRECTION_EXEC_"
                       "48946331053_V1.json").read_text(encoding="utf-8"))


class _Tmp:
    """Minimal context manager returning a fresh temp directory path."""

    def __enter__(self) -> Path:
        self.path = Path(tempfile.mkdtemp(prefix="lex_pin_test_"))
        return self.path

    def __exit__(self, *exc) -> bool:
        shutil.rmtree(self.path, ignore_errors=True)
        return False


def test_strip_mount_prefix_handles_path_blob_and_head_keys():
    assert (P._strip_mount_prefix("mount:product/query/pipeline.py sha256")
            == "product/query/pipeline.py")
    assert (P._strip_mount_prefix(
        "mount:results/product/offline_slice/20261024T142517Z/"
        "rent-default.bundle.json git blob sha256")
        == "results/product/offline_slice/20261024T142517Z/"
           "rent-default.bundle.json")
    # head keys are dispatched BEFORE stripping inside verify_mount_pins;
    # the stripper itself must not crash on them
    assert (P._strip_mount_prefix("mount:/tmp/lex_accepted/product @ head")
            == "/tmp/lex_accepted/product @ head")


def test_sha256_file_returns_none_for_absent_path():
    with _Tmp() as tmp:
        assert P.sha256_file(tmp / "nope.json") is None
        f = tmp / "a.bin"
        f.write_bytes(b"abc")
        assert (P.sha256_file(f)
                == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


def test_hypothesis_digest_reproduces_against_the_frozen_value():
    rec = P.verify_hypothesis(REPO, _freeze(), HYP_REL)
    assert rec["ok"] is True, rec
    assert rec["actual"] == _freeze()["hypothesis_sha256_at_freeze"]


def test_every_declared_repo_pin_reproduces():
    rec = P.verify_repo_pins(REPO, _freeze())
    assert rec, "freeze declares no repo pins"
    bad = {k: v for k, v in rec.items() if not v["ok"]}
    assert not bad, f"repo pins drifted: {bad}"


def test_pinned_head_is_read_from_the_mount_pin_not_recomputed():
    assert P.pinned_head(_freeze()) == PINNED_HEAD


def test_pinned_head_absent_is_reported_not_invented():
    assert P.pinned_head({"expected_mount_pins_before_execution": {}}) is None
    assert P.pinned_head({}) is None


def test_materialise_refuses_a_destination_without_git():
    with _Tmp() as tmp:
        dest = tmp / "not_a_repo"
        dest.mkdir()
        (dest / "stray.txt").write_text("x", encoding="utf-8")
        rec = P.materialise(REPO, dest, PINNED_HEAD)
        assert rec["ok"] is False
        assert "refusing" in (rec["detail"] or "")


def test_materialise_reports_missing_source_commit():
    with _Tmp() as tmp:
        rec = P.materialise(REPO, tmp / "dest", "0" * 40)
        assert rec["ok"] is False
        assert "does not contain" in (rec["detail"] or "")


def test_strict_family_keys_exclude_the_disclosed_field():
    # newest_server_slice_family is reported, never asserted by cc11
    assert "newest_server_slice_family" not in P.STRICT_FAMILY_KEYS
    assert "newest_offline_slice_family" in P.STRICT_FAMILY_KEYS
    assert "n_server_slice_family_dirs" in P.STRICT_FAMILY_KEYS
    assert "n_offline_slice_family_dirs" in P.STRICT_FAMILY_KEYS


def test_freeze_record_discrepancy_on_newest_server_is_disclosed_not_dropped():
    with _Tmp() as tmp:
        offline = tmp / "results/product/offline_slice"
        server = tmp / "results/product/server_slice"
        offline.mkdir(parents=True)
        server.mkdir(parents=True)
        (offline / "20261024T142517Z").mkdir()
        (server / "20261023T224255Z").mkdir()
        (server / "39202428670").mkdir()
        freeze = {"expected_family_inventory_before_execution": {
            "n_offline_slice_family_dirs": 1,
            "n_server_slice_family_dirs": 2,
            "newest_offline_slice_family": "20261024T142517Z",
            "newest_server_slice_family": "20261023T224255Z",
        }}
        rec = P.family_inventory(tmp, freeze)
        assert rec["strict_ok"] is True
        disc = rec["reported_only_discrepancies"]["newest_server_slice_family"]
        assert disc["expected_in_freeze"] == "20261023T224255Z"
        assert disc["observed_lexicographic_max"] == "39202428670"
        assert disc["newest_timestamp_named"] == "20261023T224255Z"
        assert disc["asserted_by_downstream_claim_check"] is False
        assert "NOT edited" in disc["resolution"]


def test_family_inventory_strict_failure_when_counts_disagree():
    with _Tmp() as tmp:
        server = tmp / "results/product/server_slice"
        offline = tmp / "results/product/offline_slice"
        server.mkdir(parents=True)
        offline.mkdir(parents=True)
        (offline / "20261024T142517Z").mkdir()
        freeze = {"expected_family_inventory_before_execution": {
            "n_offline_slice_family_dirs": 1,
            "n_server_slice_family_dirs": 7,
            "newest_offline_slice_family": "20261024T142517Z",
            "newest_server_slice_family": "20261023T224255Z",
        }}
        rec = P.family_inventory(tmp, freeze)
        assert rec["strict_ok"] is False
        assert rec["strict"]["n_server_slice_family_dirs"]["ok"] is False
        assert rec["strict"]["newest_offline_slice_family"]["ok"] is True


def test_mount_pins_on_an_absent_worktree_do_not_silently_pass():
    with _Tmp() as tmp:
        rec = P.verify_mount_pins(tmp / "absent", _freeze())
        assert rec["head"] is None or rec["head"]["ok"] is False
        for v in rec["paths"].values():
            assert v["ok"] is False
        for v in rec["blobs"].values():
            assert v["ok"] is False


def test_execution_plan_record_is_present_and_references_the_frozen_spec():
    plan = REPO / "evaluation/BYPASS_CLAUSE_CORRECTION_EXEC_48946331053_V1.json"
    assert plan.is_file(), "pre-execution plan of record missing"
    data = _plan()
    assert data["run_id"] == "48946331053"
    assert (data["instrument"]["governed_by"]["freeze"]["sha256"]
            == P.sha256_file(REPO / FREEZE_REL))
    assert (data["instrument"]["governed_by"]["hypothesis"]["sha256"]
            == P.sha256_file(REPO / HYP_REL))
    assert (data["ordered_work_item_2_status"]["state"]
            == "NOT_YET_DISCRIMINATING")


def test_plan_preserves_both_prior_negative_runs():
    data = _plan()
    ids = [r["run_id"] for r in data["prior_executions_preserved"]]
    assert ids == ["40113448025", "40144816305"]
    for r in data["prior_executions_preserved"]:
        assert r["verdict"] == "CORRECTION_NOT_CONFIRMED"
        assert r["exit_code"] == 1


def test_plan_never_claims_a_bar_upgrade_or_falsifier_rerun():
    data = _plan()
    blob = json.dumps(data)
    low = blob.lower()
    assert "not_yet_discriminating" in low
    for phrase in ("does not re-run, re-freeze or upgrade",
                   "no universal-174k rerun",
                   "no falsifier re-execution",
                   "does not touch serve, admission or human-gate state"):
        assert phrase in low, phrase
    for forbidden in ("LABEL_SOUND NOT_MET 5/65",):
        # the frozen bar verdicts may be NAMED as unchanged, never restated as
        # a new measurement of this run
        assert forbidden in blob
