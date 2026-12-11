#!/usr/bin/env node
/* DOM-level probe for the query map's keyboard path.
 *
 *   node product/keyboard_map_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The map is the product's interaction surface (MVP §7/§9), but a canvas is
 * unreachable by keyboard and invisible to a screen reader unless the page
 * makes it so.  The shipped page now exposes the map as a focusable
 * application: arrows walk the DRAWN points in map order, Home/End jump, Enter
 * opens the same detail panel a click opens, Escape closes, and every move is
 * announced in the #kbdStatus live region.
 *
 * This probe boots the unmodified page in product/dom_shim.js and drives the
 * page's OWN keydown wiring through the shim's dispatchEvent -- it does not
 * call a predicate copy.  It records what the #tooltip, #kbdStatus and #detail
 * elements actually contain, and (through canvas_probe's recording context)
 * what the canvas actually strokes, so the focus ring is asserted as PAINTED,
 * not merely intended.  Display state only: geometry, ranks, cluster ids and
 * the bundle are byte-identical before and after the whole key sequence.
 *
 * It makes no retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const KEY_RING = "#17191f";
const KEY_RING_BG = "#ffffff";

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("keyboard_map_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  const tooltip = page.registry.get("tooltip");
  const detail = page.registry.get("detail");
  const kbdStatus = page.registry.get("kbdStatus");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!tooltip) throw new Error("query.html exposes no #tooltip element to the dom_shim");
  if (!detail) throw new Error("query.html exposes no #detail panel to the dom_shim");
  if (!kbdStatus) throw new Error("query.html exposes no #kbdStatus live region to the dom_shim");
  /* Patch ONLY the context acquisition, before the inline page script binds it. */
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const ids = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
  if (!ids.length) throw new Error("the fixture bundle renders no points");

  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank,d.counter_status]).sort())"
    );
  const before = snapshot();

  function key(k) {
    cv.dispatchEvent("keydown", { key: k });
  }
  function read() {
    return {
      key_id: page.evaluate("KEY_ID"),
      selected_id: page.evaluate("SELECTED_ID"),
      tooltip_display: tooltip.style.display || "none",
      tooltip_visible: (tooltip.style.display || "none") === "block",
      tooltip_html: tooltip.innerHTML || "",
      status_text: kbdStatus.textContent || "",
      detail_display: detail.style.display || "none",
      detail_html: detail.innerHTML || "",
    };
  }

  const states = {};
  page.evaluate("hideTooltip();draw();");
  states.baseline = read();

  key("ArrowRight");
  states.first = read();
  key("ArrowRight");
  states.second = read();
  key("ArrowLeft");
  states.back = read();
  key("End");
  states.last = read();
  key("Home");
  states.home = read();

  /* The focus ring must be PAINTED around the focused point at its own radius,
     in both tones, not just claimed by a predicate. */
  const pos = JSON.parse(
    page.evaluate("(function(){const p=PTS[0];return JSON.stringify({x:p._px,y:p._py,r:p.counter_status==='cited'?7:5})})()")
  );
  ctx.reset();
  key("ArrowRight");
  key("ArrowLeft");
  const strokes = ctx.ops.filter((op) => op.kind === "stroke" && op.r != null);
  const ringAt = (style) =>
    strokes.filter(
      (op) => op.strokeStyle === style && op.r === pos.r + 6.5 && op.x === pos.x && op.y === pos.y
    ).length;
  states.ring = { dark: ringAt(KEY_RING), background: ringAt(KEY_RING_BG), radius: pos.r + 6.5 };

  /* Enter opens the same panel a click opens. */
  key("Enter");
  states.enter = read();
  /* Escape closes the panel and drops the cursor. */
  key("Escape");
  states.escape = read();

  /* A filter that removes the focused point must drop the cursor rather than
     leave a ring/announcement naming a decision that is no longer drawn. */
  key("Home");
  page.evaluate("document.getElementById('filter').value='__no_such_decision__';draw();");
  states.filtered_out = read();
  page.evaluate("document.getElementById('filter').value='';draw();");

  const after = snapshot();
  const geometryIdentical = before === after;

  const invariants = {
    no_cursor_before_keys: states.baseline.key_id === null && states.baseline.tooltip_visible === false,
    arrow_right_focuses_first: states.first.key_id === ids[0],
    arrow_right_advances: states.second.key_id === ids[1],
    arrow_left_returns: states.back.key_id === ids[0],
    end_focuses_last: states.last.key_id === ids[ids.length - 1],
    home_focuses_first: states.home.key_id === ids[0],
    tooltip_follows_keyboard:
      states.first.tooltip_visible === true && states.first.tooltip_html.includes(ids[0]),
    move_is_announced:
      states.first.status_text.includes(ids[0]) && states.first.status_text.includes("1 / " + ids.length),
    focus_ring_painted: states.ring.dark === 1 && states.ring.background === 1,
    enter_opens_detail:
      states.enter.selected_id === ids[0] &&
      states.enter.detail_display === "block" &&
      states.enter.detail_html.includes(ids[0]),
    escape_closes:
      states.escape.key_id === null &&
      states.escape.selected_id === null &&
      states.escape.tooltip_visible === false,
    filter_change_drops_stale_cursor:
      states.filtered_out.key_id === null && states.filtered_out.tooltip_visible === false,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-keyboard-map-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_points: ids.length,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page does on real keydown events from an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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
    console.error("usage: node product/keyboard_map_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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
