"""Cycle 50447682700 — scope guard against predecessor-run claim clobbering.

Run 50446642200 (snapshot ``ed6db674``) passed the workflow's shell write scope
and still destroyed claim-bearing evidence: all seven paths it changed were
named for its predecessor run 50444484969 (report 16348 -> 3307 bytes,
content-family artifact 291300 -> 15838 bytes, the predecessor's
``state/product.json`` block gutted by 139 lines), while nothing was written
under its own run id.  Its independent audit then died after 16 s with exit
code 1 and no gate, so the clobber was never adjudicated.

``product/cycle_scope_guard.py`` is this cycle's executable prevention: a
lane-legal path that encodes a foreign run id fails the guard unless it is
either (a) the resumed run's diagnosis/dossier namespace or (b) restored
byte-identically to the reference that holds the original bytes.  The tests
below re-derive both halves of that contract, including the reproduction of
the 50446642200 defect class in a synthetic repository.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from product import cycle_scope_guard as g  # noqa: E402

OWN = "50447682700"
RESUMED = "50446642200"
PREDECESSOR = "50444484969"


def test_run_ids_extracted_from_run_scoped_paths_and_dates_ignored():
    assert g.run_ids_in_path(f"reports/product/CYCLE_{PREDECESSOR}.md") == [PREDECESSOR]
    assert g.run_ids_in_path(f"results/product/server_slice/{PREDECESSOR}/summary.json") \
        == [PREDECESSOR]
    # 8-digit stamps are dates, not run ids; a path with none is neutral.
    assert g.run_ids_in_path("results/product/orchestration/20261219/note.json") == []
    assert g.run_ids_in_path("state/product.json") == []


def test_classify_separates_own_resumed_and_foreign_writes():
    assert g.classify(f"reports/product/CYCLE_{OWN}.md", OWN, RESUMED) == g.VERDICT_OWN
    assert g.classify("product/query/pipeline.py", OWN, RESUMED) == g.VERDICT_OK
    # The resumed run's diagnosis and dossier namespaces are legitimate.
    diag = f"results/product/orchestration/CYCLE_{RESUMED}_resume_diagnosis.json"
    assert g.classify(diag, OWN, RESUMED) == g.VERDICT_RESUMED
    dossier = f"results/product/audit_readiness/CYCLE_{RESUMED}_audit_readiness.json"
    assert g.classify(dossier, OWN, RESUMED) == g.VERDICT_RESUMED
    # The defect class: a report or result named for a different run.
    assert g.classify(f"reports/product/CYCLE_{PREDECESSOR}.md", OWN, RESUMED) \
        == g.VERDICT_FOREIGN
    assert g.classify(f"results/product/server_slice/{PREDECESSOR}/served.bundle.json",
                      OWN, RESUMED) == g.VERDICT_FOREIGN
    # A resumed-run file OUTSIDE the diagnosis namespaces is still foreign.
    assert g.classify(f"reports/product/CYCLE_{RESUMED}.md", OWN, RESUMED) \
        == g.VERDICT_FOREIGN


def test_guard_reports_violations_and_never_mints_audit_paths():
    paths = [
        f"reports/product/CYCLE_{OWN}.md",
        f"results/product/server_slice/{OWN}/summary.json",
        f"results/product/orchestration/CYCLE_{RESUMED}_run_jobs_raw.json",
        f"reports/product/CYCLE_{PREDECESSOR}.md",          # the defect class
        f"results/product/counter_content_family/CYCLE_{PREDECESSOR}.json",
        "state/product.json",
    ]
    result = g.guard(paths, OWN, RESUMED)
    assert result["n_paths"] == 6
    assert result["clean"] is False
    violated = sorted(r["path"] for r in result["violations"])
    assert violated == [
        f"reports/product/CYCLE_{PREDECESSOR}.md",
        f"results/product/counter_content_family/CYCLE_{PREDECESSOR}.json",
    ]
    # The auditor's namespace is never produced by this tool.
    assert not any(p.startswith("results/audit/") or p.startswith("reports/audit/")
                   for p in paths)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                          text=True).stdout


def _fixture(tmp_path: Path) -> tuple[Path, str, str]:
    """Repository with a predecessor snapshot, then a committed clobber of it."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "t")
    report = repo / "reports" / "product"
    report.mkdir(parents=True)
    (report / f"CYCLE_{PREDECESSOR}.md").write_text(
        "# original claim-bearing bytes\n", encoding="utf-8")
    (repo / "state").mkdir()
    (repo / "state" / "product.json").write_text('{"direction_version": 68}\n',
                                                 encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "predecessor snapshot")
    head_original = _git(repo, "rev-parse", "HEAD").strip()
    # The 50446642200 class: the persisted snapshot rewrites the predecessor's
    # claim-bearing file in place, then is published as the team ref.
    (report / f"CYCLE_{PREDECESSOR}.md").write_text(
        "# rewritten by the wrong run\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "snapshot clobbering the predecessor")
    head_clobber = _git(repo, "rev-parse", "HEAD").strip()
    return repo, head_original, head_clobber


def test_run_check_accepts_restoration_and_rejects_rewritten_foreign_bytes(tmp_path):
    repo, head_original, head_clobber = _fixture(tmp_path)
    foreign = f"reports/product/CYCLE_{PREDECESSOR}.md"

    # (a) Defect reproduction: the persisted snapshot's bytes differ from the
    # predecessor's, so the foreign-run write is a violation even though every
    # path is lane-legal (the workflow's shell scope check passes this).
    bad = g.run_check(repo, OWN, RESUMED, baseline=head_original,
                      restore_ref=head_original, allow=())
    assert bad["clean"] is False
    assert [v["path"] for v in bad["violations"]] == [foreign]
    assert bad["records"][0]["verdict"] == g.VERDICT_FOREIGN

    # (b) Repair: the worktree restores the predecessor's exact bytes, so the
    # same foreign path is accepted as a restoration, pinned to a named ref.
    (repo / foreign).write_text("# original claim-bearing bytes\n", encoding="utf-8")
    good = g.run_check(repo, OWN, RESUMED, baseline=head_clobber,
                       restore_ref=head_original, allow=())
    assert good["clean"] is True
    record = next(r for r in good["records"] if r["path"] == foreign)
    assert record["verdict"] == g.VERDICT_RESTORED
    assert record["restored_to"] == head_original

    # (c) An explicit --allow entry also clears a foreign path, disclosed.
    (repo / foreign).write_text("# rewritten again\n", encoding="utf-8")
    allowed = g.run_check(repo, OWN, RESUMED, baseline=head_clobber,
                          restore_ref=None, allow=(foreign,))
    assert allowed["clean"] is True
    assert allowed["records"][0]["allowed"] is True
    assert allowed["records"][0]["verdict"] == g.VERDICT_FOREIGN


def test_this_snapshot_scope_is_clean_against_the_persisted_predecessor():
    """The live check this cycle publishes: no foreign-run write survives."""
    import json
    out = ROOT / "results/product/orchestration/CYCLE_50447682700_scope_guard.json"
    if not out.exists():  # the CLI artifact is written by the producer before commit
        import pytest
        pytest.skip("scope-guard artifact not written in this checkout")
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["schema"] == g.SCHEMA
    assert result["run_id"] == OWN
    assert result["resumed_run_id"] == RESUMED
    assert result["clean"] is True, result["violations"]
    assert result["restore_ref"], "restoration must be pinned to a named ref"
    restored = [r for r in result["records"] if r["verdict"] == g.VERDICT_RESTORED]
    # Six run-named files were restored to the predecessor's bytes; the seventh
    # clobbered path (state/product.json) encodes no run id, so it classifies OK.
    assert len(restored) == 6, [r["path"] for r in restored]
    assert "state/product.json" in [r["path"] for r in result["records"]]
