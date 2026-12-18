#!/usr/bin/env node
/* Canvas-level probe for the query map's counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §9 requires a "toggle / emphasis for counter-authorities".
 * The counterFilter select HIDES every non-matching decision; that is a filter,
 * not an emphasis, and it removes the context a jurist needs to see that a
 * contrary line sits inside a branch.  The shipped page now has a
 * #counterEmphasis button that dims the non-counter points on the SAME map
 * (keeping every point drawn, clickable and in the count), so evidenced /
 * unevidenced counter-authorities stand out while the rest remains visible.
 *
 * The probe drives the REAL page in product/dom_shim.js with
 * product/canvas_probe.js's recording context, clicks the real button and
 * reports what was actually painted:
 *
 *   - the toggle is a native button, aria-pressed=false initially, label names
 *     the action, and the default draw dims zero points;
 *   - pressing it publishes aria-pressed=true, keeps every point drawn, keeps
 *     the displayed pool/count unchanged, and dims exactly the non-counter rows
 *     while every counter row stays at full alpha;
 *   - pressing it again restores every row's alpha;
 *   - the layer composes with cluster focus without disturbing it;
 *   - resetView() clears the emphasis, and a new bundle starts un-emphasised;
 *   - bundle geometry is byte-identical throughout (display state only).
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const FOCUS_DIM_ALPHA = 0.12;
const EPS = 1e-9;
const BUTTON_ID = "counterEmphasis";

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const out = { bundle: args[0], html: null, runId: null, out: null };
  for (let i = 1; i < args.length; i += 1) {
    if (args[i] === "--run-id") out.runId = args[++i];
    else if (args[i] === "--out") out.out = args[++i];
    else if (!out.html) out.html = args[i];
  }
  return out;
}

function isCounter(d) {
  const st = d && d.counter_status;
  return !!st && !["none", "cited", "supporting-candidate", "context", "unclassified"].includes(st);
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier]))"
  );
}

function readState(page) {
  return JSON.parse(page.evaluate(`(function(){
    const btn=document.getElementById(${JSON.stringify(BUTTON_ID)});
    const countEl=document.getElementById('resultCount');
    const active=(typeof COUNTER_EMPHASIS!=='undefined')&&COUNTER_EMPHASIS===true;
    return JSON.stringify({
      button_present: !!btn,
      tag: btn ? String(btn.tagName||'') : null,
      type: btn ? (btn.getAttribute('type')||'') : '',
      aria_pressed: btn ? btn.getAttribute('aria-pressed') : null,
      title: btn ? (btn.getAttribute('title')||'') : '',
      label: btn ? String(btn.textContent||'') : null,
      active: active,
      pts: PTS.length,
      n_decisions: (BUNDLE&&BUNDLE.decisions||[]).length,
      filter: document.getElementById('filter').value,
      counterFilter: document.getElementById('counterFilter').value,
      langFilter: document.getElementById('langFilter').value,
      countText: countEl ? String(countEl.textContent||'') : null,
      focus_active: focusActive(),
      focus_cluster: FOCUS_CLUSTER
    });
  })()`));
}

function recordingContextWithFills() {
  const base = recordingContext();
  const fills = [];
  const origFill = base.fill.bind(base);
  base.fill = function patchedFill() {
    const a = base._arc;
    fills.push({
      x: a ? a.x : null,
      y: a ? a.y : null,
      globalAlpha: base.globalAlpha,
      fillStyle: base.fillStyle,
    });
    return origFill();
  };
  return { ctx: base, fills };
}

function pointRows(page) {
  return JSON.parse(page.evaluate(`JSON.stringify(PTS.map(p=>({
    decision_id:p.decision_id,
    x:p._px,
    y:p._py,
    counter:isCounter(p),
    cluster_id:p.cluster_id==null?null:Number(p.cluster_id)
  })))`));
}

function expectedDim(row, mode, focusCluster) {
  const inFocus = focusCluster == null ? true : Number(row.cluster_id) === Number(focusCluster);
  if (mode === "emphasis") return !row.counter;
  if (mode === "focus") return !inFocus;
  if (mode === "both") return !inFocus || !row.counter;
  return false;
}

function snapshot(page, ctx, fills, mode, focusCluster) {
  ctx.reset();
  fills.length = 0;
  page.evaluate("draw();");
  const rows = pointRows(page);
  /* draw() paints one marker fill per PTS entry in PTS order; fills recorded
   * in that same order are attributed 1:1 (fixture geometry may place two
   * decisions at identical coordinates, so proximity cannot disambiguate). */
  const painted = fills.map((f, i) => {
    const owner = i < rows.length ? rows[i] : null;
    return {
      x: f.x,
      y: f.y,
      globalAlpha: f.globalAlpha,
      counter: owner ? owner.counter === true : null,
      decision_id: owner ? owner.decision_id : null,
    };
  });
  let dimmed = 0;
  let full = 0;
  let counter_dimmed = 0;
  let counter_full = 0;
  let noncounter_dimmed = 0;
  let noncounter_full = 0;
  for (const p of painted) {
    const isDim = Math.abs(p.globalAlpha - FOCUS_DIM_ALPHA) < EPS;
    if (isDim) dimmed += 1; else full += 1;
    if (p.counter === true) {
      if (isDim) counter_dimmed += 1; else counter_full += 1;
    } else if (p.counter === false) {
      if (isDim) noncounter_dimmed += 1; else noncounter_full += 1;
    }
  }
  return {
    fills: painted.length,
    dimmed,
    full,
    counter_rows: rows.filter((r) => r.counter).length,
    noncounter_rows: rows.filter((r) => !r.counter).length,
    counter_dimmed,
    counter_full,
    noncounter_dimmed,
    noncounter_full,
    unattributed_fills: painted.filter((p) => p.counter === null).length,
    pts: rows.length,
    mode: mode || "none",
    per_row_all_match: rows.every((r) => {
      const p = painted.find((f) => f.decision_id === r.decision_id);
      if (!p) return false;
      const isDim = Math.abs(p.globalAlpha - FOCUS_DIM_ALPHA) < EPS;
      return isDim === expectedDim(r, mode || "none", focusCluster);
    }),
  };
}

function measure(opts) {
  if (!opts.bundle) throw new Error("counter_emphasis_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(opts.bundle), "utf8"));
  const htmlPath = opts.html != null ? path.resolve(opts.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");

  const page = createPage({ html, bundle, search: "" });
  const { ctx, fills } = recordingContextWithFills();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const totalCounter = (bundle.decisions || []).filter(isCounter).length;
  const geomBefore = geometry(page);
  const initial = readState(page);
  const basePaint = snapshot(page, ctx, fills, "none", null);

  // Press the real button through its registered click listener.
  page.evaluate(`document.getElementById(${JSON.stringify(BUTTON_ID)}).click();`);
  const activeState = readState(page);
  const activePaint = snapshot(page, ctx, fills, "emphasis", null);

  // Toggle off through the same real control.
  page.evaluate(`document.getElementById(${JSON.stringify(BUTTON_ID)}).click();`);
  const clearedState = readState(page);
  const clearedPaint = snapshot(page, ctx, fills, "none", null);

  // Compose with cluster focus: pick a non-empty cluster.
  const clusterId = page.evaluate(
    "(function(){const cs=(BUNDLE.clusters||[]).slice().sort((a,b)=>Number(b.size)-Number(a.size));const c=cs.find(x=>Number(x.size)>0);return c?Number(c.cluster_id):null})()"
  );
  let focusedState = null;
  let focusedEmphState = null;
  let focusRestoredState = null;
  const counterInFocusedCluster = clusterId == null ? 0
    : (bundle.decisions || []).filter(
      (d) => isCounter(d) && Number(d.cluster_id) === Number(clusterId)
    ).length;
  if (clusterId != null) {
    page.evaluate("focusCluster(" + clusterId + ");");
    const focusOnlyPaint = snapshot(page, ctx, fills, "focus", clusterId);
    focusedState = Object.assign({}, readState(page), {
      members: page.evaluate("(BUNDLE.decisions||[]).filter(d=>Number(d.cluster_id)===" + clusterId + ").length"),
      dimmed: focusOnlyPaint.dimmed,
      full: focusOnlyPaint.full,
      fills: focusOnlyPaint.fills,
    });
    page.evaluate(`document.getElementById(${JSON.stringify(BUTTON_ID)}).click();`);
    const focusedEmphPaint = snapshot(page, ctx, fills, "both", clusterId);
    focusedEmphState = Object.assign({}, readState(page), {
      dimmed: focusedEmphPaint.dimmed,
      full: focusedEmphPaint.full,
      fills: focusedEmphPaint.fills,
      per_row_all_match: focusedEmphPaint.per_row_all_match,
    });
    // Turning emphasis off leaves the cluster focus untouched.
    page.evaluate(`document.getElementById(${JSON.stringify(BUTTON_ID)}).click();`);
    const restorePaint = snapshot(page, ctx, fills, "focus", clusterId);
    focusRestoredState = Object.assign({}, readState(page), {
      dimmed: restorePaint.dimmed,
      full: restorePaint.full,
      fills: restorePaint.fills,
    });
  }

  // resetView() must clear emphasis along with every other display layer.
  page.evaluate(`(function(){
    if(!COUNTER_EMPHASIS)document.getElementById(${JSON.stringify(BUTTON_ID)}).click();
    resetView();
    return true;
  })()`);
  const resetState = readState(page);
  const resetPaint = snapshot(page, ctx, fills, "none", null);

  // A new bundle starts un-emphasised (cluster ids/contexts are query-specific).
  page.evaluate(`(function(){
    document.getElementById(${JSON.stringify(BUTTON_ID)}).click();
    renderBundle(__TEST_BUNDLE__);
    return true;
  })()`);
  const refreshedState = readState(page);
  const refreshedPaint = snapshot(page, ctx, fills, "none", null);
  const geomAfter = geometry(page);

  const preview = !!(bundle.decisions || []).length;
  const invariants = {
    button_present: initial.button_present === true && initial.tag === "BUTTON" && initial.type === "button",
    default_unpressed:
      initial.aria_pressed === "false" && initial.active === false
      && /accentuer/i.test(initial.label || "") && initial.title.length > 0,
    default_draws_every_point_undimmed:
      basePaint.fills === nDecisions && basePaint.dimmed === 0
      && basePaint.full === nDecisions,
    press_publishes_aria_true_and_label:
      activeState.aria_pressed === "true" && activeState.active === true
      && activeState.label !== initial.label,
    press_keeps_every_point_and_count:
      activeState.pts === nDecisions && activePaint.fills === nDecisions
      && activeState.countText === initial.countText
      && activeState.filter === initial.filter
      && activeState.counterFilter === initial.counterFilter
      && activeState.langFilter === initial.langFilter,
    emphasis_dims_exactly_non_counter_rows:
      activePaint.dimmed === nDecisions - totalCounter
      && activePaint.full === totalCounter
      && activePaint.noncounter_dimmed === activePaint.noncounter_rows
      && activePaint.counter_dimmed === 0
      && activePaint.counter_full === totalCounter
      && activePaint.unattributed_fills === 0,
    emphasis_per_row_alpha_matches: activePaint.per_row_all_match === true,
    toggle_off_restores_full_alpha:
      clearedState.aria_pressed === "false" && clearedState.active === false
      && clearedPaint.dimmed === 0 && clearedPaint.full === nDecisions
      && clearedPaint.fills === nDecisions,
    composes_with_cluster_focus:
      clusterId == null || (
        focusedState != null
        && focusedState.dimmed === nDecisions - focusedState.members
        && focusedState.full === focusedState.members
        && focusedEmphState != null
        && focusedEmphState.focus_active === true
        && focusedEmphState.dimmed === nDecisions - counterInFocusedCluster
        && focusedEmphState.full === counterInFocusedCluster
        && focusedEmphState.fills === nDecisions
        && focusedEmphState.per_row_all_match === true
        && focusRestoredState != null
        && focusRestoredState.focus_active === true
        && focusRestoredState.dimmed === focusedState.dimmed
        && focusRestoredState.full === focusedState.full
      ),
    reset_clears_emphasis:
      resetState.active === false && resetState.aria_pressed === "false"
      && resetState.focus_active === false
      && resetPaint.dimmed === 0 && resetPaint.full === nDecisions,
    new_bundle_clears_emphasis:
      refreshedState.active === false && refreshedState.aria_pressed === "false"
      && refreshedPaint.dimmed === 0 && refreshedPaint.full === nDecisions
      && refreshedState.pts === nDecisions,
    geometry_identical: geomBefore === geomAfter,
  };
  const allInvariants = preview && Object.values(invariants).every(Boolean);

  return {
    schema: "product-counter-emphasis-probe/1",
    run_id: opts.runId || null,
    bundle: path.resolve(opts.bundle),
    picks: {
      total_decisions: nDecisions,
      counter_rows: totalCounter,
      noncounter_rows: nDecisions - totalCounter,
      cluster_id: clusterId,
    },
    states: {
      initial,
      active: activeState,
      cleared: clearedState,
      focused: focusedState,
      focused_emph: focusedEmphState,
      focus_restored: focusRestoredState,
      reset: resetState,
      refreshed: refreshedState,
    },
    pixels: { base: basePaint, active: activePaint, cleared: clearedPaint },
    invariants,
    all_invariants: allInvariants,
    geometry_identical: geomBefore === geomAfter,
  };
}

function main() {
  const opts = parseArgs(process.argv);
  const report = measure(opts);
  const text = JSON.stringify(report, null, 2) + "\n";
  if (opts.out) {
    fs.mkdirSync(path.dirname(path.resolve(opts.out)), { recursive: true });
    fs.writeFileSync(path.resolve(opts.out), text);
  }
  process.stdout.write(text);
  if (!report.all_invariants) process.exit(1);
}

if (require.main === module) {
  try {
    main();
  } catch (err) {
    console.error("counter emphasis probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure };
