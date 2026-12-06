#!/usr/bin/env node
/* Canvas-level probe for the query map's cluster-focus interaction.
 *
 *   node product/cluster_focus_probe.js BUNDLE.json [HTML_PATH]   -> JSON on stdout
 *
 * Why this exists
 * ---------------
 * The cluster list used to be inert caption text.  Direction v68's FAST-MVP
 * path treats that as a navigation dead end: a jurist reads "C3 · 26 décisions
 * · …" and cannot act on it.  The shipped page now renders each cluster as a
 * native button that focuses the branch on the SAME map, dimming (never
 * removing) the other points so an unselected counter-authority remains
 * visible as context.
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only
 * the 2D context with canvas_probe.js's recording context, and calls the
 * page's own renderBundle()/focusCluster()/draw().  It reports what was
 * actually painted:
 *
 *   - every point still gets exactly one fill (focus changes alpha, not the
 *     result set, and never deletes a point);
 *   - with cluster C focused, exactly the C rows paint at full alpha and every
 *     other row paints at FOCUS_DIM_ALPHA;
 *   - the cluster card publishes aria-pressed="true" and a clear-focus control
 *     renders;
 *   - toggling the same card clears the focus and restores full alpha;
 *   - the bundle geometry is byte-identical before/after (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const FOCUS_DIM_ALPHA = 0.12;
const EPS = 1e-9;

function fills(ctx) {
  return ctx.ops.filter((op) => op.kind === "fill");
}

function alphaCounts(ctx) {
  let dimmed = 0;
  let full = 0;
  for (const op of fills(ctx)) {
    if (Math.abs(op.globalAlpha - FOCUS_DIM_ALPHA) < EPS) dimmed += 1;
    else full += 1;
  }
  return { dimmed, full };
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("cluster_focus_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");
  const clusterId = page.evaluate(
    "(function(){const cs=(BUNDLE.clusters||[]).slice().sort((a,b)=>Number(b.size)-Number(a.size));const c=cs.find(x=>Number(x.size)>0);return c?Number(c.cluster_id):null})()"
  );

  const before = geometry(page);

  // Baseline: no focus active, every point paints at its normal alpha.
  ctx.reset();
  page.evaluate("draw();");
  const base = alphaCounts(ctx);
  const baseline = {
    fills: fills(ctx).length,
    dimmed: base.dimmed,
    full: base.full,
    focus_active: page.evaluate("focusActive()"),
  };

  if (clusterId == null) {
    // Nothing to focus: a bundle with no clusters is still a valid page state.
    return {
      n_decisions: nDecisions,
      n_clusters: nClusters,
      focus_cluster_id: null,
      skipped: "no non-empty cluster in bundle",
      baseline,
    };
  }

  const members = page.evaluate(
    "(BUNDLE.decisions||[]).filter(d=>Number(d.cluster_id)===" + clusterId + ").length"
  );

  // Focus the cluster through the page's own click handler.
  page.evaluate("focusCluster(" + clusterId + ");");
  ctx.reset();
  page.evaluate("draw();");
  const focused = alphaCounts(ctx);
  const listHtml = page.evaluate("document.getElementById('clusterList').innerHTML");
  const focusState = {
    focus_active: page.evaluate("focusActive()"),
    focus_cluster: page.evaluate("FOCUS_CLUSTER"),
    metalist_aria_true: (listHtml.match(/aria-pressed="true"/g) || []).length,
    metalist_aria_false: (listHtml.match(/aria-pressed="false"/g) || []).length,
    has_clear_control: listHtml.includes('class="clear-focus"'),
    has_selected_marker: listHtml.includes("sélectionné"),
    fills: fills(ctx).length,
    dimmed: focused.dimmed,
    full: focused.full,
    members,
  };

  // Toggle the same card: focus must clear and full alpha return.
  page.evaluate("focusCluster(" + clusterId + ");");
  ctx.reset();
  page.evaluate("draw();");
  const cleared = alphaCounts(ctx);
  const clearedState = {
    focus_active: page.evaluate("focusActive()"),
    focus_cluster: page.evaluate("FOCUS_CLUSTER"),
    fills: fills(ctx).length,
    dimmed: cleared.dimmed,
    full: cleared.full,
  };

  const after = geometry(page);

  return {
    n_decisions: nDecisions,
    n_clusters: nClusters,
    focus_cluster_id: clusterId,
    baseline,
    focused: focusState,
    cleared: clearedState,
    geometry_identical: before === after,
    invariants: {
      focus_dims_exactly_the_other_rows:
        focusState.dimmed === nDecisions - members && focusState.full === members,
      focus_never_deletes_a_point: focusState.fills === nDecisions,
      toggle_clears_focus:
        clearedState.focus_active === false && clearedState.focus_cluster === null,
      toggle_restores_full_alpha: clearedState.dimmed === 0 && clearedState.full === nDecisions,
      one_pressed_card: focusState.metalist_aria_true === 1,
      clear_control_present: focusState.has_clear_control === true,
    },
  };
}

function main(argv) {
  const positional = [];
  let runId = null;
  let out = null;
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === "--run-id") runId = argv[++i];
    else if (argv[i] === "--out") out = argv[++i];
    else positional.push(argv[i]);
  }
  const bundlePath = positional[0];
  if (!bundlePath) {
    console.error("usage: node product/cluster_focus_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-cluster-focus-probe/1";
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(require("path").dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("cluster focus probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure, FOCUS_DIM_ALPHA };
