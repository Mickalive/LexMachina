#!/usr/bin/env node
/* DOM-level probe for the query map's zoom/pan viewport (FAST-MVP map navigation).
 *
 *   node product/map_zoom_pan_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * A query map holds 100-300 decisions.  Until this delta the shipped page
 * declared a VIEW viewport (`VIEW={scale:1,ox:0,oy:0}`) that screenPos() never
 * read: the map could not be zoomed or panned, and the « Ajuster » reset button
 * reset a value nothing used.  The shipped page now applies VIEW as a pure
 * display transform of the already-drawn bundle:
 *
 *   - wheel zooms about the cursor (clamped to [MIN_ZOOM, MAX_ZOOM]) so the
 *     region under the pointer stays put;
 *   - dragging (mousedown + mousemove beyond DRAG_THRESHOLD + mouseup) pans;
 *   - a drag never opens a decision (the click that follows a drag is ignored)
 *     while a clean click still selects exactly what it did before;
 *   - fit() / « Ajuster », the 0 key and a new bundle all reset the view;
 *   - the keyboard path gains + / - zoom and 0 reset.
 *
 * This probe boots the unmodified page in product/dom_shim.js (with the same
 * recording 2D context canvas_probe uses) and drives the page's OWN wheel /
 * mouse / keydown wiring through the shim's dispatchEvent.  It asserts
 * behaviour, not markup, and proves geometry, ranks, cluster ids and the bundle
 * bytes are never mutated (display state only).
 *
 * Claim ceiling: display-state only.  No retrieval, legal-usefulness,
 * frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const EPS = 1e-6;

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("map_zoom_pan_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const tooltip = page.registry.get("tooltip");
  const detail = page.registry.get("detail");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");

  const ctx = recordingContext();
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");
  const MIN_ZOOM = page.evaluate("MIN_ZOOM");
  const MAX_ZOOM = page.evaluate("MAX_ZOOM");
  const ZOOM_STEP = page.evaluate("ZOOM_STEP");

  function viewer() {
    return JSON.parse(page.evaluate(
      "JSON.stringify({scale:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy," +
      "cx:cv.width/2,cy:cv.height/2,width:cv.width,height:cv.height," +
      "drag:!!DRAG,drag_moved:DRAG_MOVED})"
    ));
  }
  function coords() {
    return JSON.parse(page.evaluate(
      "JSON.stringify(Object.fromEntries(PTS.map(p=>[p.decision_id,[p._px,p._py]])))"
    ));
  }
  function ids() {
    return JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
  }
  function bundleSnapshot() {
    return page.evaluate(
      "JSON.stringify({decisions:BUNDLE.decisions||[],clusters:BUNDLE.clusters||[],relations:BUNDLE.relations||[]})"
    );
  }
  function viewIdentity(v) {
    return v.scale === 1 && v.ox === 0 && v.oy === 0;
  }
  function coordsClose(a, b, tol) {
    const ka = Object.keys(a), kb = Object.keys(b);
    if (ka.length !== kb.length) return false;
    for (const k of ka) {
      if (!(k in b)) return false;
      if (Math.abs(a[k][0] - b[k][0]) > tol || Math.abs(a[k][1] - b[k][1]) > tol) return false;
    }
    return true;
  }
  function wheel(x, y, deltaY) {
    cv.dispatchEvent("wheel", { clientX: x, clientY: y, deltaY: deltaY });
  }

  const snapBefore = bundleSnapshot();

  /* ---------- 1. baseline identity + pre-existing coordinate formula ---------- */
  const view0 = viewer();
  const coords0 = coords();
  const ids0 = ids();
  const rawById = new Map((options.bundle.decisions || []).map((d) => [d.decision_id, d]));
  let maxFormulaErr = 0;
  for (const id of ids0) {
    const d = rawById.get(id);
    if (!d) continue;
    const pad = 46, W = view0.width - 2 * pad, H = view0.height - 2 * pad;
    const ex = pad + (d.x + 1) / 2 * W;
    const ey = pad + (1 - (d.y + 1) / 2) * H;
    maxFormulaErr = Math.max(maxFormulaErr, Math.abs(coords0[id][0] - ex), Math.abs(coords0[id][1] - ey));
  }
  const default_view_identity = viewIdentity(view0);
  const default_coords_match_base_formula = maxFormulaErr < EPS;

  /* ---------- 2. wheel zoom anchored at the cursor ---------------------------- */
  // Anchor on the drawn point nearest the canvas centre, so the anchor is inside
  // the plot on any bundle.
  let anchorId = null, anchorBest = Infinity;
  for (const id of ids0) {
    const [x, y] = coords0[id];
    const dist = Math.hypot(x - view0.cx, y - view0.cy);
    if (dist < anchorBest) { anchorBest = dist; anchorId = id; }
  }
  const anchor = { x: coords0[anchorId][0], y: coords0[anchorId][1] };
  const baseDists = {};
  for (const id of ids0) {
    baseDists[id] = Math.hypot(coords0[id][0] - anchor.x, coords0[id][1] - anchor.y);
  }
  wheel(anchor.x, anchor.y, -100);
  const viewIn = viewer();
  const coordsIn = coords();
  const idsIn = ids();
  const scaleIn = viewIn.scale;
  const anchorErr = Math.max(
    Math.abs(coordsIn[anchorId][0] - anchor.x),
    Math.abs(coordsIn[anchorId][1] - anchor.y)
  );
  // Every point's distance from the fixed anchor scales by exactly `scaleIn`.
  let maxDistRatioErr = 0;
  for (const id of ids0) {
    if (baseDists[id] < 1e-6) continue;
    const d1 = Math.hypot(coordsIn[id][0] - anchor.x, coordsIn[id][1] - anchor.y);
    maxDistRatioErr = Math.max(maxDistRatioErr, Math.abs(d1 / baseDists[id] - scaleIn));
  }
  const wheel_zoom_changes_scale = scaleIn > 1 && Math.abs(scaleIn - ZOOM_STEP) < 1e-9;
  const zoom_anchors_cursor = anchorErr < 1e-6;
  const zoom_scales_relative_distances = maxDistRatioErr < 1e-5;
  const zoom_preserves_point_set = idsIn.length === ids0.length &&
    idsIn.every((id, i) => id === ids0[i]);

  /* ---- 2b. actual paint follows the transformed coordinates ------------------ */
  ctx.reset();
  page.evaluate("draw();");
  const arcStrokes = ctx.ops.filter((op) => op.kind === "stroke" && op.x != null);
  const ptsCoords = ids0.map((id) => coordsIn[id]);
  const strokeOnPoint = (s) => ptsCoords.some(
    (c) => Math.abs(s.x - c[0]) < 1e-6 && Math.abs(s.y - c[1]) < 1e-6
  );
  const painted_strokes_on_transformed_points =
    arcStrokes.length > 0 && arcStrokes.every(strokeOnPoint);

  /* ---------- 3. hover + keyboard still work on the transformed map ---------- */
  const hoverPick = page.evaluate(`(function(){
    const ds=BUNDLE.decisions||[];
    const c=ds.find(d=>d.counter_evidence_verified===true&&String(d.counter_evidence||"").trim());
    return (c||ds[0]||{}).decision_id||null;
  })()`);
  let hoverVisible = false, hoverHasId = false;
  if (hoverPick && coordsIn[hoverPick]) {
    cv.dispatchEvent("mousemove", { clientX: coordsIn[hoverPick][0], clientY: coordsIn[hoverPick][1] });
    hoverVisible = (tooltip.style.display || "none") === "block";
    hoverHasId = (tooltip.innerHTML || "").includes(hoverPick);
    cv.dispatchEvent("mouseleave", {});
  }
  const hover_works_after_zoom = hoverVisible && hoverHasId;

  page.evaluate("hideTooltip();clearSelection();");
  cv.dispatchEvent("keydown", { key: "ArrowRight" });
  const kbId = page.evaluate("KB_ID");
  const kbCoord = kbId ? JSON.parse(page.evaluate(
    `(function(){const p=PTS.find(x=>x.decision_id===${JSON.stringify(kbId)});` +
    "return p?JSON.stringify([p._px,p._py]):'null'})()"
  )) : null;
  const kbOnTransformed = !!(kbId && kbCoord &&
    Math.abs(kbCoord[0] - coordsIn[kbId][0]) < 1e-6 &&
    Math.abs(kbCoord[1] - coordsIn[kbId][1]) < 1e-6);
  cv.dispatchEvent("keydown", { key: "Escape" });
  const kb_after_zoom_ok = kbId === ids0[0] && kbOnTransformed && page.evaluate("KB_ID") === null;

  /* ---------- 4. zoom clamps at both ends ------------------------------------- */
  for (let i = 0; i < 80; i += 1) wheel(viewIn.cx, viewIn.cy, 100);
  const vMin = viewer();
  for (let i = 0; i < 160; i += 1) wheel(viewIn.cx, viewIn.cy, -100);
  const vMax = viewer();
  const zoom_clamps_min = Math.abs(vMin.scale - MIN_ZOOM) < 1e-9;
  const zoom_clamps_max = Math.abs(vMax.scale - MAX_ZOOM) < 1e-9;

  /* ---------- 5. fit() (« Ajuster ») resets the viewport ---------------------- */
  page.evaluate("fit();hideTooltip();clearSelection();");
  const viewFit = viewer();
  const coordsFit = coords();
  const fit_resets_view = viewIdentity(viewFit) && coordsClose(coordsFit, coords0, EPS);

  /* ---------- 6. drag pans; a drag does not open a decision ------------------- */
  cv.dispatchEvent("mousedown", { clientX: 400, clientY: 300, button: 0 });
  cv.dispatchEvent("mousemove", { clientX: 460, clientY: 330 });
  const viewPan = viewer();
  const coordsPan = coords();
  const tooltipHiddenDuringDrag = (tooltip.style.display || "none") !== "block";
  let maxPanErr = 0;
  for (const id of ids0) {
    maxPanErr = Math.max(maxPanErr,
      Math.abs(coordsPan[id][0] - coords0[id][0] - 60),
      Math.abs(coordsPan[id][1] - coords0[id][1] - 30));
  }
  const pan_shifts_points = Math.abs(viewPan.ox - 60) < 1e-9 &&
    Math.abs(viewPan.oy - 30) < 1e-9 && maxPanErr < EPS && tooltipHiddenDuringDrag;
  cv.dispatchEvent("mouseup", {});
  const dragEnded = viewer().drag === false;
  const panChecked = pan_shifts_points && viewPan.drag_moved === true && dragEnded;

  // The click a browser fires after a drag must NOT open a decision.
  page.evaluate("clearSelection();");
  const clickId = ids0[0];
  cv.onclick({ clientX: coordsPan[clickId][0], clientY: coordsPan[clickId][1] });
  const dragClickSuppressed = page.evaluate("SELECTED_ID") === null &&
    (detail.style.display || "none") === "none";

  // A clean press+release+click still selects the point under the cursor.
  cv.dispatchEvent("mousedown", { clientX: coordsPan[clickId][0], clientY: coordsPan[clickId][1], button: 0 });
  cv.dispatchEvent("mouseup", {});
  cv.onclick({ clientX: coordsPan[clickId][0], clientY: coordsPan[clickId][1] });
  const cleanClickSelects = page.evaluate("SELECTED_ID") === clickId &&
    (detail.style.display || "none") === "block" &&
    (detail.innerHTML || "").includes(clickId);
  page.evaluate("clearSelection();");

  /* ---------- 7. relation edges follow the viewport transform ----------------- */
  const relation = page.evaluate(
    "(BUNDLE.relations&&BUNDLE.relations[0])?JSON.stringify(BUNDLE.relations[0]):'null'"
  );
  let relation_edges_follow_transform = true;
  let relationChecked = false;
  if (relation && relation !== "null") {
    const rel = JSON.parse(relation);
    page.evaluate(`showDetail(${JSON.stringify(rel.source)});`);
    const edgesPan = JSON.parse(page.evaluate("JSON.stringify(selectedRelationEdges())"));
    relationChecked = true;
    for (const e of edgesPan) {
      const a = coordsPan[e.source], b = coordsPan[e.target];
      if (!a || !b ||
          Math.abs(e.x1 - a[0]) > EPS || Math.abs(e.y1 - a[1]) > EPS ||
          Math.abs(e.x2 - b[0]) > EPS || Math.abs(e.y2 - b[1]) > EPS) {
        relation_edges_follow_transform = false;
      }
    }
    // Zoom in with the selection live: endpoints must track the transformed PTS.
    wheel(viewPan.cx, viewPan.cy, -100);
    const coordsZoomSel = coords();
    const edgesZoom = JSON.parse(page.evaluate("JSON.stringify(selectedRelationEdges())"));
    const afterZoomOk = edgesPan.length === edgesZoom.length &&
      edgesZoom.every((e) => {
        const a = coordsZoomSel[e.source], b = coordsZoomSel[e.target];
        return a && b &&
          Math.abs(e.x1 - a[0]) < EPS && Math.abs(e.y1 - a[1]) < EPS &&
          Math.abs(e.x2 - b[0]) < EPS && Math.abs(e.y2 - b[1]) < EPS;
      });
    if (!afterZoomOk) relation_edges_follow_transform = false;
  }

  /* ---------- 8. sub-threshold pointer jitter is not a pan -------------------- */
  page.evaluate("fit();clearSelection();hideTooltip();");
  cv.dispatchEvent("mousedown", { clientX: 400, clientY: 300, button: 0 });
  cv.dispatchEvent("mousemove", { clientX: 402, clientY: 300 }); // 2 < DRAG_THRESHOLD(4)
  const vJitter = viewer();
  cv.dispatchEvent("mouseup", {});
  const drag_threshold_prevents_jitter_pan =
    vJitter.ox === 0 && vJitter.oy === 0 && vJitter.drag_moved === false;

  /* ---------- 9. keyboard zoom keys (+ / - / 0) ------------------------------- */
  page.evaluate("fit();hideTooltip();clearSelection();");
  cv.dispatchEvent("keydown", { key: "+" });
  const vPlus = viewer();
  cv.dispatchEvent("keydown", { key: "-" });
  const vMinusBack = viewer();
  cv.dispatchEvent("keydown", { key: "0" });
  const vZero = viewer();
  cv.dispatchEvent("keydown", { key: "-" });
  const vMinus = viewer();
  cv.dispatchEvent("keydown", { key: "0" });
  const vZero2 = viewer();
  const keyboard_zoom_and_reset =
    vPlus.scale > 1 &&
    Math.abs(vMinusBack.scale - 1) < 1e-9 &&
    viewIdentity(vZero) &&
    vMinus.scale < 1 &&
    viewIdentity(vZero2);

  /* ---------- 10. a new bundle resets the viewport ---------------------------- */
  page.evaluate("fit();");
  wheel(viewFit.cx, viewFit.cy, -100);
  cv.dispatchEvent("mousedown", { clientX: 400, clientY: 300, button: 0 });
  cv.dispatchEvent("mousemove", { clientX: 440, clientY: 320 });
  cv.dispatchEvent("mouseup", {});
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const vNew = viewer();
  const coordsNew = coords();
  const new_bundle_resets_view = viewIdentity(vNew) && coordsClose(coordsNew, coords0, EPS);

  /* ---------- 11. display-only side relation ---------------------------------- */
  const snapAfter = bundleSnapshot();
  const geometry_identical = snapBefore === snapAfter;

  const invariants = {
    default_view_identity,
    default_coords_match_base_formula,
    wheel_zoom_changes_scale,
    zoom_anchors_cursor,
    zoom_scales_relative_distances,
    zoom_preserves_point_set,
    painted_strokes_on_transformed_points,
    hover_works_after_zoom,
    kb_after_zoom_ok,
    zoom_clamps_min,
    zoom_clamps_max,
    fit_resets_view,
    pan_shifts_points,
    pan_checked: panChecked,
    drag_click_suppressed: dragClickSuppressed,
    clean_click_still_selects: cleanClickSelects,
    relation_edges_follow_transform,
    drag_threshold_prevents_jitter_pan,
    keyboard_zoom_and_reset,
    new_bundle_resets_view,
    geometry_identical,
  };

  return {
    schema: "product-map-zoom-pan-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    n_clusters: nClusters,
    constants: { min_zoom: MIN_ZOOM, max_zoom: MAX_ZOOM, zoom_step: ZOOM_STEP },
    measurements: {
      max_formula_err: maxFormulaErr,
      anchor_id: anchorId,
      zoom_in_scale: scaleIn,
      anchor_err: anchorErr,
      max_distance_ratio_err: maxDistRatioErr,
      arc_strokes_checked: arcStrokes.length,
      pan_offset: { ox: viewPan.ox, oy: viewPan.oy },
      max_pan_err: maxPanErr,
      relation_checked: relationChecked,
      keyboard_scale_in: vPlus.scale,
      keyboard_scale_out: vMinus.scale,
      min_clamp_scale: vMin.scale,
      max_clamp_scale: vMax.scale,
    },
    states: {
      baseline: view0,
      zoomed: viewIn,
      panned: viewPan,
      fit: viewFit,
      new_bundle: vNew,
    },
    invariants,
    failed_invariants: Object.entries(invariants).filter(([, v]) => !v).map(([k]) => k),
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts the shipped page's zoom/pan viewport transform, cursor anchoring, clamp, fit reset, drag-vs-click and relation-edge tracking. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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
    console.error("usage: node product/map_zoom_pan_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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
