#!/usr/bin/env node
/* Canvas-level probe for the query map's counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires a "toggle / emphasis for counter-authorities".  The
 * shipped page had a counterFilter select that REMOVES non-matching rows, but no
 * non-destructive emphasis: a jurist could not make counter-authorities stand
 * out while keeping the surrounding structure visible as context.  The page now
 * ships #emphCounter, a native <button aria-pressed> that dims (never removes)
 * the non-counter points through the SAME draw() alpha path as cluster focus.
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only
 * the 2D context with canvas_probe.js's recording context, clicks the real
 * button (dom_shim replays the registered click listener), and reports what was
 * actually painted:
 *
 *   - every point still gets exactly one fill while emphasis is on;
 *   - exactly the counter rows paint at full alpha and every non-counter row
 *     paints at FOCUS_DIM_ALPHA;
 *   - the button publishes aria-pressed=true / false;
 *   - toggling off restores full alpha;
 *   - renderBundle() resets the toggle;
 *   - the bundle geometry is byte-identical before/after (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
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

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nCounters = page.evaluate("(BUNDLE.decisions||[]).filter(isCounter).length");
  const button = page.registry.get("emphCounter");
  const before = geometry(page);

  // Baseline: toggle off, every point paints at its normal alpha.
  ctx.reset();
  page.evaluate("draw();");
  const base = alphaCounts(ctx);
  const baseline = {
    fills: fills(ctx).length,
    dimmed: base.dimmed,
    full: base.full,
    emphasis_active: page.evaluate("counterEmphasisActive()"),
    aria_pressed: button ? button.getAttribute("aria-pressed") : null,
  };

  if (!button || nCounters === 0) {
    return {
      n_decisions: nDecisions,
      n_counters: nCounters,
      button_present: !!button,
      skipped: !button ? "no #emphCounter button" : "no counter rows in bundle",
      baseline,
      invariants: { button_present: !!button, bundle_has_counter_rows: nCounters > 0 },
    };
  }

  // Click the real button to turn emphasis on.
  button.click();
  ctx.reset();
  page.evaluate("draw();");
  const on = alphaCounts(ctx);
  const emphasized = {
    fills: fills(ctx).length,
    dimmed: on.dimmed,
    full: on.full,
    emphasis_active: page.evaluate("counterEmphasisActive()"),
    aria_pressed: button.getAttribute("aria-pressed"),
  };

  // Click again: emphasis off, full alpha returns.
  button.click();
  ctx.reset();
  page.evaluate("draw();");
  const off = alphaCounts(ctx);
  const toggledOff = {
    fills: fills(ctx).length,
    dimmed: off.dimmed,
    full: off.full,
    emphasis_active: page.evaluate("counterEmphasisActive()"),
    aria_pressed: button.getAttribute("aria-pressed"),
  };

  // Turn emphasis on again, then replace the bundle: the view setting resets.
  button.click();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  ctx.reset();
  page.evaluate("draw();");
  const reset = alphaCounts(ctx);
  const newBundle = {
    dimmed: reset.dimmed,
    full: reset.full,
    emphasis_active: page.evaluate("counterEmphasisActive()"),
    aria_pressed: button.getAttribute("aria-pressed"),
  };

  const after = geometry(page);
  const invariants = {
    button_present: true,
    baseline_unpressed:
      baseline.aria_pressed === "false" && baseline.emphasis_active === false,
    emphasis_turns_on:
      emphasized.emphasis_active === true && emphasized.aria_pressed === "true",
    emphasis_dims_only_non_counters:
      emphasized.dimmed === nDecisions - nCounters && emphasized.full === nCounters,
    emphasis_never_deletes_a_point: emphasized.fills === nDecisions,
    toggle_off_restores_full_alpha:
      toggledOff.emphasis_active === false &&
      toggledOff.aria_pressed === "false" &&
      toggledOff.dimmed === 0 &&
      toggledOff.full === nDecisions,
    new_bundle_resets_emphasis:
      newBundle.emphasis_active === false &&
      newBundle.aria_pressed === "false" &&
      newBundle.dimmed === 0 &&
      newBundle.full === nDecisions,
    geometry_identical: before === after,
  };

  return {
    n_decisions: nDecisions,
    n_counters: nCounters,
    button_present: true,
    baseline,
    emphasized,
    toggled_off: toggledOff,
    new_bundle: newBundle,
    geometry_identical: before === after,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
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
    console.error("counter emphasis probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure };
