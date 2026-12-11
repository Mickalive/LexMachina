#!/usr/bin/env node
/* Canvas/keyboard probe for the query map's keyboard traversal.
 *
 *   node product/map_keyboard_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The map is the product's primary evidence view, but before this delta it was
 * mouse-only: a jurist who cannot use a pointing device could not reach a point,
 * read its preview, or open its detail panel.  The shipped page now makes the
 * canvas focusable and walks the map with the Arrow keys, using the SAME hover
 * preview, with Enter to open the detail panel and Escape to close it.
 *
 * This probe boots the unmodified page in product/dom_shim.js, fires the page's
 * own cv.onfocus / cv.onkeydown handlers, and reports:
 *
 *   - nothing is focused and no preview is shown before focus;
 *   - focus starts on the best-ranked visible point and previews it;
 *   - Arrow keys move to a point in the SAME half-plane as the arrow (right
 *     really moves right on the map) and the preview follows;
 *   - Enter opens the detail panel for the focused point and dismisses the
 *     preview; Escape closes it;
 *   - geometry is byte-identical throughout (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function points(page) {
  return JSON.parse(
    page.evaluate(`JSON.stringify(PTS.map(p=>({
      id:p.decision_id,x:p._px,y:p._py,rank:p.rank,cluster_id:p.cluster_id
    })))`)
  );
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function uiState(page) {
  return JSON.parse(
    page.evaluate(`JSON.stringify({
      cursor:(window.__LEX_KEYBOARD__?window.__LEX_KEYBOARD__.current():
        (typeof KEY_ID!=="undefined"?KEY_ID:null)),
      tip_display:(document.getElementById('hoverTip')&&document.getElementById('hoverTip').style.display)||"none",
      tip_html:document.getElementById('hoverTip')?document.getElementById('hoverTip').innerHTML:"",
      selected:(typeof SELECTED_ID!=="undefined")?SELECTED_ID:null,
      detail_display:(document.getElementById('detail')&&document.getElementById('detail').style.display)||"none",
      detail_html:document.getElementById('detail')?document.getElementById('detail').innerHTML:"",
    })`)
  );
}

function key(page, name) {
  page.evaluate(
    `document.getElementById('cv').onkeydown({key:${JSON.stringify(name)},preventDefault:function(){}});`
  );
  return uiState(page);
}

function focusCanvas(page) {
  page.evaluate("document.getElementById('cv').onfocus();");
  return uiState(page);
}

function pointById(pts, id) {
  return pts.find((p) => p.id === id) || null;
}

/** Anchor for a direction test: a point that has at least one other point with
 *  a real component (>2 px) along that arrow.  Among those, take the one closest
 *  to the centroid for stability.  Using a per-direction anchor keeps the probe
 *  honest even when the layout is a thin band (no single point need neighbour
 *  all four ways). */
function anchorForDirection(pts, dx, dy, margin) {
  const m = margin == null ? 2 : margin;
  const has = (p) => pts.some((q) => q.id !== p.id && (q.x - p.x) * dx + (q.y - p.y) * dy > m);
  const candidates = pts.filter(has);
  const pool = candidates.length ? candidates : pts;
  const cx = pool.reduce((s, p) => s + p.x, 0) / pool.length;
  const cy = pool.reduce((s, p) => s + p.y, 0) / pool.length;
  let best = pool[0], bestD = Infinity;
  for (const p of pool) {
    const d = (p.x - cx) ** 2 + (p.y - cy) ** 2;
    if (d < bestD) { bestD = d; best = p; }
  }
  return best;
}

function setCursor(page, id) {
  page.evaluate(
    `(function(){KEY_ID=${JSON.stringify(id)};showHover(PTS.find(p=>p.decision_id===KEY_ID));draw()})()`
  );
  return uiState(page);
}

const DIRS = [
  { key: "ArrowRight", dx: 1, dy: 0 },
  { key: "ArrowLeft", dx: -1, dy: 0 },
  { key: "ArrowDown", dx: 0, dy: 1 },
  { key: "ArrowUp", dx: 0, dy: -1 },
];

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("map_keyboard_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const before = geometry(page);
  const pts = points(page);
  const initial = uiState(page);

  if (!pts.length) {
    return { n_decisions: 0, skipped: "map has no points", invariants: { map_has_points: false } };
  }

  const focused = focusCanvas(page);
  const focusPoint = pointById(pts, focused.cursor);
  const minRank = Math.min(
    ...pts.map((p) => {
      const n = Number(p.rank);
      return Number.isFinite(n) ? n : Infinity;
    })
  );

  const moves = [];
  for (const dir of DIRS) {
    const anchor = anchorForDirection(pts, dir.dx, dir.dy, 2);
    const start = setCursor(page, anchor.id);
    const startPoint = pointById(pts, start.cursor) || anchor;
    const after = key(page, dir.key);
    const movedPoint = pointById(pts, after.cursor);
    const axisDelta = dir.dx !== 0
      ? (movedPoint ? movedPoint.x - startPoint.x : 0)
      : (movedPoint ? movedPoint.y - startPoint.y : 0);
    const expectedSign = dir.dx !== 0 ? dir.dx : dir.dy;
    moves.push({
      key: dir.key,
      from: startPoint.id,
      to: after.cursor,
      moved: !!movedPoint && after.cursor !== startPoint.id,
      axis_delta: axisDelta,
      right_half_plane: !!movedPoint && Math.sign(axisDelta) === expectedSign,
      tip_display: after.tip_display,
      tip_mentions_target: !!(after.tip_html || "").includes(after.cursor || "__none__"),
    });
  }

  /* Enter/Escape from the focused (best-ranked) point. */
  const activateTarget = focusPoint || pts[0];
  setCursor(page, activateTarget.id);
  const activated = key(page, "Enter");
  const cancelled = key(page, "Escape");

  const afterGeom = geometry(page);

  const htmlHas = (state, needle) =>
    state && typeof state.tip_html === "string" && state.tip_html.indexOf(needle) >= 0;

  return {
    n_decisions: pts.length,
    n_focusable_points: pts.length,
    initial: { cursor: initial.cursor, tip_display: initial.tip_display, selected: initial.selected },
    focus: {
      cursor: focused.cursor,
      tip_display: focused.tip_display,
      mentions_id: htmlHas(focused, focused.cursor || "__none__"),
      mentions_cluster: focusPoint ? htmlHas(focused, "C" + focusPoint.cluster_id) : false,
      rank: focusPoint ? focusPoint.rank : null,
      is_best_rank: !!focusPoint && Number(focusPoint.rank) === minRank,
    },
    activate_target: { id: activateTarget.id, x: activateTarget.x, y: activateTarget.y },
    moves,
    activated: {
      cursor: activated.cursor,
      selected: activated.selected,
      detail_display: activated.detail_display,
      tip_display: activated.tip_display,
      detail_mentions_id: !!(activated.detail_html || "").includes(activateTarget.id),
    },
    cancelled: {
      cursor: cancelled.cursor,
      selected: cancelled.selected,
      detail_display: cancelled.detail_display,
    },
    geometry_identical: before === afterGeom,
    invariants: {
      map_has_points: pts.length > 0,
      cursor_and_preview_hidden_at_start:
        initial.cursor === null && initial.tip_display === "none",
      focus_previews_best_ranked_point:
        !!focusPoint &&
        focused.cursor === focusPoint.id &&
        focused.tip_display === "block" &&
        htmlHas(focused, focusPoint.id) &&
        htmlHas(focused, "C" + focusPoint.cluster_id),
      focus_starts_at_best_rank: !!focusPoint && Number(focusPoint.rank) === minRank,
      arrow_keys_move_in_arrow_direction:
        moves.length === 4 && moves.every((m) => m.moved && m.right_half_plane),
      arrow_preview_follows_cursor:
        moves.length === 4 && moves.every((m) => m.tip_display === "block" && m.tip_mentions_target),
      enter_opens_focused_detail_and_dismisses_preview:
        activated.selected === activateTarget.id &&
        activated.detail_display === "block" &&
        activated.tip_display === "none" &&
        (activated.detail_html || "").includes(activateTarget.id),
      escape_closes_detail:
        cancelled.selected === null && cancelled.detail_display !== "block",
      geometry_identical: before === afterGeom,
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
    console.error("usage: node product/map_keyboard_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-map-keyboard-probe/1";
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
    console.error("map keyboard probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
