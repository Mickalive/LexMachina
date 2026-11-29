#!/usr/bin/env node
/* Canvas-level probe for the REAL map draw() of product/static/query.html.
 *
 *   node product/canvas_probe.js BUNDLE.json [HTML_PATH]   -> JSON on stdout
 *   const { measure } = require("./canvas_probe");
 *
 * Why this exists
 * ---------------
 * The DOM shim's default 2D context is a no-op Proxy, so every assertion about
 * the map was predicate-level: the ring a researcher actually SEES was not
 * assertable.  Cycle 38877693206's audit recorded that hole as "minor
 * observation"; cycle 38885055655 then shipped a one-line render change that
 * silently removed 16 of 16 amber "unevidenced, retained for visibility"
 * contours from the served packet while the frozen suite stayed green
 * (429 passed / 2 skipped) — the exact defect surface.
 *
 * This probe closes it.  It boots the unmodified page in the shipped dom_shim,
 * patches ONLY the `cv.getContext("2d")` acquisition so a recording context
 * captures stroke() calls with the strokeStyle/dash live at that instant, then
 * runs the real `draw()` against a real bundle and reports how many contours of
 * each contract colour were drawn.  No draw() logic, no predicate and no
 * assertion lives here: this module measures, the test asserts.
 *
 * What it deliberately does NOT do: touch the page source, fetch anything
 * (dom_shim's fetch always rejects), or interpret "more rings = better map".
 * The counts are a render-contract check against the accepted v55 state, never
 * a quality claim.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");

/* Contract colours, verbatim from query.html's draw(). */
const STROKE = {
  red: "#b72736",     /* evidenced counter authority: confident ring      */
  amber: "#8a6d1f",   /* unevidenced counter, retained for visibility    */
  gold: "#d59b00",    /* cited authority                                 */
  discovery: "#00b3c8", /* found by the independent adversarial pass:
                            DISCOVERY provenance, never a qualification */
  /* Selection-only colours (QUERY_MAP_MVP §7 relation edges).  They are NOT
     contract colours: the resting draw() paints none of them, and a selected
     draw() may only ever add them.  Kept here so a test can assert an edge
     stroke is an edge and can never be mistaken for a qualification ring. */
  citation_edge: "#1a4f9c",   /* source → target, arrowhead on the target */
  shared_edge: "#0e7c86",     /* symmetric shared-authority bridge         */
  select_ring: "#22262e",     /* selected decision marker                  */
};

/**
 * A recording 2D context.  Properties are read at stroke() time, so a stroke
 * records the style/dash the page had set for THAT call — exactly what a
 * browser would paint.
 */
function recordingContext() {
  return {
    ops: [],
    strokeStyle: null,
    fillStyle: null,
    lineWidth: null,
    globalAlpha: 1,
    _dash: [],
    _arc: null,
    _segments: [],
    clearRect() {},
    /* beginPath() drops the pending arc: a stroke that comes from a LINE path
     * (moveTo/lineTo) must not inherit the last circle's centre/radius, or the
     * concentric-underpaint guard would attribute an edge to a contract ring it
     * never touched.  Every existing ring in query.html does
     * beginPath() → arc() → stroke(), so its attribution is unchanged. */
    beginPath() { this._arc = null; this._segments = []; },
    /* Geometry-aware (cycle 39063665073 audit F1): the current path's centre and
     * radius are recorded so a stroke can be attributed to the exact circle it
     * paints.  The old probe kept only (strokeStyle, dash), so it was blind to
     * the class of defect where a later thinner ring is stroked concentrically on
     * an accepted contract ring — the counts stayed green while the pixels were
     * replaced. */
    arc(x, y, r) { this._arc = { x, y, r }; },
    moveTo(x, y) { this._segments.push([[x, y]]); },
    lineTo(x, y) {
      if (!this._segments.length) this._segments.push([]);
      this._segments[this._segments.length - 1].push([x, y]);
    },
    fill() { this.ops.push({ kind: "fill", fillStyle: this.fillStyle }); },
    stroke() {
      const a = this._arc;
      this.ops.push({
        kind: "stroke",
        strokeStyle: this.strokeStyle,
        lineWidth: this.lineWidth,
        dash: (this._dash || []).slice(),
        x: a ? a.x : null,
        y: a ? a.y : null,
        r: a ? a.r : null,
        segments: this._segments.length ? this._segments.slice() : null,
      });
    },
    setLineDash(d) { this._dash = Array.isArray(d) ? d.slice() : []; },
    reset() { this.ops.length = 0; this._arc = null; this._segments = []; },
  };
}

function countByStyle(ops) {
  const out = {
    red: 0, amber: 0, gold: 0, discovery: 0,
    citation_edge: 0, shared_edge: 0, select_ring: 0,
    dashed_other: 0, stroke_total: 0,
  };
  for (const op of ops) {
    if (op.kind !== "stroke") continue;
    out.stroke_total += 1;
    const s = op.strokeStyle;
    const dashed = !!(op.dash && op.dash.length);
    if (s === STROKE.red) out.red += 1;
    else if (s === STROKE.amber) out.amber += 1;
    else if (s === STROKE.gold) out.gold += 1;
    else if (s === STROKE.discovery) out.discovery += 1;
    else {
      /* A non-contract style: tally it under its own name, and keep the
         dashed_other rule exactly as strict as it was for every other
         non-contract stroke (the surface halo included). */
      if (s === STROKE.citation_edge) out.citation_edge += 1;
      else if (s === STROKE.shared_edge) out.shared_edge += 1;
      else if (s === STROKE.select_ring) out.select_ring += 1;
      if (dashed) out.dashed_other += 1;
    }
  }
  return out;
}

/* direction v50 obligation (4): per-colour fill counts.  A fill with fillStyle === undefined or null is
 * an INVALID value the real canvas ignores — exactly the negative-cluster_id
 * defect RENDERER_PRECONDITION.json names.  `fill_undefined` makes that bug
 * assertable from a test instead of invisible. */
function countFills(ops) {
  const byColor = {};
  let undefinedFills = 0;
  for (const op of ops) {
    if (op.kind !== "fill") continue;
    if (op.fillStyle === undefined || op.fillStyle === null) undefinedFills += 1;
    else byColor[op.fillStyle] = (byColor[op.fillStyle] || 0) + 1;
  }
  return { fill_colors: byColor, fill_undefined: undefinedFills };
}

/* Cycle 39063665073 audit F1: an accepted contract ring (red evidenced-counter,
 * amber unevidenced-counter, gold cited) must never be concentrically
 * underpainted by a THINNER later ring with the same centre and the same radius.
 * When that happens the later stroke covers most of the earlier stroke's pixels
 * while the stroke-count tally is unchanged — a count-preserved, pixel-degraded
 * contract.  This returns every such violation, measured from the recorded
 * (x, y, r, lineWidth) of each stroke, so a test can assert the set is empty. */
const CONTRACT_STYLES = new Set([STROKE.red, STROKE.amber, STROKE.gold]);
const GEOM_EPS = 1e-6;

function concentricUnderpaints(ops) {
  const strokes = ops.filter((op) => op.kind === "stroke");
  const violations = [];
  for (let i = 0; i < strokes.length; i += 1) {
    const base = strokes[i];
    if (!CONTRACT_STYLES.has(base.strokeStyle)) continue;
    if (base.x == null || base.r == null) continue;
    for (let j = i + 1; j < strokes.length; j += 1) {
      const later = strokes[j];
      if (later.strokeStyle === base.strokeStyle) continue;
      if (later.x == null || later.r == null) continue;
      const sameCentre = Math.abs(base.x - later.x) < GEOM_EPS
        && Math.abs(base.y - later.y) < GEOM_EPS;
      const sameRadius = Math.abs(base.r - later.r) < GEOM_EPS;
      const thinner = typeof later.lineWidth === "number"
        && typeof base.lineWidth === "number"
        && later.lineWidth < base.lineWidth;
      /* The only "underpainting" to treat as a defect is a NON-CONTRACT marker
       * (e.g. the discovery/provenance cyan ring) stroking concentrically over an
       * accepted contract ring with a thinner line. Contract→contract overlaps
       * (red then gold on the same radius in some cases) are not the class of
       * defect the audit isolated and would produce spurious violations. */
      const laterIsNonContract = !CONTRACT_STYLES.has(later.strokeStyle);
      if (sameCentre && sameRadius && thinner && laterIsNonContract) {
        violations.push({
          x: base.x, y: base.y, r: base.r,
          contract_style: base.strokeStyle, contract_lineWidth: base.lineWidth,
          overpaint_style: later.strokeStyle, overpaint_lineWidth: later.lineWidth,
        });
      }
    }
  }
  return violations;
}

/**
 * Run the page's own draw() once against `bundle` and report what it painted.
 *
 * `options.select` (optional decision_id) opens that decision's detail panel
 * first, i.e. measures the SELECTED draw pass: the relation edges + selection
 * ring QUERY_MAP_MVP §7 asks for.  Without it the report is the resting pass,
 * which must stay byte-for-byte the accepted contract (0 edge strokes).
 *
 * @param {{html?: string, bundle: object, search?: string, select?: string}} opts
 * @returns {{pts:number, fills:number, red:number, amber:number, gold:number, discovery:number, ...}}
 */
function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("canvas_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  /* Patch ONLY the context acquisition, before the inline page script evaluates
   * `const cv=..., ctx=cv.getContext("2d")`.  draw() itself is untouched. */
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  /* fit() sizes the canvas against its parent pane the way a browser would, and
   * it draws once; reset afterwards so the report is exactly ONE draw() pass. */
  page.evaluate("fit();");
  if (options.select) {
    /* showDetail() selects AND draws; the reset below makes the reported pass
     * exactly one draw() with the selection already in effect. */
    page.evaluate("showDetail(" + JSON.stringify(String(options.select)) + ");");
  }
  ctx.reset();
  page.evaluate("draw();");

  const counts = countByStyle(ctx.ops);
  const fillCounts = countFills(ctx.ops);
  const underpaints = concentricUnderpaints(ctx.ops);
  const pts = page.evaluate("PTS.length");
  const fills = ctx.ops.filter((op) => op.kind === "fill").length;
  /* Selection chrome, geometry and all: the point screen positions plus every
   * stroke the selection added, so a test can assert an edge connects the two
   * screen positions of ITS OWN endpoints (direction included) instead of only
   * counting strokes of a colour. */
  const points = page.evaluate("PTS.map(p=>({id:p.decision_id,x:p._px,y:p._py}))");
  const selectionStrokes = ctx.ops
    .filter((op) => op.kind === "stroke" && (
      op.strokeStyle === STROKE.citation_edge
      || op.strokeStyle === STROKE.shared_edge
      || op.strokeStyle === STROKE.select_ring))
    .map((op) => ({ style: op.strokeStyle, lineWidth: op.lineWidth,
                    dash: op.dash, x: op.x, y: op.y, r: op.r,
                    segments: op.segments }));
  return Object.assign({
    pts, fills, draw_calls: 1,
    select: options.select || null,
    selected_edges: page.evaluate(
      "window.__LEX_SELECTION__ ? window.__LEX_SELECTION__.edges : 0") || 0,
    points,
    selection_strokes: selectionStrokes,
    concentric_underpaint_count: underpaints.length,
    concentric_underpaints: underpaints.slice(0, 8),
  }, counts, fillCounts);
}

function main(argv) {
  const bundlePath = argv[2];
  if (!bundlePath) {
    console.error("usage: node product/canvas_probe.js BUNDLE.json [HTML_PATH] [--select DECISION_ID]");
    process.exit(2);
  }
  const htmlPath = argv[3] && argv[3] !== "--select" ? argv[3] : null;
  const selAt = argv.indexOf("--select");
  const select = selAt >= 0 ? argv[selAt + 1] : null;
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle, select });
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  process.stdout.write(JSON.stringify(report, null, 2) + "\n");
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("canvas probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure, recordingContext, concentricUnderpaints, STROKE };
