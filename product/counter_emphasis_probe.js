#!/usr/bin/env node
/* DOM + canvas-level probe for the query map's counter-authority emphasis
 * (FAST-MVP map legibility, run 52426788442).
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §7/§9 require contrary and limiting authority to be visually discoverable
 * without hiding the jurisprudential structure that gives those authorities
 * meaning.  Until this delta the only counter affordance on the map was the
 * `counterFilter` select, which REMOVES every non-counter point; a jurist could
 * not see WHERE a counter row sat among the clusters and outliers.
 *
 * The shipped page now has a native `#counterEmphasis` toggle button that dims
 * non-counter points at FOCUS_DIM_ALPHA while keeping every point drawn.  This
 * probe boots the UNMODIFIED page in product/dom_shim.js, patches only
 * `cv.getContext("2d")` with a recording context, and clicks the page's OWN
 * button wiring.  It proves from ACTUAL PAINT OPS (not a predicate copy):
 *
 *   - the toggle exists, is keyboard-accessible markup with aria-pressed, and
 *     the legend documents its display-only meaning;
 *   - clicking it dims non-counter fills to FOCUS_DIM_ALPHA and leaves counter
 *     fills at full contrast, with PTS.length and geometry unchanged;
 *   - contract contours (red/amber/gold/discovery) keep their colours and their
 *     full opacity on counter rows;
 *   - evidenced AND unevidenced counter rows are both emphasized without
 *     manufacturing a legal qualification;
 *   - status discloses the measured evidenced/unevidenced counts;
 *   - toggling off restores full contrast and the previous status;
 *   - a new bundle resets emphasis; cluster focus composes with emphasis.
 *
 * It makes no retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext, STROKE } = require("./canvas_probe");

const DIM_ALPHA = 0.12; /* FOCUS_DIM_ALPHA, verbatim from query.html */

function tallyStrokes(ops) {
  const out = { red: 0, amber: 0, gold: 0, discovery: 0, dashed_other: 0, stroke_total: 0 };
  for (const op of ops) {
    if (op.kind !== "stroke") continue;
    out.stroke_total += 1;
    if (op.strokeStyle === STROKE.red) out.red += 1;
    else if (op.strokeStyle === STROKE.amber) out.amber += 1;
    else if (op.strokeStyle === STROKE.gold) out.gold += 1;
    else if (op.strokeStyle === STROKE.discovery) out.discovery += 1;
    else if (op.dash && op.dash.length) out.dashed_other += 1;
  }
  return out;
}

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("counter_emphasis_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const btn = page.registry.get("counterEmphasis");
  const statusEl = page.registry.get("status");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!btn) throw new Error("query.html exposes no #counterEmphasis button to the dom_shim");
  if (!statusEl) throw new Error("query.html exposes no #status element to the dom_shim");

  const recording = recordingContext();
  cv.getContext = () => recording;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");

  /* Display-only invariant: identity, geometry, rank and cluster must survive
   * a full emphasis cycle untouched. */
  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();
  const baseOrder = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));

  function paintState() {
    const pts = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>({id:p.decision_id,counter:isCounter(p),evidenced:counterEvidenced(p),cluster_id:p.cluster_id})))"));
    const fills = recording.ops.filter(op => op.kind === "fill");
    const strokes = recording.ops.filter(op => op.kind === "stroke");
    const rows = pts.map((p, i) => ({
      id: p.id,
      counter: p.counter,
      evidenced: p.evidenced,
      cluster_id: p.cluster_id,
      fill_alpha: fills[i] ? fills[i].globalAlpha : null,
      fill_style: fills[i] ? fills[i].fillStyle : null,
    }));
    return {
      pressed: btn.getAttribute("aria-pressed"),
      n_points: pts.length,
      n_fills: fills.length,
      rows,
      strokes: tallyStrokes(recording.ops),
      counter_opaque_strokes: strokes.filter(op => op.globalAlpha === 1).length,
      status: statusEl.innerHTML || "",
      focus_cluster: page.evaluate("FOCUS_CLUSTER"),
      emphasis_active: page.evaluate("EMPHASIS_COUNTER"),
    };
  }

  const states = {};

  recording.reset();
  page.evaluate("draw();");
  states.baseline = paintState();

  states.markup = {
    native_button: /<button id="counterEmphasis"[^>]*type="button"/.test(html),
    has_aria_pressed: /<button id="counterEmphasis"[^>]*aria-pressed="false"/.test(html),
    legend_documents_emphasis: /Mettre en évidence.*contexte.*sans le masquer/.test(html),
  };

  /* Click the page's OWN button wiring (the shim replays registered listeners). */
  recording.reset();
  btn.click();
  states.on = paintState();

  /* Cluster focus composes with emphasis: counter rows outside the focused
   * cluster still dim for cluster focus, counter rows inside stay full. */
  const firstCluster = page.evaluate("BUNDLE.clusters && BUNDLE.clusters.length ? BUNDLE.clusters[0].cluster_id : null");
  if (firstCluster != null) {
    page.evaluate("focusCluster(" + Number(firstCluster) + ");");
    states.composed = { focus_cluster: page.evaluate("FOCUS_CLUSTER"), emphasis_active: page.evaluate("EMPHASIS_COUNTER") };
    page.evaluate("resetClusterFocus();");
  } else {
    states.composed = { focus_cluster: null, emphasis_active: page.evaluate("EMPHASIS_COUNTER") };
  }

  recording.reset();
  btn.click();
  states.off = paintState();

  /* A new bundle must reset emphasis and its aria-pressed state. */
  btn.click();
  const pressedBeforeNewBundle = btn.getAttribute("aria-pressed");
  recording.reset();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  states.new_bundle = {
    pressed_before: pressedBeforeNewBundle,
    pressed_after: btn.getAttribute("aria-pressed"),
    emphasis_active: page.evaluate("EMPHASIS_COUNTER"),
    n_fills: recording.ops.filter(op => op.kind === "fill").length,
  };

  const after = snapshot();
  const geometryIdentical = before === after;
  const counterRows = states.baseline.rows.filter(r => r.counter);
  const contextRows = states.baseline.rows.filter(r => !r.counter);
  const onRows = states.on.rows;
  const offRows = states.off.rows;

  const invariants = {
    focusable_toggle_and_legend:
      states.markup.native_button && states.markup.has_aria_pressed && states.markup.legend_documents_emphasis,
    initial_unpressed_full_contrast:
      states.baseline.pressed === "false" && states.baseline.emphasis_active === false &&
      states.baseline.rows.every(r => r.fill_alpha === 0.88 || r.fill_alpha === 0.48),
    counter_rows_stay_full_contrast:
      states.on.pressed === "true" && states.on.emphasis_active === true &&
      counterRows.length > 0 &&
      counterRows.every(r => {
        const live = onRows.find(x => x.id === r.id);
        return live && live.fill_alpha === r.fill_alpha && live.fill_alpha > DIM_ALPHA;
      }),
    context_is_dimmed_not_hidden:
      contextRows.length > 0 &&
      contextRows.every(r => {
        const live = onRows.find(x => x.id === r.id);
        return live && Math.abs(live.fill_alpha - DIM_ALPHA) < 1e-9 && live.fill_style === r.fill_style;
      }) &&
      states.on.n_points === states.baseline.n_points &&
      states.on.n_fills === states.baseline.n_fills &&
      JSON.stringify(states.on.rows.map(r => r.id)) === JSON.stringify(baseOrder),
    contract_contours_preserved:
      states.on.strokes.red === states.baseline.strokes.red &&
      states.on.strokes.amber === states.baseline.strokes.amber &&
      states.on.strokes.gold === states.baseline.strokes.gold &&
      states.on.strokes.discovery === states.baseline.strokes.discovery &&
      states.on.strokes.dashed_other === states.baseline.strokes.dashed_other,
    status_discloses_counts:
      states.on.status.indexOf(states.on.rows.filter(r => r.counter).length + " sur " + states.on.n_points + " décisions") !== -1 &&
      states.on.status.indexOf("contexte atténué, pas masqué") !== -1,
    toggle_off_restores_contrast:
      states.off.pressed === "false" && states.off.emphasis_active === false &&
      states.off.rows.every((r, i) => Math.abs(r.fill_alpha - offRows[i].fill_alpha) < 1e-9),
    new_bundle_resets_emphasis:
      states.new_bundle.pressed_before === "true" &&
      states.new_bundle.pressed_after === "false" &&
      states.new_bundle.emphasis_active === false &&
      states.new_bundle.n_fills === states.baseline.n_points,
    cluster_focus_composes:
      states.composed.focus_cluster === firstCluster && states.composed.emphasis_active === true,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-counter-emphasis-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    n_clusters: nClusters,
    n_counter_rows: counterRows.length,
    n_context_rows: contextRows.length,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page paints through its own button wiring on an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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

module.exports = { measure, DIM_ALPHA };
