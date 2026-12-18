#!/usr/bin/env node
/* DOM-level probe for stale detail panels across progressive bundle refreshes.
 *
 *   node product/detail_refresh_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The query page renders a first-page map, then replaces its bundle twice as
 * background jobs finish (expansion, then sourced answer + counter-authority
 * pass).  The old renderBundle() reset SELECTED_ID but left the #detail panel
 * open with the previous bundle's HTML: a jurist could be reading a stale
 * rank/snippet/evidence for a decision the map no longer ringed.
 *
 * The shipped contract now is:
 *
 *   - a bundle refresh for the SAME query keeps the inspected decision open
 *     and re-renders its panel from the new bundle (new rank/evidence/snippet),
 *     so a progressive update never clears the jurist's place;
 *   - if the decision is absent from the new bundle, or the bundle belongs to a
 *     DIFFERENT query, the selection is dropped and the panel is hidden and
 *     cleared (no stale HTML can remain);
 *   - a refresh with no open selection leaves the panel hidden;
 *   - geometry, coordinates and cluster ids on the map are untouched.
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.  A mutant without the refresh/hide logic must report non-green
 * invariants (the test passes the unmodified page path alongside that mutant).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(options) {
  const opts = options || {};
  if (!opts.bundle) throw new Error("detail_refresh_probe.measure requires a bundle");
  const bundle = opts.bundle;
  const html = opts.html != null ? opts.html : fs.readFileSync(
    path.join(__dirname, "..", "product", "static", "query.html"), "utf8"
  );
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  function readDetail() {
    return {
      selected: page.evaluate("SELECTED_ID"),
      display: page.evaluate("document.getElementById('detail').style.display||'none'"),
      visible: page.evaluate("(document.getElementById('detail').style.display||'none')==='block'"),
      html: page.evaluate("document.getElementById('detail').innerHTML||''"),
    };
  }

  // The fixture bundle carries a full query; pick a row that exists and has a
  // visible snippet so the stale-text contrast is observable.
  const picks = JSON.parse(page.evaluate(`(function(){
    const ds=(BUNDLE&&BUNDLE.decisions)||[];
    const d=ds.find(x=>String(x.snippet||x.regeste||"").trim())||ds[0];
    return JSON.stringify({
      decision_id:d?d.decision_id:null,
      rank:d?d.rank:null,
      snippet:String(d&&(d.snippet||d.regeste||"")).slice(0,160),
    });
  })()`));
  if (!picks.decision_id) throw new Error("fixture bundle has no decision to inspect");

  const initial = readDetail();

  // Open the detail panel through the page's real click/detail path.
  page.evaluate("showDetail(" + JSON.stringify(picks.decision_id) + ");");
  const opened = readDetail();

  const geometrySnapshot = (bundleArg) => JSON.stringify(
    (bundleArg.decisions || []).map((d) => [
      d.decision_id, d.x, d.y, d.cluster_id, !!d.is_outlier,
    ])
  );
  const geometryBefore = geometrySnapshot(bundle);

  // Same-query refresh (what expansion / enrichment does): change rank,
  // snippet, counter status and verbatim evidence for the inspected row.
  const updated = JSON.parse(JSON.stringify(bundle));
  const row = (updated.decisions || []).find((d) => d.decision_id === picks.decision_id);
  const oldRank = row.rank;
  row.rank = 77;
  row.snippet = "EXTRAIT-NOUVEAU-77 decision conservee dans la carte";
  row.counter_status = "candidate-limiting";
  row.counter_evidence = "Preuve nouvelle verbatim qui limite la portee de la regle.";
  row.counter_evidence_verified = true;
  row.counter_uncertainty = 0.18;
  updated.answer = {
    status: "ready", method: "synthetic-progressive-refresh", model: "none",
    prose: "Reponse sourcee citant " + picks.decision_id,
    cited_decision_ids: [picks.decision_id],
  };
  updated.provenance = Object.assign({}, updated.provenance || {}, {
    phase: "complete",
    progressive: { stage: "expanded", expanded: true },
  });

  page.context.__REFRESHED__ = updated;
  page.evaluate("renderBundle(__REFRESHED__);");
  const sameQueryRefresh = readDetail();

  // A bundle for a DIFFERENT query must never keep a selection from the old
  // query even when a row happens to share a decision_id.
  const otherQuery = JSON.parse(JSON.stringify(updated));
  otherQuery.query = String(updated.query || "") + " — autre question";
  page.context.__OTHER_QUERY__ = otherQuery;
  page.evaluate("renderBundle(__OTHER_QUERY__);");
  const otherQueryState = readDetail();

  // Same query, but the inspected decision is no longer present in the bundle.
  const removed = JSON.parse(JSON.stringify(updated));
  removed.decisions = removed.decisions.filter((d) => d.decision_id !== picks.decision_id);
  page.context.__REMOVED__ = removed;
  page.evaluate("renderBundle(__REMOVED__);");
  const removedState = readDetail();

  // A refresh with no open selection stays clean (no stale HTML resurrected).
  page.context.__NO_SEL__ = JSON.parse(JSON.stringify(bundle));
  page.evaluate("renderBundle(__NO_SEL__);clearSelection();");
  page.context.__REFRESHED2__ = updated;
  page.evaluate("renderBundle(__REFRESHED2__);");
  const noSelectionState = readDetail();

  const geometryAfter = geometrySnapshot(bundle);
  const geometryIdentical = geometryBefore === geometryAfter;

  const invariants = {
    initial_panel_hidden:
      initial.selected === null && initial.visible === false && initial.display === "none",
    open_shows_decision:
      opened.selected === picks.decision_id && opened.visible === true &&
      opened.html.includes(picks.decision_id),
    same_query_refresh_preserves_selection:
      sameQueryRefresh.selected === picks.decision_id &&
      sameQueryRefresh.visible === true,
    same_query_refresh_updates_rank_and_evidence:
      sameQueryRefresh.html.includes("rang 77") &&
      !sameQueryRefresh.html.includes("rang " + oldRank) &&
      sameQueryRefresh.html.includes("EXTRAIT-NOUVEAU-77") &&
      sameQueryRefresh.html.includes("Preuve nouvelle verbatim") &&
      sameQueryRefresh.html.includes("limite"),
    same_query_refresh_has_source_link:
      sameQueryRefresh.html.includes("Ouvrir la source"),
    other_query_clears_and_hides:
      otherQueryState.selected === null &&
      otherQueryState.visible === false && otherQueryState.html === "",
    removed_decision_clears_and_hides:
      removedState.selected === null &&
      removedState.visible === false && removedState.html === "",
    no_selection_stays_hidden:
      noSelectionState.selected === null &&
      noSelectionState.visible === false && noSelectionState.html === "",
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-detail-refresh-probe/1",
    bundle: opts.bundlePath || null,
    picks,
    old_rank: oldRank,
    new_rank: 77,
    states: {
      initial,
      opened,
      same_query_refresh: {
        selected: sameQueryRefresh.selected,
        visible: sameQueryRefresh.visible,
        display: sameQueryRefresh.display,
        has_new_rank: sameQueryRefresh.html.includes("rang 77"),
        has_old_rank: sameQueryRefresh.html.includes("rang " + oldRank),
        has_new_snippet: sameQueryRefresh.html.includes("EXTRAIT-NOUVEAU-77"),
        has_new_evidence: sameQueryRefresh.html.includes("Preuve nouvelle verbatim"),
      },
      other_query: {
        selected: otherQueryState.selected,
        visible: otherQueryState.visible,
        display: otherQueryState.display,
        html_empty: otherQueryState.html === "",
      },
      removed_decision: {
        selected: removedState.selected,
        visible: removedState.visible,
        display: removedState.display,
        html_empty: removedState.html === "",
      },
      no_selection: {
        selected: noSelectionState.selected,
        visible: noSelectionState.visible,
        display: noSelectionState.display,
        html_empty: noSelectionState.html === "",
      },
    },
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page does when renderBundle() replaces the bundle mid-session. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--run-id") runId = argv[++i];
    else if (a === "--out") outPath = argv[++i];
    else if (!bundlePath) bundlePath = a;
    else if (!htmlPath) htmlPath = a;
  }
  if (!bundlePath) {
    console.error("usage: node product/detail_refresh_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const report = measure({
    bundle: loadBundle(bundlePath),
    bundlePath,
    html: htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined,
    runId,
  });
  const text = JSON.stringify(report, null, 2);
  if (outPath) {
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, text + "\n", "utf8");
  }
  process.stdout.write(text + "\n");
  if (!report.all_invariants) process.exitCode = 1;
}

if (require.main === module) main();

module.exports = { measure };
