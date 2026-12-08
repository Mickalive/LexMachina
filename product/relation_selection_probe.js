#!/usr/bin/env node
/* Canvas-level probe for the query map's selected-decision relation trace.
 *
 *   node product/relation_selection_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §7 requires "citation/relation edges available on selection".  Before this
 * probe the map could only show relations as escaped TEXT in the detail panel:
 * a jurist selecting a decision never saw which other points on the map it
 * relates to.  The shipped page now paints the incident citation /
 * shared-authority edges on the SAME map while a decision is selected and rings
 * the selected point, so relationships the ranked list cannot show become
 * visible in place.
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only the
 * 2D context with canvas_probe.js's recording context, and calls the page's own
 * renderBundle()/showDetail()/selectedRelationEdges()/draw().  It reports what
 * was actually painted:
 *
 *   - with no selection the map paints ZERO relation edges and ZERO selection
 *     rings (a plain map is unchanged);
 *   - selecting a decision paints exactly the incident edges whose BOTH
 *     endpoints are on the current map, at the two endpoints' screen positions;
 *   - the selected point is ringed exactly once;
 *   - selecting a different decision replaces the trace;
 *   - clearing the selection removes every edge/ring and hides the panel;
 *   - geometry is byte-identical throughout (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const REL_EDGE = "#3b5bdb";
const SELECT_RING = "#111318";

function edgeStrokes(ctx) {
  return ctx.ops.filter((op) => op.kind === "stroke" && op.strokeStyle === REL_EDGE);
}
function ringStrokes(ctx) {
  return ctx.ops.filter((op) => op.kind === "stroke" && op.strokeStyle === SELECT_RING);
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

/** Pick the most relation-connected decision whose edges both land on the map. */
function pickFrame(page) {
  const picks = JSON.parse(
    page.evaluate(`(function(){
      const ids=new Set((BUNDLE.decisions||[]).map(d=>d.decision_id));
      const deg=new Map();
      for(const r of (BUNDLE.relations||[])){
        if(!ids.has(r.source)||!ids.has(r.target))continue;
        deg.set(r.source,(deg.get(r.source)||0)+1);
        deg.set(r.target,(deg.get(r.target)||0)+1);
      }
      const ranked=[...deg.entries()].filter(e=>e[1]>0).sort((a,b)=>b[1]-a[1]).map(e=>e[0]);
      return JSON.stringify({first:ranked[0]||null,second:ranked[1]||null});
    })()`)
  );
  return picks;
}

function expectedEdges(page) {
  return page.evaluate("selectedRelationEdges().length");
}

/** Every recorded edge stroke must be a moveTo+lineTo joining the two endpoints. */
function edgeGeometryOk(strokes, intended) {
  if (strokes.length !== intended.length) return false;
  const key = (s) => [
    s.type,
    Math.round(s.x * 1000) / 1000,
    Math.round(s.y * 1000) / 1000,
  ].join(":");
  const wanted = new Set();
  for (const e of intended) {
    wanted.add([key({ type: "moveTo", x: e.x1, y: e.y1 }),
                key({ type: "lineTo", x: e.x2, y: e.y2 })].join(">"));
  }
  for (const s of strokes) {
    const seg = (s.segments || []).map(key).join(">");
    if (!wanted.has(seg)) return false;
  }
  return true;
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("relation_selection_probe.measure requires a bundle");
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
  const nRelations = page.evaluate("(BUNDLE.relations||[]).length");
  const before = geometry(page);

  // Baseline: nothing selected => plain map, no relation/selection strokes.
  ctx.reset();
  page.evaluate("draw();");
  const baseEdges = edgeStrokes(ctx).length;
  const baseRings = ringStrokes(ctx).length;
  const baseSelected = page.evaluate("SELECTED_ID");

  const picks = pickFrame(page);
  if (!picks.first) {
    return {
      n_decisions: nDecisions,
      n_relations: nRelations,
      skipped: "no relation with both endpoints on the map",
      baseline: { edges: baseEdges, rings: baseRings, selected: baseSelected },
      invariants: {
        no_edges_without_selection: baseEdges === 0 && baseRings === 0,
      },
    };
  }

  // Select the most connected decision through the page's own detail path.
  page.evaluate("showDetail(" + JSON.stringify(picks.first) + ");");
  const intended1 = JSON.parse(page.evaluate("JSON.stringify(selectedRelationEdges())"));
  const want1 = expectedEdges(page);
  ctx.reset();
  page.evaluate("draw();");
  const firstEdges = edgeStrokes(ctx);
  const firstRings = ringStrokes(ctx).length;
  const firstState = {
    selected: page.evaluate("SELECTED_ID"),
    detail_display: page.evaluate("document.getElementById('detail').style.display"),
    edges: firstEdges.length,
    expected_edges: want1,
    rings: firstRings,
    geometry_ok: edgeGeometryOk(firstEdges, intended1),
  };

  // Switching selection must replace the trace, not accumulate it.
  page.evaluate("showDetail(" + JSON.stringify(picks.second) + ");");
  const intended2 = JSON.parse(page.evaluate("JSON.stringify(selectedRelationEdges())"));
  const want2 = expectedEdges(page);
  ctx.reset();
  page.evaluate("draw();");
  const secondEdges = edgeStrokes(ctx);
  const secondState = {
    selected: page.evaluate("SELECTED_ID"),
    edges: secondEdges.length,
    expected_edges: want2,
    rings: ringStrokes(ctx).length,
    geometry_ok: edgeGeometryOk(secondEdges, intended2),
  };

  // Clearing returns the map to a plain, selection-free state.
  page.evaluate("clearSelection();");
  ctx.reset();
  page.evaluate("draw();");
  const clearedState = {
    selected: page.evaluate("SELECTED_ID"),
    edges: edgeStrokes(ctx).length,
    rings: ringStrokes(ctx).length,
    detail_display: page.evaluate("document.getElementById('detail').style.display"),
  };

  const after = geometry(page);

  return {
    n_decisions: nDecisions,
    n_relations: nRelations,
    baseline: { edges: baseEdges, rings: baseRings, selected: baseSelected },
    first: firstState,
    second: secondState,
    cleared: clearedState,
    geometry_identical: before === after,
    invariants: {
      no_edges_without_selection: baseEdges === 0 && baseRings === 0,
      selection_paints_all_incident_edges:
        firstState.edges === firstState.expected_edges && firstState.expected_edges > 0,
      edge_geometry_matches_points: firstState.geometry_ok === true,
      selected_point_ringed: firstState.rings === 1,
      switching_selection_replaces_edges:
        secondState.selected === picks.second &&
        secondState.edges === secondState.expected_edges &&
        secondState.geometry_ok === true &&
        secondState.rings === 1,
      clear_removes_trace_and_panel:
        clearedState.selected === null &&
        clearedState.edges === 0 &&
        clearedState.rings === 0 &&
        clearedState.detail_display === "none",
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
    console.error("usage: node product/relation_selection_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-relation-selection-probe/1";
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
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
    console.error("relation selection probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure, REL_EDGE, SELECT_RING };
