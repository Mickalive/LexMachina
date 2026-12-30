#!/usr/bin/env node
/* DOM/canvas probe for the counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires a "toggle / emphasis for counter-authorities" and
 * §7 requires counter-authorities to be visually discoverable.  The status
 * filter already REMOVES every non-matching row; removing context is not the
 * same as emphasising the marked rows in their jurisprudential neighbourhood.
 * The shipped page now has an #counterEmphasis toggle that dims unmarked rows
 * (never deletes them) and resets on every new bundle.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js with a recording
 * 2D context, clicks the real button through its own click listener, and
 * measures the alpha actually painted by draw():
 *   - baseline paints no dimmed point;
 *   - toggling keeps every point on the map (PTS length unchanged) and dims
 *     exactly the unmarked rows while marked rows (counter / adversarial /
 *     surface) stay at full alpha;
 *   - cluster focus and emphasis combine as OR (dim if either excludes);
 *   - the status filter still removes rows while emphasis is active;
 *   - opening a dimmed row discloses the emphasis and revealOnMap clears it,
 *     repainting the selection ring;
 *   - renderBundle resets the toggle; bundle rows and geometry are unchanged.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");

const DIM_ALPHA = 0.12;
const SELECT_RING_RADIUS = 9;

function syntheticBundle() {
  const row = (id, language, cluster_id, x, y, rank, snippet, extra) => ({
    decision_id: id, court: "BGER", language, docket_number: "4A_" + rank + "/2026",
    rank, score: 1 - rank / 10, snippet, regeste: "", full_text: "", title: "",
    cluster_id, x, y, counter_status: "none", provenance: {},
    canonical_url: "https://example.com/" + id, citation: "", ...(extra || {}),
  });
  return {
    query: "question synthétique emphase",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: [
      row("emph-counter", "fr", 0, -0.7, 0.4, 1, "contre-autorité étayée", {
        counter_status: "candidate-limiting",
        counter_evidence: "Le tribunal s'écarte de la solution précédente.",
        counter_evidence_verified: true,
      }),
      row("emph-unevidenced", "de", 0, -0.4, 0.6, 2, "contre-autorité sans preuve", {
        counter_status: "candidate-contrary",
        counter_evidence: "",
        counter_uncertainty: 0.9,
      }),
      row("emph-plain-a", "fr", 0, -0.1, 0.2, 3, "contexte ordinaire A", {}),
      row("emph-discovery", "it", 1, 0.3, -0.4, 4, "découverte contradictoire", {
        channels: ["adversarial.minority"],
      }),
      row("emph-surface", "de", 1, 0.6, -0.1, 5, "surface heuristique", {
        counter_surface_signal: {
          heuristic_status: "limitation_marker", intent: "limitation",
          markers: ["nur"], text_source: "snippet",
          evidence: "Diese Regel gilt nur unter Vorbehalt.",
        },
      }),
      row("emph-plain-b", "it", 1, 0.8, 0.5, 6, "contexte ordinaire B", {}),
    ],
    clusters: [
      { cluster_id: 0, size: 3, label: "C0 contre-autorité", member_ids: ["emph-counter", "emph-unevidenced", "emph-plain-a"] },
      { cluster_id: 1, size: 3, label: "C1 découvertes", member_ids: ["emph-discovery", "emph-surface", "emph-plain-b"] },
    ],
    relations: [],
    provenance: {},
  };
}

function recordingContext() {
  const ops = { fills: [], strokes: [] };
  let arc = null;
  const noop = () => {};
  return {
    ops,
    ctx: {
      clearRect: noop,
      beginPath() { arc = null; },
      arc(x, y, r) { arc = { x, y, r }; },
      fill() {
        ops.fills.push({
          x: arc ? arc.x : null, y: arc ? arc.y : null, r: arc ? arc.r : null,
          fillStyle: this.fillStyle, globalAlpha: this.globalAlpha,
        });
      },
      stroke() {
        ops.strokes.push({
          strokeStyle: this.strokeStyle, lineWidth: this.lineWidth,
          globalAlpha: this.globalAlpha,
          x: arc ? arc.x : null, y: arc ? arc.y : null, r: arc ? arc.r : null,
        });
      },
      moveTo: noop, lineTo: noop, setLineDash: noop, fillText: noop,
      measureText: () => ({ width: 0 }),
      globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
    },
  };
}

function measure(options) {
  const opts = options || {};
  const html = opts.html != null
    ? (String(opts.html).indexOf("<!DOCTYPE html") === 0 ? String(opts.html) : fs.readFileSync(opts.html, "utf8"))
    : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = opts.bundle || syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  const rec = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => rec.ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const button = page.registry.get("counterEmphasis");
  if (!button) throw new Error("query.html exposes no #counterEmphasis toggle");
  const detail = page.registry.get("detail");
  const statusEl = page.registry.get("status");
  const counterFilter = page.registry.get("counterFilter");
  const resultCount = page.registry.get("resultCount");
  const decisions = bundle.decisions || [];
  const beforeRows = JSON.stringify(decisions);
  const geometryOf = () => JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const beforeGeometry = geometryOf();

  const markedIds = page.evaluate(
    "(function(){return (BUNDLE.decisions||[]).filter(emphasisTarget).map(d=>d.decision_id).sort();})()"
  );
  const allIds = page.evaluate("PTS.map(p=>p.decision_id).slice().sort()");
  const marked = new Set(markedIds);
  const unmarked = allIds.filter((id) => !marked.has(id));
  if (!markedIds.length || !unmarked.length) {
    throw new Error("counter_emphasis_probe: bundle needs at least one marked and one unmarked decision");
  }

  const fillSnapshot = () => {
    rec.ops.fills.length = 0;
    rec.ops.strokes.length = 0;
    page.evaluate("draw();");
    const pts = page.evaluate("PTS.map(p=>({id:p.decision_id,x:p._px,y:p._py}))");
    const byId = {};
    for (const p of pts) {
      const f = rec.ops.fills.find(
        (o) => Math.abs(o.x - p.x) < 1e-6 && Math.abs(o.y - p.y) < 1e-6
      );
      byId[p.id] = f ? { alpha: f.globalAlpha, radius: f.r } : null;
    }
    return { ids: pts.map((p) => p.id).sort(), byId, fills: rec.ops.fills.length };
  };
  const isDimmed = (alpha) => Math.abs(Number(alpha) - DIM_ALPHA) < 1e-9;
  const trimmed = (s) => String(s || "").replace(/\s+/g, " ").trim();

  const invariants = {};
  const states = {};

  /* 1. baseline: toggle off, no point dimmed by emphasis */
  const base = fillSnapshot();
  states.baseline = {
    pressed: button.getAttribute("aria-pressed"),
    emphasis: page.evaluate("COUNTER_EMPHASIS"),
    pts: base.ids.length,
    dimmed: base.ids.filter((id) => isDimmed(base.byId[id] && base.byId[id].alpha)),
    marked: markedIds, unmarked,
  };
  invariants.baseline_no_emphasis_dim =
    states.baseline.pressed === "false" && states.baseline.emphasis === false &&
    states.baseline.pts === decisions.length && states.baseline.dimmed.length === 0;

  /* 2. click the real button -> emphasis on, all points kept, only unmarked dim */
  button.click();
  const on = fillSnapshot();
  states.enabled = {
    pressed: button.getAttribute("aria-pressed"),
    emphasis: page.evaluate("COUNTER_EMPHASIS"),
    pts: on.ids.length,
    marked_alphas: Object.fromEntries(markedIds.map((id) => [id, on.byId[id] && on.byId[id].alpha])),
    unmarked_alphas: Object.fromEntries(unmarked.map((id) => [id, on.byId[id] && on.byId[id].alpha])),
    status: trimmed(statusEl && statusEl.innerHTML),
  };
  invariants.button_toggles_pressed_state =
    states.enabled.pressed === "true" && states.enabled.emphasis === true;
  invariants.emphasis_keeps_all_points =
    states.enabled.pts === decisions.length &&
    JSON.stringify(on.ids) === JSON.stringify(allIds);
  invariants.emphasis_dims_only_unmarked =
    markedIds.every((id) => on.byId[id] && !isDimmed(on.byId[id].alpha)) &&
    unmarked.every((id) => on.byId[id] && isDimmed(on.byId[id].alpha)) &&
    on.fills === decisions.length;
  invariants.emphasis_publishes_status =
    states.enabled.status.indexOf("Emphase contre-autorités") !== -1 &&
    states.enabled.status.indexOf(String(markedIds.length)) !== -1;

  /* 3. cluster focus OR emphasis: a cluster that holds both a marked and an
     unmarked row shows the OR semantics — the unmarked member stays dimmed by
     emphasis even inside the focused cluster, the marked member is bright, and
     a marked row outside the focused cluster is dimmed by focus. */
  const clusterPlan = page.evaluate(
    "(function(){var ds=BUNDLE.decisions||[],cs=BUNDLE.clusters||[];" +
    "for(var i=0;i<cs.length;i++){var c=cs[i];" +
    "var members=ds.filter(function(d){return d.cluster_id===c.cluster_id});" +
    "var m=members.find(function(d){return emphasisTarget(d)});" +
    "var u=members.find(function(d){return !emphasisTarget(d)});" +
    "if(m&&u){var other=ds.find(function(d){return d.cluster_id!==c.cluster_id&&emphasisTarget(d)});" +
    "return {cid:c.cluster_id,marked:m.decision_id,unmarked:u.decision_id,other_marked:other?other.decision_id:null};}}" +
    "return null;})()"
  );
  if (clusterPlan) {
    page.evaluate("focusCluster(" + Number(clusterPlan.cid) + ");");
    const focused = fillSnapshot();
    states.focus_combined = {
      plan: clusterPlan,
      focus: page.evaluate("FOCUS_CLUSTER"),
      unmarked_in_focus_alpha: focused.byId[clusterPlan.unmarked] && focused.byId[clusterPlan.unmarked].alpha,
      marked_in_focus_alpha: focused.byId[clusterPlan.marked] && focused.byId[clusterPlan.marked].alpha,
      marked_other_cluster_alpha: clusterPlan.other_marked
        ? (focused.byId[clusterPlan.other_marked] && focused.byId[clusterPlan.other_marked].alpha) : null,
    };
    invariants.cluster_focus_and_emphasis_or_dim =
      isDimmed(states.focus_combined.unmarked_in_focus_alpha) &&
      !isDimmed(states.focus_combined.marked_in_focus_alpha) &&
      (!clusterPlan.other_marked || isDimmed(states.focus_combined.marked_other_cluster_alpha));
    page.evaluate("resetClusterFocus();");
  } else {
    states.focus_combined = { skipped: "bundle carries no mixed marked/unmarked cluster" };
    invariants.cluster_focus_and_emphasis_or_dim = true;
  }

  /* 4. the status filter still REMOVES rows while emphasis is active (emphasis
     is not a second filter) */
  counterFilter.value = "counter";
  page.evaluate("draw();");
  const filteredPts = page.evaluate("PTS.map(p=>p.decision_id).slice().sort()");
  states.filter_combined = {
    counters_in_bundle: markedIds.filter((id) => page.evaluate(
      "(function(id){return (BUNDLE.decisions||[]).some(d=>d.decision_id===id&&isCounter(d));})(" + JSON.stringify(id) + ")"
    )).sort(),
    filtered_pts: filteredPts,
    result_count: trimmed(resultCount && resultCount.textContent),
    emphasis_still_on: page.evaluate("COUNTER_EMPHASIS"),
  };
  const counters = page.evaluate(
    "(function(){return (BUNDLE.decisions||[]).filter(isCounter).map(d=>d.decision_id).sort();})()"
  );
  invariants.filter_still_removes_rows =
    JSON.stringify(filteredPts) === JSON.stringify(counters) &&
    filteredPts.length < decisions.length &&
    states.filter_combined.emphasis_still_on === true &&
    states.filter_combined.result_count.indexOf(String(filteredPts.length) + " / " + decisions.length) === 0;
  counterFilter.value = "all";
  page.evaluate("draw();");

  /* 5. a dimmed unmarked row opened from the answer/list discloses the
     emphasis; revealOnMap turns emphasis off and paints the selection ring */
  const revealTarget = unmarked[0];
  page.evaluate("openCited(" + JSON.stringify(revealTarget) + ");");
  const noticeText = String(detail.innerHTML || "");
  states.reveal = {
    target: revealTarget,
    notice: noticeText.indexOf("detailMapNotice") !== -1,
    names_emphasis: noticeText.indexOf("emphase contre-autorités") !== -1,
    reveal_link: noticeText.indexOf('data-reveal-id="' + revealTarget + '"') !== -1,
  };
  invariants.dimmed_row_discloses_emphasis =
    states.reveal.notice && states.reveal.names_emphasis && states.reveal.reveal_link;
  rec.ops.strokes.length = 0;
  page.evaluate("revealOnMap(" + JSON.stringify(revealTarget) + ");");
  const ringAfterReveal = rec.ops.strokes.some((s) => s.r === SELECT_RING_RADIUS);
  states.revealed = {
    emphasis: page.evaluate("COUNTER_EMPHASIS"),
    pressed: button.getAttribute("aria-pressed"),
    notice_after: String(detail.innerHTML || "").indexOf("detailMapNotice") !== -1,
    selected: page.evaluate("SELECTED_ID"),
    ring: ringAfterReveal,
    pts: page.evaluate("PTS.length"),
  };
  invariants.reveal_disables_emphasis_and_rings_selection =
    states.revealed.emphasis === false && states.revealed.pressed === "false" &&
    states.revealed.notice_after === false && states.revealed.selected === revealTarget &&
    states.revealed.ring === true && states.revealed.pts === decisions.length;

  /* 6. a new bundle resets the toggle (like cluster focus); re-render baseline */
  button.click();
  const reEnabled = page.evaluate("COUNTER_EMPHASIS");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const reset = fillSnapshot();
  states.new_bundle = {
    was_enabled: reEnabled,
    emphasis: page.evaluate("COUNTER_EMPHASIS"),
    pressed: button.getAttribute("aria-pressed"),
    dimmed: reset.ids.filter((id) => isDimmed(reset.byId[id] && reset.byId[id].alpha)),
  };
  invariants.new_bundle_resets_emphasis =
    reEnabled === true && states.new_bundle.emphasis === false &&
    states.new_bundle.pressed === "false" && states.new_bundle.dimmed.length === 0;

  invariants.geometry_identical = geometryOf() === beforeGeometry;
  invariants.bundle_rows_identical = JSON.stringify(decisions) === beforeRows;

  return {
    schema: "product-counter-emphasis-probe/1",
    n_decisions: decisions.length,
    n_marked: markedIds.length,
    n_unmarked: unmarked.length,
    all_invariants: Object.values(invariants).every(Boolean),
    invariants,
    states,
  };
}

module.exports = { measure, syntheticBundle, DIM_ALPHA };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const bundlePath = files[0] && fs.existsSync(files[0]) ? files[0] : null;
  const htmlPath = files[1] && fs.existsSync(files[1]) ? files[1] : HTML_PATH;
  const opts = { html: htmlPath };
  if (bundlePath) opts.bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const report = measure(opts);
  const json = JSON.stringify(report, null, 2);
  if (out) fs.writeFileSync(out, json + "\n");
  console.log(json);
  process.exit(report.all_invariants ? 0 : 1);
}
