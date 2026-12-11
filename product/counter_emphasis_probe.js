#!/usr/bin/env node
/* Canvas-level probe for the query map's counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §7 requires counter-authorities to be visually discoverable and §9
 * requires a "toggle / emphasis for counter-authorities".  The shipped page
 * had only the counter FILTER, which hides every non-counter point and so
 * destroys the map structure the jurist came to see.  The emphasis toggle
 * keeps every point on the map: counter rows paint at full intensity, all
 * others at the dim alpha.
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only
 * the 2D context with canvas_probe.js's recording context, drives the page's
 * OWN button wiring (real click listener on #counterEmphasis) and its own
 * renderBundle()/focusCluster()/draw(), and reports what was actually
 * painted:
 *
 *   - baseline: nothing dimmed, every point filled exactly once;
 *   - emphasis on: exactly the isCounter rows stay full, every other row
 *     paints at the dim alpha, AND every point is still filled (nothing is
 *     removed — emphasis is not the filter);
 *   - the toggle publishes aria-pressed="true" and a status line carrying the
 *     evidenced/unevidenced split over the displayed count;
 *   - emphasis composes with cluster focus by intersection (full intensity
 *     only for a counter inside the focused cluster);
 *   - toggling off restores full alpha; a new bundle resets the toggle;
 *   - bundle geometry / ranks / cluster ids are byte-identical throughout
 *     (display state only).
 *
 * Expected counts are computed by evaluating the PAGE's own predicates
 * (isCounter/counterEvidenced/counterEmphasisCounts) on the page's bundle,
 * never by a copy of them in this probe.  It makes no legal-usefulness,
 * retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const DIM_ALPHA = 0.12;
const EPS = 1e-9;

function fills(ctx) {
  return ctx.ops.filter((op) => op.kind === "fill");
}

function alphaCounts(ctx) {
  let dimmed = 0;
  let full = 0;
  for (const op of fills(ctx)) {
    if (Math.abs(op.globalAlpha - DIM_ALPHA) < EPS) dimmed += 1;
    else full += 1;
  }
  return { dimmed, full };
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
  );
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("counter_emphasis_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  const btn = page.registry.get("counterEmphasis");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!btn) throw new Error("query.html exposes no #counterEmphasis button to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  // Expected populations from the PAGE's own predicates over the drawn set.
  const counts = JSON.parse(page.evaluate("JSON.stringify(counterEmphasisCounts())"));
  const counterCluster = page.evaluate(
    "(function(){const c=(BUNDLE.decisions||[]).find(isCounter);return c?Number(c.cluster_id):null})()"
  );
  const inCounterCluster = counterCluster == null ? 0 : page.evaluate(
    "(BUNDLE.decisions||[]).filter(d=>isCounter(d)&&Number(d.cluster_id)===" + counterCluster + ").length"
  );

  const before = geometry(page);
  const drawCounts = () => {
    ctx.reset();
    page.evaluate("draw();");
    const a = alphaCounts(ctx);
    return { fills: fills(ctx).length, dimmed: a.dimmed, full: a.full };
  };
  const pressState = () => ({
    pressed: btn.getAttribute("aria-pressed"),
    active: page.evaluate("counterEmphasisActive()"),
    status_html: page.registry.get("status") ? page.registry.get("status").innerHTML || "" : "",
  });

  // Baseline: emphasis off, nothing dimmed.
  const baseline = Object.assign({}, drawCounts(), pressState());

  // On, via the shipped button's own click wiring.
  btn.dispatchEvent("click", {});
  const on = Object.assign({}, drawCounts(), pressState());

  // Composition: emphasis + focus on the counter's own cluster.
  let composed = null;
  if (counterCluster != null && Number.isFinite(counterCluster)) {
    page.evaluate("focusCluster(" + counterCluster + ");");
    composed = Object.assign({}, drawCounts(), pressState(), {
      focus_cluster: page.evaluate("FOCUS_CLUSTER"),
    });
    page.evaluate("resetClusterFocus();");
  }

  // Off again, via the same button.
  btn.dispatchEvent("click", {});
  const off = Object.assign({}, drawCounts(), pressState());

  // A fresh bundle resets the toggle off.
  btn.dispatchEvent("click", {});
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const fresh = Object.assign({}, drawCounts(), pressState());

  const after = geometry(page);
  const geometryIdentical = before === after;
  const nCounter = counts.counters;

  const invariants = {
    baseline_nothing_dimmed:
      baseline.dimmed === 0 && baseline.full === nDecisions && baseline.pressed === "false",
    emphasis_dims_exactly_the_non_counters:
      on.active === true && on.dimmed === nDecisions - nCounter && on.full === nCounter,
    emphasis_never_removes_a_point:
      on.fills === nDecisions && baseline.fills === nDecisions,
    emphasis_button_publishes_pressed: on.pressed === "true",
    emphasis_discloses_counts:
      on.status_html.includes(String(nCounter)) &&
      on.status_html.includes(String(counts.shown)) &&
      on.status_html.includes("étayée"),
    toggle_off_restores_full_alpha:
      off.active === false && off.pressed === "false" &&
      off.dimmed === 0 && off.full === nDecisions,
    new_bundle_resets_emphasis:
      fresh.active === false && fresh.pressed === "false" && fresh.dimmed === 0,
    geometry_identical: geometryIdentical,
  };
  if (composed != null) {
    invariants.emphasis_composes_with_cluster_focus_by_intersection =
      composed.full === inCounterCluster &&
      composed.dimmed === nDecisions - inCounterCluster &&
      composed.fills === nDecisions;
  }

  return {
    schema: "product-counter-emphasis-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    counts,
    counter_cluster_id: counterCluster,
    baseline,
    on,
    composed,
    off,
    fresh_bundle: fresh,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page paints when the counter-emphasis toggle is driven through its own button wiring on an already-drawn bundle. Emphasis asserts no legal qualification (evidenced/unevidenced counts are published alongside); no retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--run-id") runId = argv[++i];
    else if (a === "--out") outPath = argv[++i];
    else if (!bundlePath) bundlePath = a;
    else if (!htmlPath) htmlPath = a;
  }
  if (!bundlePath) {
    console.error("usage: node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const report = measure({
    bundle: JSON.parse(fs.readFileSync(path.resolve(bundlePath), "utf8")),
    bundlePath,
    html: htmlPath ? fs.readFileSync(path.resolve(htmlPath), "utf8") : undefined,
    runId,
  });
  const text = JSON.stringify(report, null, 2) + "\n";
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, text, "utf8");
  }
  process.stdout.write(text);
  if (!report.all_invariants) process.exitCode = 1;
}

if (require.main === module) main();

module.exports = { measure };
