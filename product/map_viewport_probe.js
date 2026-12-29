#!/usr/bin/env node
/* DOM-level probe for the query-map viewport (zoom / pan / fit).
 *
 *   node product/map_viewport_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires an interactive map with a reset / fit view.  Before
 * this delta the page carried a dead `VIEW={scale,ox,oy}` and an "Ajuster"
 * button that reset a view that could never change: a 150-300 point map had no
 * zoom or pan, so dense clusters could not be resolved and an off-centre branch
 * could not be inspected.
 *
 * The shipped page now applies VIEW as a DISPLAY transform over the bundle's
 * fixed query-conditioned coordinates: wheel zooms about the cursor, drag pans,
 * keys + / - / 0 zoom and reset, fit resets to identity, and every new bundle
 * resets the view.  This probe boots the UNMODIFIED page in product/dom_shim.js
 * and drives its real wheel / mousedown / mousemove / mouseup / keydown wiring:
 *
 *   - baseline view is identity and the indicator reads ×1.00;
 *   - wheel zoom keeps the world point under the cursor fixed and scales every
 *     other point about the cursor, reporting the new zoom;
 *   - zoom is clamped to [MIN_ZOOM, MAX_ZOOM];
 *   - drag pan translates every point by the pointer delta and hit-testing
 *     (hover + click) follows the transformed positions;
 *   - a drag never selects a decision, while a plain click still does;
 *   - fit resets the viewport to bit-identical identity coordinates;
 *   - keyboard + / 0 zoom and reset;
 *   - a new bundle resets the viewport;
 *   - bundle rows and geometry are byte-identical before/after.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");

function syntheticBundle() {
  const row = (id, language, cluster_id, x, y, rank) => ({
    decision_id: id, court: "BGER", language, docket_number: "4A_" + rank + "/2026",
    rank, score: 1 - rank / 10, snippet: "extrait " + id, regeste: "", full_text: "",
    title: "", cluster_id, x, y, counter_status: "none", provenance: {},
    canonical_url: "https://example.com/" + id, citation: "",
  });
  return {
    query: "question synthétique",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: [
      row("vp-a", "fr", 0, -0.8, 0.8, 1),
      row("vp-b", "de", 0, 0.7, 0.6, 2),
      row("vp-c", "it", 1, -0.5, -0.7, 3),
      row("vp-d", "fr", 1, 0.8, -0.8, 4),
      row("vp-e", "de", 0, 0.0, 0.0, 5),
    ],
    clusters: [
      { cluster_id: 0, size: 3, label: "C0 synthétique", member_ids: ["vp-a", "vp-b", "vp-e"] },
      { cluster_id: 1, size: 2, label: "C1 synthétique", member_ids: ["vp-c", "vp-d"] },
    ],
    relations: [],
    provenance: {},
  };
}

function noopContext() {
  const noop = () => {};
  return {
    clearRect: noop, beginPath: noop, arc: noop, fill: noop, stroke: noop,
    moveTo: noop, lineTo: noop, setLineDash: noop, fillText: noop,
    measureText: () => ({ width: 0 }),
    globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
  };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle || syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => noopContext();
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 900, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const rowsBefore = JSON.stringify(bundle.decisions || []);
  const geomOf = () => page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
  );
  const geomBefore = geomOf();
  const pts = () => page.evaluate(
    "PTS.map(p=>({id:p.decision_id,x:p._px,y:p._py}))"
  );
  const view = () => page.evaluate("({scale:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy})");
  const zoomText = () => page.evaluate(
    "(document.getElementById('zoomLevel')||{}).textContent||''"
  );
  const byId = (arr, id) => arr.find((p) => p.id === id);

  const basePts = pts();
  const baseView = view();
  const baseZoomText = zoomText();
  const decisions = bundle.decisions || [];
  const invariants = {};
  const states = {};

  if (!basePts.length) {
    return {
      schema: "product-map-viewport-probe/1",
      n_decisions: decisions.length,
      skipped: "bundle draws no points",
      invariants: { bundle_rows_and_geometry_unchanged: geomOf() === geomBefore },
      all_invariants: false,
      states: {},
    };
  }

  const target0 = basePts[0];
  const targetId = target0.id;
  invariants.baseline_view_is_identity =
    baseView.scale === 1 && baseView.ox === 0 && baseView.oy === 0 &&
    baseZoomText === "×1.00";
  states.baseline = { scale: baseView.scale, ox: baseView.ox, oy: baseView.oy, zoom: baseZoomText };

  /* 1. wheel zoom about the cursor: the anchor point stays put, every other
   *    point scales about the cursor by the new factor, indicator updates. */
  const anchor = { x: target0.x, y: target0.y };
  cv.dispatchEvent("wheel", { deltaY: -100, clientX: anchor.x, clientY: anchor.y });
  const zoomedView = view();
  const zoomedPts = pts();
  const targetZ = byId(zoomedPts, targetId);
  const anchorDrift = Math.hypot(targetZ.x - anchor.x, targetZ.y - anchor.y);
  const other0 = basePts[1] || basePts[0];
  const otherZ = byId(zoomedPts, other0.id);
  const d0 = Math.hypot(other0.x - anchor.x, other0.y - anchor.y);
  const d1 = Math.hypot(otherZ.x - anchor.x, otherZ.y - anchor.y);
  const scaleRatio = d0 > 1e-9 ? d1 / d0 : zoomedView.scale;
  invariants.wheel_zoom_anchors_cursor = anchorDrift < 1e-6;
  invariants.wheel_zoom_scales_about_cursor =
    Math.abs(scaleRatio - zoomedView.scale) < 1e-6;
  invariants.wheel_zoom_reports_level =
    zoomedView.scale > 1 && zoomText() === "×" + zoomedView.scale.toFixed(2);
  states.wheel_zoom = {
    scale: zoomedView.scale, anchor_drift: anchorDrift,
    other_distance_ratio: scaleRatio, zoom_text: zoomText(),
  };

  /* 2. hover hit-testing follows the transformed point position. */
  cv.dispatchEvent("mousemove", { clientX: targetZ.x, clientY: targetZ.y });
  invariants.hover_hit_testing_follows_viewport =
    page.evaluate("HOVER_ID") === targetId;

  /* 3. zoom clamps at both ends. */
  for (let i = 0; i < 40; i++) {
    cv.dispatchEvent("wheel", { deltaY: 100, clientX: 450, clientY: 300 });
  }
  const minScale = view().scale;
  for (let i = 0; i < 80; i++) {
    cv.dispatchEvent("wheel", { deltaY: -100, clientX: 450, clientY: 300 });
  }
  const maxScale = view().scale;
  invariants.zoom_clamps =
    Math.abs(minScale - 0.5) < 1e-9 && Math.abs(maxScale - 8) < 1e-9;
  states.clamp = { min_scale: minScale, max_scale: maxScale };

  /* 4. fit resets to bit-identical identity coordinates. */
  page.evaluate("DRAG=null;DRAG_MOVED=false;fit();");
  const fitPts = pts();
  const fitView = view();
  const fitCoordsExact = fitPts.length === basePts.length && fitPts.every((p) => {
    const b = byId(basePts, p.id);
    return !!b && p.x === b.x && p.y === b.y;
  });
  invariants.fit_resets_viewport_identity =
    fitView.scale === 1 && fitView.ox === 0 && fitView.oy === 0 &&
    fitCoordsExact && zoomText() === "×1.00";
  states.fit_reset = { scale: fitView.scale, ox: fitView.ox, oy: fitView.oy, zoom: zoomText() };

  /* 5. keyboard + / 0 zoom and reset. */
  cv.dispatchEvent("keydown", { key: "+", preventDefault() {} });
  const kbScale = view().scale;
  cv.dispatchEvent("keydown", { key: "0", preventDefault() {} });
  const kbReset = view();
  invariants.keyboard_zoom_and_reset =
    kbScale > 1 && kbReset.scale === 1 && kbReset.ox === 0 && kbReset.oy === 0;
  states.keyboard = { zoom_scale: kbScale, reset_scale: kbReset.scale };

  /* 6. drag pan translates every point by the pointer delta, hit-testing
   *    follows, and the drag click is suppressed. */
  page.evaluate("DRAG=null;DRAG_MOVED=false;clearSelection();");
  const dx = 37, dy = -23;
  const panStart = pts();
  cv.dispatchEvent("mousedown", { button: 0, clientX: 100, clientY: 100 });
  cv.dispatchEvent("mousemove", { clientX: 100 + dx, clientY: 100 + dy });
  cv.dispatchEvent("mouseup", { clientX: 100 + dx, clientY: 100 + dy });
  const pannedView = view();
  const pannedPts = pts();
  const panShift = pannedPts.every((p) => {
    const b = byId(panStart, p.id);
    return !!b && Math.abs((p.x - b.x) - dx) < 1e-9 && Math.abs((p.y - b.y) - dy) < 1e-9;
  });
  invariants.pan_translates_all_points_by_delta =
    pannedView.scale === 1 && Math.abs(pannedView.ox - dx) < 1e-9 &&
    Math.abs(pannedView.oy - dy) < 1e-9 && panShift;
  states.pan = {
    ox: pannedView.ox, oy: pannedView.oy,
    shift_exact: panShift,
  };

  /* drag starting ON a point: the point stays under the cursor, so an
   * unsuppressed click would select it; the page must ignore that click. */
  page.evaluate("DRAG=null;DRAG_MOVED=false;clearSelection();fit();");
  const dragPoint = byId(pts(), targetId);
  cv.dispatchEvent("mousedown", { button: 0, clientX: dragPoint.x, clientY: dragPoint.y });
  cv.dispatchEvent("mousemove", { clientX: dragPoint.x + 40, clientY: dragPoint.y + 10 });
  cv.dispatchEvent("mouseup", { clientX: dragPoint.x + 40, clientY: dragPoint.y + 10 });
  const afterDrag = byId(pts(), targetId);
  cv.onclick({ clientX: afterDrag.x, clientY: afterDrag.y });
  const selectedAfterDrag = page.evaluate("SELECTED_ID");
  invariants.drag_does_not_select =
    selectedAfterDrag == null && page.evaluate("DRAG_MOVED") === false;
  states.drag = {
    selected_after_drag: selectedAfterDrag === undefined ? null : selectedAfterDrag,
    target_x: afterDrag.x, target_y: afterDrag.y,
  };
  cv.onclick({ clientX: afterDrag.x, clientY: afterDrag.y });
  invariants.plain_click_selects_after_drag =
    page.evaluate("SELECTED_ID") === targetId;
  states.plain_click = { selected_id: page.evaluate("SELECTED_ID") };

  /* 7. a new bundle resets the viewport. */
  page.evaluate("zoomAt(cv.width/2,cv.height/2,2);panBy(15,-9);");
  const dirty = view();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const fresh = view();
  invariants.new_bundle_resets_viewport =
    dirty.scale !== 1 && fresh.scale === 1 && fresh.ox === 0 && fresh.oy === 0;
  states.bundle_reset = {
    dirty_scale: dirty.scale, dirty_ox: dirty.ox,
    fresh_scale: fresh.scale, fresh_ox: fresh.ox, fresh_oy: fresh.oy,
  };

  /* 8. display-state only: bundle rows and geometry never move. */
  const geomAfter = geomOf();
  invariants.bundle_rows_and_geometry_unchanged =
    JSON.stringify(bundle.decisions || []) === rowsBefore && geomAfter === geomBefore;

  const allInvariants = Object.values(invariants).every(Boolean);
  return {
    schema: "product-map-viewport-probe/1",
    n_decisions: decisions.length,
    n_clusters: (bundle.clusters || []).length,
    target_id: targetId,
    all_invariants: allInvariants,
    invariants,
    states,
  };
}

module.exports = { measure, syntheticBundle };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const bundlePath = files[0] && fs.existsSync(files[0]) ? files[0] : null;
  const htmlPath = files[1] && fs.existsSync(files[1]) ? files[1] : HTML_PATH;
  let opts;
  if (bundlePath) {
    const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
    opts = { bundle, html: fs.readFileSync(htmlPath, "utf8") };
  } else {
    opts = { html: fs.readFileSync(htmlPath, "utf8") };
  }
  const report = measure(opts);
  const json = JSON.stringify(report, null, 2);
  if (out) fs.writeFileSync(out, json + "\n");
  console.log(json);
  process.exit(report.all_invariants ? 0 : 1);
}
