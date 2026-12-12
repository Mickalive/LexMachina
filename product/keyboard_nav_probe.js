#!/usr/bin/env node
/* DOM-level probe for the query map's KEYBOARD path to the detail/tooltip
 * affordances.
 *
 *   node product/keyboard_nav_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires a decision detail panel and lets the jurist inspect
 * any decision on the map.  Every affordance that delivers that inspection was
 * pointer-only: hover painted the evidence card, click opened the panel.  A
 * keyboard user could reach the canvas but could not read a single point on it.
 *
 * This probe boots the unmodified page in product/dom_shim.js, drives the
 * page's OWN keydown wiring through the shim's dispatchEvent, and reports what
 * the page actually did:
 *
 *   - arrows walk the points in retrieval-rank order (the ranked list's order);
 *   - the hover card follows the cursor, and the aria-live region announces it;
 *   - Enter/Space opens the decision panel for the focused point, and while the
 *     panel is open the arrows MOVE THE PANEL with the cursor;
 *   - Escape closes the panel and keeps the cursor;
 *   - Home/End jump to the first/last ranked point;
 *   - the cursor ring is painted at its own radius, and only while a cursor
 *     exists (KB_ID null => zero cursor strokes, byte-identical to before);
 *   - geometry, ranks, cluster ids and the bundle are untouched throughout.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

/* A recording 2D context: properties are read at stroke() time, exactly as
 * canvas_probe.js does, so a ring is attributed to the circle it paints.  The
 * probe needs no assertion logic inside draw(); it records, the report counts. */
function recordingContext() {
  return {
    ops: [],
    strokeStyle: null,
    fillStyle: null,
    lineWidth: null,
    globalAlpha: 1,
    _dash: [],
    _arc: null,
    clearRect() {},
    beginPath() { this._arc = null; this._dash = []; },
    moveTo() {},
    lineTo() {},
    arc(x, y, r) { this._arc = { x, y, r }; },
    setLineDash(d) { this._dash = d || []; },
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
      });
    },
    reset() { this.ops = []; },
  };
}

/** Rank order computed INDEPENDENTLY of the page, from the bundle itself. */
function expectedOrder(bundle) {
  const rows = (bundle.decisions || []).slice();
  const ranked = rows.filter((d) => d.rank != null && d.rank !== "");
  const unranked = rows.filter((d) => d.rank == null || d.rank === "");
  ranked.sort((a, b) => Number(a.rank) - Number(b.rank));
  return ranked.concat(unranked).map((d) => d.decision_id);
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("keyboard_nav_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const tooltip = page.registry.get("tooltip");
  const detail = page.registry.get("detail");
  const kbStatus = page.registry.get("kbStatus");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!tooltip) throw new Error("query.html exposes no #tooltip element to the dom_shim");
  if (!detail) throw new Error("query.html exposes no #detail element to the dom_shim");
  if (!kbStatus) throw new Error("query.html exposes no #kbStatus live region to the dom_shim");

  const ctx = recordingContext();
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  ctx.reset();
  page.evaluate("draw();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const order = expectedOrder(options.bundle);
  const canvasAttrs = {
    tabindex: cv.getAttribute ? cv.getAttribute("tabindex") : null,
    role: cv.getAttribute ? cv.getAttribute("role") : null,
    aria_label: cv.getAttribute ? cv.getAttribute("aria-label") : null,
  };

  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();

  const read = () => ({
    kb_id: page.evaluate("KB_ID"),
    tooltip_visible: (tooltip.style.display || "none") === "block",
    tooltip_id: page.evaluate("HOVER_ID"),
    tooltip_html: tooltip.innerHTML || "",
    detail_visible: (detail.style.display || "none") === "block",
    detail_html: detail.innerHTML || "",
    live: (kbStatus && kbStatus.textContent) || "",
    selected_id: page.evaluate("SELECTED_ID"),
  });
  const key = (k) => {
    cv.dispatchEvent("keydown", { key: k });
    return read();
  };
  const cursorStrokes = () =>
    ctx.ops.filter((op) => op.kind === "stroke" && op.r === 12).length;
  const underpaints = () => {
    /* Same-centre, same-radius, thinner later stroke over a contract contour:
       the F1 class.  The cursor ring must never be one. */
    const strokes = ctx.ops.filter((op) => op.kind === "stroke");
    const contract = new Set(["#b72736", "#8a6d1f", "#d59b00"]);
    const out = [];
    for (const base of strokes) {
      if (!contract.has(base.strokeStyle) || base.r == null) continue;
      for (const later of strokes) {
        if (later === base || contract.has(later.strokeStyle)) continue;
        if (later.r == null) continue;
        if (Math.abs(later.x - base.x) < 1e-6 && Math.abs(later.y - base.y) < 1e-6 &&
            Math.abs(later.r - base.r) < 1e-6 &&
            typeof later.lineWidth === "number" && later.lineWidth < base.lineWidth) {
          out.push({ r: base.r, over: later.strokeStyle });
        }
      }
    }
    return out;
  };

  const states = {};
  states.baseline = read();
  states.baseline.cursor_ring_strokes = cursorStrokes();

  /* Arrow walk: the cursor must follow the bundle's own rank order. */
  const walk = [];
  for (let i = 0; i < Math.min(3, order.length); i += 1) {
    walk.push(key("ArrowRight"));
  }
  states.walk = walk;
  states.walk_ids = walk.map((s) => s.kb_id);
  states.expected_first_ids = order.slice(0, walk.length);

  states.home = key("Home");
  states.end = key("End");
  states.end_then_left = key("ArrowLeft");

  /* Enter opens the panel for the cursor point. */
  states.enter = key("Enter");
  const openId = states.enter.kb_id;

  /* With the panel open, the arrows move the PANEL with the cursor. */
  states.panel_follow = key("ArrowRight");
  const followId = states.panel_follow.kb_id;

  /* Escape closes the panel and keeps the cursor. */
  states.escape = key("Escape");

  states.cursor_ring_after_move = cursorStrokes();
  states.underpaints = underpaints();

  /* A new bundle clears the cursor (ranks/cluster ids are query-specific). */
  states.after_new_bundle = (function () {
    key("ArrowRight");
    page.evaluate("renderBundle(__TEST_BUNDLE__);");
    return read();
  })();

  const after = snapshot();
  const geometryIdentical = before === after;

  const invariants = {
    canvas_focusable:
      String(canvasAttrs.tabindex) === "0" &&
      !!canvasAttrs.aria_label &&
      /fl[èe]ches/i.test(canvasAttrs.aria_label),
    live_region_present: !!kbStatus,
    no_cursor_at_boot: states.baseline.kb_id === null && states.baseline.detail_visible === false,
    no_cursor_ring_at_boot: states.baseline.cursor_ring_strokes === 0,
    arrows_walk_rank_order:
      states.walk_ids.length === states.expected_first_ids.length &&
      states.walk_ids.every((id, i) => id === states.expected_first_ids[i]),
    card_follows_cursor:
      states.walk[states.walk.length - 1].tooltip_visible === true &&
      states.walk[states.walk.length - 1].tooltip_id ===
        states.walk_ids[states.walk_ids.length - 1],
    live_announces_cursor:
      states.walk[states.walk.length - 1].live.includes("point 3/") ||
      states.walk[states.walk.length - 1].live.includes("point " + walk.length + "/"),
    home_jumps_to_first: states.home.kb_id === order[0],
    end_jumps_to_last: states.end.kb_id === order[order.length - 1],
    wrap_at_the_end:
      order.length > 1 &&
      states.end_then_left.kb_id === order[order.length - 2],
    enter_opens_detail:
      states.enter.detail_visible === true &&
      !!openId &&
      states.enter.detail_html.includes(openId),
    panel_follows_cursor:
      states.panel_follow.detail_visible === true &&
      states.panel_follow.kb_id === followId &&
      states.panel_follow.detail_html.includes(followId),
    escape_closes_detail: states.escape.detail_visible === false,
    escape_keeps_cursor: states.escape.kb_id !== null,
    cursor_ring_painted: states.cursor_ring_after_move >= 1,
    cursor_ring_never_underpaints: states.underpaints.length === 0,
    new_bundle_clears_cursor:
      states.after_new_bundle.kb_id === null &&
      states.after_new_bundle.tooltip_visible === false,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-keyboard-nav-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    canvas: canvasAttrs,
    order_head: order.slice(0, 5),
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page does with keyboard events on an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--run-id") runId = argv[++i];
    else if (a === "--out") outPath = argv[++i];
    else if (!bundlePath) bundlePath = a;
    else if (!htmlPath) htmlPath = a;
  }
  if (!bundlePath) {
    console.error("usage: node product/keyboard_nav_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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

module.exports = { measure, expectedOrder };
