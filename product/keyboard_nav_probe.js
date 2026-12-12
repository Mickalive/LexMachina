#!/usr/bin/env node
/* DOM-level probe for the query map's keyboard path (FAST-MVP accessibility).
 *
 *   node product/keyboard_nav_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The map's detail panel and evidence preview were reachable only with a
 * mouse (hover + click).  The shipped page now makes the canvas a keyboard
 * stop: arrows walk the drawn points, the focused point gets the SAME preview
 * card, and Enter opens the SAME decision panel a click opens.  A jurist who
 * cannot or does not use a mouse must not lose the audit affordances the
 * product exists for.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, patches only
 * the `cv.getContext("2d")` acquisition with a recording context (the
 * canvas_probe.js trick), and drives the page's OWN keydown wiring through
 * the shim's dispatchEvent.  It proves:
 *
 *   - the canvas is a keyboard stop (tabindex) and the legend documents the
 *     keys;
 *   - ArrowRight/ArrowLeft walk the points in map order and wrap;
 *   - the focused point gets a real focus-ring stroke from the page's own
 *     draw() and the SAME preview card hover gives;
 *   - Enter opens the same detail panel a click opens; Escape unwinds one
 *     layer at a time (panel first, then the focus card);
 *   - the accepted hover contract still holds after keyboard usage;
 *   - a new bundle resets keyboard focus; geometry is byte-identical
 *     throughout (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

/* Contract colour of the keyboard focus ring, verbatim from query.html. */
const KB_RING = "#17191f";

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("keyboard_nav_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const tooltip = page.registry.get("tooltip");
  const detail = page.registry.get("detail");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!tooltip) throw new Error("query.html exposes no #tooltip element to the dom_shim");
  if (!detail) throw new Error("query.html exposes no #detail element to the dom_shim");

  /* Patch ONLY the context acquisition, before the inline page script evaluates
   * `const cv=..., ctx=cv.getContext("2d")`.  draw() itself is untouched. */
  const recording = recordingContext();
  cv.getContext = () => recording;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");
  const order = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
  if (!order.length) throw new Error("fixture bundle drew no points to walk");

  /* Display-only invariant: identity, geometry, rank and cluster must survive a
   * full keyboard cycle untouched. */
  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();

  /* One verified-counter point and one plain point, for the hover contract leg. */
  const picks = JSON.parse(
    page.evaluate(`(function(){
      const ds=BUNDLE.decisions||[];
      const nonCounter=ds.filter(d=>!(d.counter_status&&!["none","cited","supporting-candidate","context","unclassified"].includes(d.counter_status)));
      const counter=ds.find(d=>d.counter_evidence_verified===true&&String(d.counter_evidence||"").trim());
      const plain=nonCounter.find(d=>String(d.snippet||"").trim())||nonCounter[0];
      return JSON.stringify({
        counter:counter?counter.decision_id:null,
        plain:plain?plain.decision_id:null
      });
    })()`)
  );

  function screenOf(id) {
    if (!id) return null;
    return JSON.parse(
      page.evaluate(`(function(){
        const p=PTS.find(p=>p.decision_id===${JSON.stringify(id)});
        return p?JSON.stringify({x:p._px,y:p._py}):"null";
      })()`)
    );
  }

  function readCard() {
    return {
      display: tooltip.style.display || "none",
      visible: (tooltip.style.display || "none") === "block",
      decision_id: page.evaluate("HOVER_ID||KB_ID"),
      html: tooltip.innerHTML || "",
    };
  }

  function readDetail() {
    return {
      display: detail.style.display || "none",
      visible: (detail.style.display || "none") === "block",
      selected_id: page.evaluate("SELECTED_ID"),
      html: detail.innerHTML || "",
    };
  }

  function key(k) {
    cv.dispatchEvent("keydown", { key: k });
  }

  function kbId() {
    return page.evaluate("KB_ID");
  }

  function kbStrokes() {
    return recording.ops.filter((op) => op.kind === "stroke" && op.strokeStyle === KB_RING);
  }

  const states = {};

  /* Baseline: nothing focused, no card, no panel. */
  page.evaluate("hideTooltip();draw();");
  states.baseline = {
    card: readCard(),
    detail: readDetail(),
    kb_id: kbId(),
  };

  /* Discoverability: the canvas must be a keyboard stop and the legend must
   * document the keys, or a jurist will never find the path. */
  states.focusable = {
    canvas_tabindex: /<canvas id="cv" tabindex="0"/.test(html),
    legend_documents_keys: /clavier\s*:/.test(html) && /Entrée ouvrir/.test(html),
  };

  /* First arrow: focus lands on the first drawn point with the full preview. */
  recording.reset();
  key("ArrowRight");
  states.arrow_first = {
    kb_id: kbId(),
    card: readCard(),
    status: page.evaluate("document.getElementById('status').innerHTML||''"),
    ring_strokes: kbStrokes().map((op) => ({ r: op.r, x: op.x, y: op.y, lineWidth: op.lineWidth })),
    expected_id: order[0],
  };
  states.arrow_first.has_id = states.arrow_first.card.html.includes(order[0]);
  states.arrow_first.has_rank = states.arrow_first.card.html.includes("rang ");

  /* Traverse forward, step back, and wrap past the first point to the last. */
  key("ArrowRight");
  states.arrow_second = { kb_id: kbId(), expected_id: order[1] };
  key("ArrowLeft");
  states.arrow_back = { kb_id: kbId(), expected_id: order[0] };
  key("ArrowLeft");
  states.arrow_wrap = { kb_id: kbId(), expected_id: order[order.length - 1] };
  key("End");
  states.end_key = { kb_id: kbId(), expected_id: order[order.length - 1] };
  key("Home");
  states.home_key = { kb_id: kbId(), expected_id: order[0] };

  /* Enter opens the SAME detail panel a click opens (showDetail). */
  const focused = kbId();
  key("Enter");
  states.enter_opens = Object.assign(readDetail(), {
    focused_id: focused,
    has_id: !!(focused && (detail.innerHTML || "").includes(focused)),
    has_source_link: (detail.innerHTML || "").includes("Ouvrir la source"),
  });

  /* Escape unwinds one layer: the open panel closes first, the focus stays. */
  key("Escape");
  states.escape_panel = {
    detail: readDetail(),
    kb_id: kbId(),
    card: readCard(),
    focused_id: focused,
  };
  /* ...then a second Escape drops the focus card itself. */
  key("Escape");
  states.escape_focus = {
    detail: readDetail(),
    kb_id: kbId(),
    card: readCard(),
  };

  /* The accepted hover contract must still hold after keyboard usage. */
  const counterPos = screenOf(picks.counter);
  if (counterPos) {
    cv.dispatchEvent("mousemove", { clientX: counterPos.x, clientY: counterPos.y });
    states.hover_after = readCard();
    states.hover_after.has_id = !!(
      picks.counter && states.hover_after.html.includes(picks.counter)
    );
    cv.dispatchEvent("mouseleave", {});
    states.mouseleave = readCard();
  }

  /* A new bundle resets keyboard focus, the card and the ring. */
  key("ArrowRight");
  const focusedBeforeBundle = kbId();
  recording.reset();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  states.new_bundle = {
    kb_id: kbId(),
    card: readCard(),
    focused_before: focusedBeforeBundle,
    ring_strokes_after_reset: kbStrokes().length,
  };

  const after = snapshot();
  const geometryIdentical = before === after;

  const ring = states.arrow_first.ring_strokes || [];
  const expectedPos = screenOf(order[0]);
  const ringAtFocus = ring.find(
    (op) =>
      expectedPos &&
      typeof op.x === "number" &&
      Math.abs(op.x - expectedPos.x) < 1e-6 &&
      Math.abs(op.y - expectedPos.y) < 1e-6 &&
      op.r === 11.5
  );

  const invariants = {
    canvas_focusable: states.focusable.canvas_tabindex === true,
    legend_documents_keys: states.focusable.legend_documents_keys === true,
    kb_arrow_focuses_first_point:
      states.arrow_first.kb_id === order[0] &&
      states.arrow_first.card.visible === true &&
      states.arrow_first.has_id === true &&
      states.arrow_first.has_rank === true,
    kb_arrow_traverses:
      states.arrow_second.kb_id === order[1] && states.arrow_back.kb_id === order[0],
    kb_wraps: states.arrow_wrap.kb_id === order[order.length - 1],
    kb_home_end:
      states.end_key.kb_id === order[order.length - 1] && states.home_key.kb_id === order[0],
    kb_focus_ring_painted: !!ringAtFocus && ringAtFocus.lineWidth === 2.6,
    kb_enter_opens_detail:
      states.enter_opens.visible === true &&
      states.enter_opens.selected_id === focused &&
      states.enter_opens.has_id === true &&
      states.enter_opens.has_source_link === true,
    kb_escape_unwinds_one_layer:
      states.escape_panel.detail.visible === false &&
      states.escape_panel.kb_id === focused &&
      states.escape_panel.card.visible === true &&
      states.escape_focus.kb_id === null &&
      states.escape_focus.card.visible === false,
    hover_contract_intact:
      !!states.hover_after &&
      states.hover_after.visible === true &&
      states.hover_after.has_id === true &&
      states.mouseleave.visible === false,
    new_bundle_resets_keyboard:
      states.new_bundle.focused_before != null &&
      states.new_bundle.kb_id === null &&
      states.new_bundle.card.visible === false &&
      states.new_bundle.ring_strokes_after_reset === 0,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-keyboard-nav-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    n_clusters: nClusters,
    order_head: order.slice(0, 5),
    picks,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page renders on real keydown events from an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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

module.exports = { measure, KB_RING };
