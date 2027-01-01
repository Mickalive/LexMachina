"""Disclosed quote clipping on every bounded verbatim-evidence site (run 53078438680, FAST-MVP).

LexMachina's counter-authority and adversarial-discovery panels exist so a jurist
can audit a VERBATIM excerpt from a retrieved decision.  Before this delta the
shipped page hard-sliced five quote sites with no notice:

* counter-list evidence at 260 chars (`renderCounters`);
* adversarial-list snippet at 240 chars (`renderAdversarial`);
* hover-tooltip evidence/snippet at 200 chars (`tooltipHtml`);
* hover-tooltip cluster label at 60 chars (no ellipsis);
* detail-panel counter-surface evidence at 300 chars (`showDetail`).

A cut quote can drop the proviso ("sauf", "toutefois", "sous réserve") that
changes the holding, so a silent slice is an audit-integrity defect: the jurist
cannot tell a full passage from a truncated one.  The shipped page now clips
every bounded quote through one pure helper ``clipQuote`` and publishes the
local total whenever it cut; a quote within bound is never marked as cut, and
the decision detail panel still carries the full counter evidence with no
misleading bound note.

Raw bundle rows, clusters, relations and geometry are never mutated.  Tests
execute the REAL shipped page through ``product/quote_truncation_probe.js``
(dom_shim) on a synthetic bundle, the fixture bundle, the committed four-question
offline slice family and the committed artifact, plus five discrimination
controls.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = ROOT / "product"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NODE = shutil.which("node")
PROBE = PRODUCT / "quote_truncation_probe.js"
PAGE = PRODUCT / "static" / "query.html"
VERIFY = PRODUCT / "verify_query_page.js"
BUNDLE = ROOT / "results" / "product" / "CYCLE_fixture_bundle.json"
SLICE_DIR = ROOT / "results" / "product" / "offline_slice"
FAMILY = [
    "40247189361-rent-default/rent-default.bundle.json",
    "40247189361-petty-theft-dismissal/petty-theft-dismissal.bundle.json",
    "40247189361-corporate-criminal-liability/corporate-criminal-liability.bundle.json",
    "40247189361-business-judgment-rule/business-judgment-rule.bundle.json",
]
ARTIFACT = ROOT / "results" / "product" / "quote_truncation" / "CYCLE_53078438680.json"

pytestmark = pytest.mark.skipif(
    NODE is None or not PROBE.is_file(),
    reason="node runtime or product/quote_truncation_probe.js unavailable",
)

# Exact shipped-page tokens the discrimination controls mutate.
COUNTER_NOTE = (
    "+(clip.clipped?'<div class=\"muted\">… extrait limité à '"
    "+COUNTER_EVIDENCE_CHARS+' caractères sur '+clip.total+'.</div>':\"\")"
)
ADV_NOTE = (
    "+(advClip.clipped?'<div class=\"muted\">… extrait limité à '"
    "+ADV_SNIPPET_CHARS+' caractères sur '+advClip.total+'.</div>':\"\")"
)
TOOLTIP_NOTE = (
    "+(evClip.clipped?'<div class=\"muted\">… extrait limité à '"
    "+TOOLTIP_EVIDENCE_CHARS+' caractères sur '+evClip.total+'</div>':\"\")"
)
SURFACE_NOTE = (
    "+(surfEv.clipped?'<span class=\"muted\">… extrait limité à '"
    "+SURFACE_EVIDENCE_CHARS+' caractères sur '+surfEv.total+'</span> ':'')+"
)
LABEL_ELLIPSIS = (
    "marks.push('<span class=\"pill\">'+esc(lbl.length>TOOLTIP_LABEL_CHARS"
    "?lbl.slice(0,TOOLTIP_LABEL_CHARS)+'…':lbl)+'</span>')"
)
LABEL_SILENT = (
    "marks.push('<span class=\"pill\">'+esc(lbl.slice(0,TOOLTIP_LABEL_CHARS))"
    "+'</span>')"
)


def _probe(bundle_path: Path | None = None, html_path: Path | None = None,
           *, expect_ok: bool = True) -> dict:
    cmd = [NODE, str(PROBE)]
    if bundle_path is not None:
        cmd.append(str(bundle_path))
    if html_path is not None:
        cmd.append(str(html_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT), timeout=180)
    if expect_ok:
        assert proc.returncode == 0, proc.stdout + proc.stderr
    else:
        assert proc.returncode in (0, 1), proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def test_synthetic_bundle_all_quote_truncation_invariants_hold():
    report = _probe()
    assert report["probe"] == "quote_truncation_probe/1"
    assert report["n_decisions"] == 6
    assert all(report["invariants"].values()), report["failed_invariants"]
    s = report["states"]["synthetic"]
    assert s["counter_long_disclosure_count"] == 1
    assert s["adversarial_long_disclosure_count"] == 1
    assert s["counter_long_tail_hidden_in_list"] is True
    assert s["detail_surface_tail_hidden"] is True
    assert s["detail_counter_evidence_full"] is True
    assert s["bundle_rows_identical"] is True
    assert s["geometry_identical"] is True


def test_fixture_bundle_quote_sites_are_disclosed():
    report = _probe(BUNDLE)
    assert all(report["invariants"].values()), report["failed_invariants"]
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["n_counters_shown"] == 1
    assert real["surface_over_bound_total"] >= 1
    assert real["surface_over_bound_disclosed"] == real["surface_over_bound_total"]
    assert real["long_cluster_labels"] >= 1


@pytest.mark.parametrize("rel", FAMILY)
def test_offline_slice_family_quote_sites_are_disclosed(rel):
    path = SLICE_DIR / rel
    if not path.is_file():
        pytest.skip(f"offline slice fixture absent: {rel}")
    report = _probe(path)
    assert all(report["invariants"].values()), (
        rel, report["failed_invariants"], report["states"]["real"]["failures"])
    real = report["states"]["real"]
    assert real["failures"] == []
    assert real["counters_over_bound_disclosed"] == real["counters_over_bound_total"]
    assert real["surface_over_bound_disclosed"] == real["surface_over_bound_total"]


def test_committed_artifact_reproduces_the_probe_invariants():
    assert ARTIFACT.is_file(), f"missing committed artifact: {ARTIFACT}"
    record = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    fresh = _probe(BUNDLE)
    assert record["probe"] == fresh["probe"] == "quote_truncation_probe/1"
    assert record["invariants"] == fresh["invariants"]
    assert record["states"] == fresh["states"]
    assert record["n_decisions"] == fresh["n_decisions"]
    assert record["n_clusters"] == fresh["n_clusters"]
    assert record["failed_invariants"] == fresh["failed_invariants"] == []


def test_page_contract_carries_the_quote_truncation_assertions():
    proc = subprocess.run(
        [NODE, str(VERIFY), str(BUNDLE)], capture_output=True, text=True,
        cwd=str(ROOT), timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "counter list discloses its 260-char bound" in proc.stdout
    assert "detail surface evidence discloses its 300-char bound" in proc.stdout
    match = re.search(r"PASS (\d+) assertions", proc.stdout)
    assert match and int(match.group(1)) >= 115, proc.stdout


def _mutant(tmp_path: Path, old: str, new: str, name: str) -> Path:
    html = PAGE.read_text(encoding="utf-8")
    assert html.count(old) == 1, f"expected one mutation anchor for {name}"
    path = tmp_path / name
    path.write_text(html.replace(old, new, 1), encoding="utf-8")
    return path


def test_discrimination_control_silent_counter_bound_is_detected(tmp_path):
    mutant = _mutant(tmp_path, COUNTER_NOTE, '+""', "silent_counter_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["counter_evidence_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["counter_long_disclosure_count"] == 0


def test_discrimination_control_silent_adversarial_bound_is_detected(tmp_path):
    mutant = _mutant(tmp_path, ADV_NOTE, '+""', "silent_adv_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["adversarial_snippet_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["adversarial_long_disclosure_count"] == 0


def test_discrimination_control_silent_tooltip_bound_is_detected(tmp_path):
    mutant = _mutant(tmp_path, TOOLTIP_NOTE, '+""', "silent_tooltip_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["tooltip_counter_truncation_disclosed"] is False
    assert broken["invariants"]["tooltip_snippet_truncation_disclosed"] is False


def test_discrimination_control_silent_surface_bound_is_detected(tmp_path):
    mutant = _mutant(tmp_path, SURFACE_NOTE, '+""+', "silent_surface_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["detail_surface_truncation_disclosed"] is False
    assert broken["states"]["synthetic"]["detail_surface_disclosure"] is False


def test_discrimination_control_missing_label_ellipsis_is_detected(tmp_path):
    mutant = _mutant(tmp_path, LABEL_ELLIPSIS, LABEL_SILENT, "silent_label_query.html")
    broken = _probe(html_path=mutant, expect_ok=False)
    assert broken["invariants"]["tooltip_cluster_label_ellipsis"] is False
    assert broken["states"]["synthetic"]["tooltip_label_ellipsis"] is False
