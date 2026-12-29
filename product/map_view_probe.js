#!/usr/bin/env node
/* Probe for query-map navigation: wheel zoom about the cursor, drag pan,
 * keyboard zoom, and the "Ajuster"/0 reset back to the fit view.
 *
 *   node product/map_view_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The query map ships 100-300 decisions into one fixed fit view. Overlapping
 * points, small branches and tight clusters cannot be separated by hover or by
 * a cluster focus alone, so the map could not be *inspected* — which is the
 * whole reason the product shows a map instead of a ranked list (MVP §7).
 * Cycle 52555887737 adds navigation as DISPLAY state only: VIEW (scale/ox/oy)
 * on top of the untouched fit geometry.
 *
 * This probe boots the unmodified page in product/dom_shim.js and drives the
 * page's own event wiring (wheel / mousedown / mousemove / mouseleave /
 * keydown / onclick / fit). It asserts:
 *   - the default view is the LEGACY fit view, point for point (the identity
 *     branch of screenPos must be byte-for-byte the pre-navigation formula, so
 *     every accepted probe keeps measuring what it measured);
 *   - a wheel tick scales the view up and leaves the point under the cursor
 *     exactly where it was (zoom about the cursor, not about the canvas);
 *   - a drag translates EVERY drawn point by the same screen delta;
 *   - a hover-driven mousemove (no button down) never moves the view;
 *   - a drag is not a click (no detail panel opens) while a plain click still
 *     opens the same detail panel it always did;
 *   - keyboard +/- zooms and 0 restores the fit view;
 *   - bundle geometry (x/y/cluster_id/rank/decision_id) is byte-identical
 *     before and after the whole zoom/pan/reset cycle.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const PAD = 46;

function noop() {}

function positions(page) {
  return JSON.parse(
    page.evaluate("JSON.stringify(PTS.map(p=>({id:p.decision_id,x:p._px,y:p._py})))")
  );
}

function view(page) {
  return JSON.parse(page.evaluate("JSON.stringify({scale:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy})"));
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
  );
}

function maxDev(a, b) {
  if (a.length !== b.length) return Infinity;
  let worst = 0;
  for (let i = 0; i < a.length; i += 1) {
    worst = Math.max(worst, Math.abs(a[i].x - b[i].x), Math.abs(a[i].y - b[i].y));
    if (a[i].id !== b[i].id) return Infinity;
  }
  return worst;
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("map_view_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });

  const ctx = {
    clearRect: noop, beginPath: noop, arc: noop, fill: noop, stroke: noop,
    moveTo: noop, lineTo: noop, setLineDash: noop, fillText: noop,
    measureText: () => ({ width: 0 }),
    globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
  };
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 900, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const w = page.evaluate("cv.width");
  const h = page.evaluate("cv.height");
  const legacy = (p, x, y) => ({
    x: PAD + ((x + 1) / 2) * (w - 2 * PAD),
    y: PAD + (1 - (y + 1) / 2) * (h - 2 * PAD),
  });
  const expectedDefault = (JSON.parse(page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>({id:d.decision_id,x:d.x,y:d.y})))"
  ))).map((d) => ({ id: d.id, ...legacy(d, d.x, d.y) }));

  const beforeGeometry = geometry(page);
  const base = positions(page);
  const baseView = view(page);

  /* 1. The default view IS the legacy fit view: identity must be exact, not
     merely close, or every accepted ring-stroke/probe measurement drifts. */
  const defaultDeviation = maxDev(base, expectedDefault);
  const defaultViewMatchesLegacy =
    baseView.scale === 1 && baseView.ox === 0 && baseView.oy === 0 &&
    defaultDeviation < 1e-9 && base.length === expectedDefault.length;

  /* 2. Wheel zoom anchored on a point: the anchor must not move. */
  const anchor = base[Math.floor(base.length / 2)] || base[0] || null;
  let scaleAfterWheel = baseView.scale;
  let anchorDrift = 0;
  if (anchor) {
    cv.dispatchEvent("wheel", { clientX: anchor.x, clientY: anchor.y, deltaY: -100 });
    const after = positions(page);
    const moved = after.find((p) => p.id === anchor.id) || { x: NaN, y: NaN };
    scaleAfterWheel = view(page).scale;
    anchorDrift = Math.max(Math.abs(moved.x - anchor.x), Math.abs(moved.y - anchor.y));
  }
  const wheelZoomScalesUp = !!anchor && scaleAfterWheel > baseView.scale;
  const wheelZoomAnchorsCursor = !!anchor && anchorDrift < 1e-6;

  /* 3. Drag pan: every point moves by the same screen delta, and only then. */
  const beforePan = positions(page);
  const panFrom = { x: 200, y: 200 };
  const panTo = { x: 250, y: 230 };
  cv.dispatchEvent("mousedown", { clientX: panFrom.x, clientY: panFrom.y });
  cv.dispatchEvent("mousemove", { clientX: panTo.x, clientY: panTo.y });
  const afterPan = positions(page);
  const dx = panTo.x - panFrom.x;
  const dy = panTo.y - panFrom.y;
  const panDrift = maxDev(
    afterPan,
    beforePan.map((p) => ({ id: p.id, x: p.x + dx, y: p.y + dy }))
  );
  const panUniform = beforePan.length > 0 && panDrift < 1e-6 && panDrift !== Infinity;
  const viewMoved = view(page);

  /* The drag ends the way a real one can: the pointer leaves the canvas. */
  cv.dispatchEvent("mouseleave", {});

  /* 4. Hover never pans: a mousemove with no button down must be a no-op. */
  const beforeHover = positions(page);
  cv.dispatchEvent("mousemove", { clientX: 500, clientY: 400 });
  const hoverDrift = maxDev(positions(page), beforeHover);
  const hoverDoesNotPan = hoverDrift < 1e-9;

  /* 5. A drag is not a click; a plain click still opens the detail panel. */
  cv.dispatchEvent("mousedown", { clientX: 300, clientY: 300 });
  cv.dispatchEvent("mousemove", { clientX: 360, clientY: 340 });
  cv.dispatchEvent("mouseleave", {});
  const dragTarget = positions(page)[0] || null;
  if (dragTarget) cv.onclick({ clientX: dragTarget.x, clientY: dragTarget.y });
  const dragSuppressed =
    page.evaluate("SELECTED_ID") === null &&
    page.evaluate("(document.getElementById('detail').style.display||'none')") !== "block";
  cv.onclick({ clientX: dragTarget ? dragTarget.x : 0, clientY: dragTarget ? dragTarget.y : 0 });
  const plainClickSelects =
    !!dragTarget && page.evaluate("SELECTED_ID") === dragTarget.id;

  /* 6. Keyboard zoom in, 0 back to the fit view. */
  cv.dispatchEvent("keydown", { key: "+" });
  const scaleAfterKey = view(page).scale;
  cv.dispatchEvent("keydown", { key: "0" });
  const afterReset = positions(page);
  const resetView = view(page);
  const keyboardZoomAndReset =
    scaleAfterKey > scaleAfterWheel &&
    resetView.scale === 1 && resetView.ox === 0 && resetView.oy === 0 &&
    maxDev(afterReset, expectedDefault) < 1e-9;

  /* 7. Explicit "Ajuster" reset as well (button path). */
  page.evaluate("fit();");
  const fitView = view(page);
  const fitRestoresDefaultView =
    fitView.scale === 1 && fitView.ox === 0 && fitView.oy === 0 &&
    maxDev(positions(page), expectedDefault) < 1e-9;

  const afterGeometry = geometry(page);
  const geometryIdentical = beforeGeometry === afterGeometry;

  const invariants = {
    default_view_matches_legacy: defaultViewMatchesLegacy,
    wheel_zoom_scales_up: wheelZoomScalesUp,
    wheel_zoom_anchors_cursor: wheelZoomAnchorsCursor,
    pan_translates_every_point: panUniform,
    hover_does_not_pan: hoverDoesNotPan,
    drag_is_not_a_click: dragSuppressed,
    plain_click_still_selects: plainClickSelects,
    keyboard_zoom_and_reset: keyboardZoomAndReset,
    fit_restores_default_view: fitRestoresDefaultView,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-map-view-probe/1",
    n_points: base.length,
    canvas: { width: w, height: h, pad: PAD },
    default_view_deviation_px: defaultDeviation,
    scale_after_wheel: scaleAfterWheel,
    cursor_anchor_drift_px: anchorDrift,
    pan_delta: { dx, dy },
    pan_max_deviation_px: panDrift,
    hover_max_deviation_px: hoverDrift,
    scale_after_keyboard_zoom: scaleAfterKey,
    view_after_reset: resetView,
    bundle_geometry_identical: geometryIdentical,
    invariants,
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
    console.error("usage: node product/map_view_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const failed = Object.entries(report.invariants).filter(([, ok]) => !ok).map(([k]) => k);
  report.pass = failed.length === 0;
  report.failed_invariants = failed;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
  if (!report.pass) process.exitCode = 1;
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("map view probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
