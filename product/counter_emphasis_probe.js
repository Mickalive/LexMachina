#!/usr/bin/env node
/* Canvas-level probe for the query map's counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §9 requires a "toggle / emphasis for counter-authorities".  The map
 * already had a counter FILTER that removes unmarked rows, but removing them
 * destroys the context the visual map exists to preserve: a jurist must be able
 * to see a contrary line standing out against the ordinary pool without losing
 * the pool.  The shipped page now has a toolbar toggle that dims every point
 * carrying NO counter-relevant mark (qualified counter-authority, independent
 * adversarial discovery, or heuristic contrary surface) and keeps every point
 * on the map (never deletes one).
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only
 * the 2D context with canvas_probe.js's recording context, and drives the
 * page's own renderBundle()/toggleCounterEmphasis()/draw().  It reports what
 * was actually painted:
 *
 *   - baseline (toggle off): every point paints at its normal alpha, zero
 *     points are dimmed, aria-pressed="false";
 *   - toggle on: exactly the marked rows paint at full alpha and every other
 *     row paints at the dim alpha; the button publishes aria-pressed="true";
 *     no point is deleted (fills == n_decisions);
 *   - the page's target set matches an INDEPENDENT oracle computed here from
 *     the raw bundle fields;
 *   - toggling off restores full alpha and aria-pressed="false";
 *   - rendering a new bundle resets the toggle;
 *   - geometry is byte-identical throughout (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const DIM_ALPHA = 0.12;
const EPS = 1e-9;
const NON_COUNTER = ["none", "cited", "supporting-candidate", "context", "unclassified"];

function fills(ctx) { return ctx.ops.filter((op) => op.kind === "fill"); }

function alphaCounts(ctx) {
  let dimmed = 0;
  let full = 0;
  for (const op of fills(ctx)) {
    if (Math.abs(op.globalAlpha - DIM_ALPHA) < EPS) dimmed += 1;
    else full += 1;
  }
  return { dimmed, full };
}

/* Independent oracle: computed from raw bundle fields, NOT from the page. */
function expectedTargetIds(bundle) {
  const isCounter = (d) => !!(d && d.counter_status) && NON_COUNTER.indexOf(d.counter_status) === -1;
  const isAdv = (d) => Array.isArray(d && d.channels)
    && d.channels.some((c) => typeof c === "string" && c.indexOf("adversarial.") === 0);
  const isSurf = (d) => !!(d && d.counter_surface_signal && d.counter_surface_signal.heuristic_status);
  return (bundle.decisions || [])
    .filter((d) => isCounter(d) || isAdv(d) || isSurf(d))
    .map((d) => d.decision_id);
}

function sortedUnique(ids) {
  return Array.from(new Set(ids.map(String))).sort();
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("counter_emphasis_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const decisions = options.bundle.decisions || [];
  const nDecisions = decisions.length;
  const nClusters = (options.bundle.clusters || []).length;
  const expected = sortedUnique(expectedTargetIds(options.bundle));
  const button = page.registry.get("counterEmphasis");
  const before = geometry(page);

  /* --- baseline: toggle off --------------------------------------------- */
  ctx.reset();
  page.evaluate("draw();");
  const baseCounts = alphaCounts(ctx);
  const baseline = {
    fills: fills(ctx).length,
    dimmed: baseCounts.dimmed,
    full: baseCounts.full,
    emphasis_active: page.evaluate("emphasisActive()"),
    aria_pressed: button ? button.getAttribute("aria-pressed") : null,
  };

  if (!expected.length) {
    /* Nothing marked: the toggle must refuse to dim the whole map. */
    page.evaluate("toggleCounterEmphasis();");
    ctx.reset();
    page.evaluate("draw();");
    const zeroCounts = alphaCounts(ctx);
    return {
      n_decisions: nDecisions,
      n_clusters: nClusters,
      n_targets: 0,
      target_ids: [],
      skipped: "bundle carries no counter-relevant mark",
      baseline,
      zero_target_toggle: {
        emphasis_active: page.evaluate("emphasisActive()"),
        counter_emphasis: page.evaluate("COUNTER_EMPHASIS"),
        aria_pressed: button ? button.getAttribute("aria-pressed") : null,
        dimmed: zeroCounts.dimmed,
      },
      geometry_identical: before === geometry(page),
      invariants: {
        emphasis_defaults_off: baseline.emphasis_active === false && baseline.dimmed === 0,
        zero_target_toggle_never_dims_all: zeroCounts.dimmed === 0
          && page.evaluate("COUNTER_EMPHASIS") === false,
        geometry_identical: before === geometry(page),
      },
    };
  }

  /* --- toggle on --------------------------------------------------------- */
  page.evaluate("toggleCounterEmphasis();");
  ctx.reset();
  page.evaluate("draw();");
  const onCounts = alphaCounts(ctx);
  const pageTargetIds = sortedUnique(JSON.parse(page.evaluate("JSON.stringify([...EMPHASIS_IDS])")));
  const pagePredicateIds = sortedUnique(JSON.parse(page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).filter(counterMark).map(d=>d.decision_id))"
  )));
  const emphasized = {
    emphasis_active: page.evaluate("emphasisActive()"),
    counter_emphasis: page.evaluate("COUNTER_EMPHASIS"),
    aria_pressed: button ? button.getAttribute("aria-pressed") : null,
    fills: fills(ctx).length,
    dimmed: onCounts.dimmed,
    full: onCounts.full,
    status_mentions_emphasis: String(page.evaluate("LAST_STATUS.text") || "").indexOf("Surlignage") !== -1,
    page_target_ids: pageTargetIds,
    page_predicate_ids: pagePredicateIds,
  };

  /* --- toggle off -------------------------------------------------------- */
  page.evaluate("toggleCounterEmphasis();");
  ctx.reset();
  page.evaluate("draw();");
  const offCounts = alphaCounts(ctx);
  const cleared = {
    emphasis_active: page.evaluate("emphasisActive()"),
    counter_emphasis: page.evaluate("COUNTER_EMPHASIS"),
    aria_pressed: button ? button.getAttribute("aria-pressed") : null,
    fills: fills(ctx).length,
    dimmed: offCounts.dimmed,
    full: offCounts.full,
  };

  /* --- new bundle resets the toggle -------------------------------------- */
  page.evaluate("toggleCounterEmphasis();");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  ctx.reset();
  page.evaluate("draw();");
  const resetCounts = alphaCounts(ctx);
  const resetBundle = {
    emphasis_active: page.evaluate("emphasisActive()"),
    counter_emphasis: page.evaluate("COUNTER_EMPHASIS"),
    aria_pressed: button ? button.getAttribute("aria-pressed") : null,
    dimmed: resetCounts.dimmed,
    full: resetCounts.full,
  };

  const after = geometry(page);
  const sameTargets = expected.length === pageTargetIds.length
    && expected.every((id, i) => id === pageTargetIds[i])
    && expected.length === pagePredicateIds.length
    && expected.every((id, i) => id === pagePredicateIds[i]);

  return {
    n_decisions: nDecisions,
    n_clusters: nClusters,
    n_targets: expected.length,
    target_ids: expected,
    baseline,
    emphasized,
    cleared,
    reset_bundle: resetBundle,
    geometry_identical: before === after,
    invariants: {
      emphasis_defaults_off:
        baseline.emphasis_active === false && baseline.dimmed === 0
        && baseline.fills === nDecisions && baseline.aria_pressed === "false",
      emphasis_dims_only_unmarked_rows:
        emphasized.dimmed === nDecisions - expected.length
        && emphasized.full === expected.length,
      emphasis_never_deletes_a_point: emphasized.fills === nDecisions,
      emphasis_button_publishes_state:
        emphasized.emphasis_active === true && emphasized.counter_emphasis === true
        && emphasized.aria_pressed === "true" && emphasized.status_mentions_emphasis === true,
      emphasis_targets_match_independent_oracle: sameTargets,
      toggle_clears_emphasis_and_restores_alpha:
        cleared.emphasis_active === false && cleared.counter_emphasis === false
        && cleared.aria_pressed === "false" && cleared.dimmed === 0
        && cleared.full === nDecisions && cleared.fills === nDecisions,
      new_bundle_resets_emphasis:
        resetBundle.emphasis_active === false && resetBundle.counter_emphasis === false
        && resetBundle.aria_pressed === "false" && resetBundle.dimmed === 0
        && resetBundle.full === nDecisions,
      geometry_identical: before === after,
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
    console.error("usage: node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-counter-emphasis-probe/1";
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const failed = Object.keys(report.invariants || {}).filter((k) => report.invariants[k] !== true);
  report.failed_invariants = failed;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("counter emphasis probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure, DIM_ALPHA };
