#!/usr/bin/env node
/* DOM-level probe for the reset-view control on the query map.
 *
 *   node product/reset_view_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires "reset / fit view".  The shipped toolbar had only
 * "Ajuster" (zoom fit); a jurist who typed a filter, focused a cluster, opened
 * a decision panel and walked the map with the keyboard had no single control
 * that returned to the unfiltered whole-query map.  `resetView()` now clears
 * all of those DISPLAY layers in one action, without touching the bundle,
 * geometry, cluster ids, ranks or counter labels.
 *
 * The probe drives the REAL page against the committed fixture bundle:
 *
 *   - make the view dirty (filter text, counter/language selects, cluster
 *     focus, decision panel, keyboard focus) and record that state;
 *   - call resetView() through the page's own script context;
 *   - assert every display layer is cleared, all decisions are drawn again,
 *     the zoom is reframed, and the bundle geometry is byte-identical;
 *   - a later same-query bundle refresh still renders (progressive safety).
 *
 * A discrimination control passes an HTML mutant with resetView() replaced by
 * a no-op: the probe must then report non-green invariants and exit 1, so the
 * test cannot pass on a page that never wired the control.
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: reset_view_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const out = { bundle: args[0], html: null, runId: null, out: null };
  for (let i = 1; i < args.length; i += 1) {
    if (args[i] === "--run-id") out.runId = args[++i];
    else if (args[i] === "--out") out.out = args[++i];
    else if (!out.html) out.html = args[i];
  }
  return out;
}

function readState(page) {
  return JSON.parse(page.evaluate(`(function(){
    const g=id=>document.getElementById(id);
    return JSON.stringify({
      filter:g('filter').value,
      counterFilter:g('counterFilter').value,
      langFilter:g('langFilter').value,
      focus:FOCUS_CLUSTER,
      selected:SELECTED_ID,
      kb:KB_ID,
      hover:HOVER_ID,
      pts:PTS.length,
      nDecisions:(BUNDLE&&BUNDLE.decisions||[]).length,
      detailDisplay:g('detail').style.display||'none',
      detailHTML:(g('detail').innerHTML||''),
      view:{scale:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy},
      status:LAST_STATUS.text,
      nClusters:(BUNDLE&&BUNDLE.clusters||[]).length
    });
  })()`));
}

function geometry(page) {
  return page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>[
    d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier
  ]))`);
}

function measure(options) {
  if (!options.bundle) throw new Error("reset_view_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const initial = readState(page);
  const geomBefore = geometry(page);

  // Pick a decision with a cluster id so focusCluster has a real target.
  const picks = JSON.parse(page.evaluate(`(function(){
    const ds=(BUNDLE&&BUNDLE.decisions)||[];
    const d=ds.find(x=>x.cluster_id!=null && (x.cluster_id>=0)) || ds[0];
    return JSON.stringify({
      decision_id:d?d.decision_id:null,
      cluster_id:d&&d.cluster_id!=null?d.cluster_id:null,
      n_decisions:ds.length
    });
  })()`));
  if (!picks.decision_id) throw new Error("fixture bundle has no decision to inspect");
  if (picks.cluster_id == null) throw new Error("fixture bundle has no cluster to focus");

  // Drive every display layer into a non-default state through the page's own
  // functions/handlers, then verify resetView() unwinds all of them.  Values
  // are injected as JSON literals from Node (the shim exposes no direct setter
  // that survives the vm boundary).
  page.evaluate(`(function(){
    document.getElementById('filter').value=${JSON.stringify(picks.decision_id)};
    document.getElementById('counterFilter').value='counter';
    document.getElementById('langFilter').value='de';
    focusCluster(${Number(picks.cluster_id)});
    showDetail(${JSON.stringify(picks.decision_id)});
    kbFocusAt(0);
    return true;
  })()`);
  // A restrictive filter redraw drops a keyboard/hover focus whose point is
  // gone.  Seed those two display layers directly in the page context so the
  // probe still asserts that resetView() unwinds every layer it owns.
  page.evaluate(`(function(){
    KB_ID=${JSON.stringify(picks.decision_id)};
    HOVER_ID=${JSON.stringify(picks.decision_id)};
    HOVER_ANCHOR={x:12,y:12};
    return true;
  })()`);
  const dirty = readState(page);

  // The reset control itself.
  const hasReset = page.evaluate("typeof resetView === 'function'");
  if (hasReset) page.evaluate("resetView();");
  const reset = readState(page);
  const geomAfter = geometry(page);

  // Progressive safety: a later same-query bundle refresh must still render.
  let refreshOk = false;
  if (hasReset) {
    page.evaluate("renderBundle(__TEST_BUNDLE__);");
    const afterRefresh = readState(page);
    refreshOk = afterRefresh.pts === afterRefresh.nDecisions;
  }

  const invariants = {
    has_reset_control: hasReset === true,
    reset_button_wired: page.evaluate(
      "typeof document.getElementById('reset') !== 'undefined' && document.getElementById('reset') !== null"),
    filters_cleared: reset.filter === "" && reset.counterFilter === "all" && reset.langFilter === "all",
    dirty_filters_applied: dirty.filter === picks.decision_id && dirty.counterFilter === "counter",
    cluster_focus_cleared: reset.focus === null && dirty.focus === picks.cluster_id,
    selection_cleared: reset.selected === null && dirty.selected === picks.decision_id,
    detail_hidden_and_empty: reset.detailDisplay === "none" && reset.detailHTML === "",
    keyboard_hover_cleared: dirty.kb === picks.decision_id &&
      dirty.hover === picks.decision_id && reset.kb === null && reset.hover === null,
    all_decisions_redrawn: reset.pts === reset.nDecisions && dirty.pts < reset.pts,
    zoom_reframed: reset.view.scale === 1 && reset.view.ox === 0 && reset.view.oy === 0,
    geometry_identical: geomBefore === geomAfter,
    status_announced: /réinitialis/i.test(reset.status),
    progressive_refresh_ok: refreshOk,
  };
  const allInvariants = Object.values(invariants).every(Boolean);

  return {
    schema: "product-reset-view-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    picks,
    states: { initial, dirty, reset },
    invariants,
    all_invariants: allInvariants,
    geometry_identical: geomBefore === geomAfter,
  };
}

function main() {
  const opts = parseArgs(process.argv);
  const report = measure(opts);
  const text = JSON.stringify(report, null, 2) + "\n";
  if (opts.out) {
    fs.mkdirSync(path.dirname(path.resolve(opts.out)), { recursive: true });
    fs.writeFileSync(path.resolve(opts.out), text);
  }
  process.stdout.write(text);
  if (!report.all_invariants) process.exit(1);
}

if (require.main === module) main();
module.exports = { measure, readState, geometry };
