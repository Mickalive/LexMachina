#!/usr/bin/env node
/* DOM+canvas probe for the counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 asks for a "toggle / emphasis for counter-authorities".
 * The shipped counterFilter select ISOLATES rows by removing the others from
 * the map, which loses the jurisprudence around a contrary authority.  This
 * leg adds a display-only emphasis toggle: every point stays on the map, and
 * only rows carrying NO contrary signal (qualified counter-authority,
 * adversarial discovery or counter-surface marker) are dimmed.  It composes
 * with filters and cluster focus (a point is dimmed if either constraint
 * excludes it) and resets with a new question.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, patches ONLY
 * cv.getContext("2d") for a recording context, and measures what draw()
 * actually paints (fill/stroke alpha per point).  No predicate lives here:
 * this module measures, the test asserts.
 *
 * No retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const DIM_ALPHA = 0.12;
const FULL_ALPHA = 0.88;
const EPS = 1e-9;

function syntheticBundle() {
  const mk = (id, extra) => Object.assign({
    decision_id: id, court: "BGER", language: "fr", docket_number: "4A_" + id,
    rank: 1, score: 0.9, snippet: "preuve " + id, regeste: "", full_text: "",
    title: "", cluster_id: 0, x: 0, y: 0, counter_status: "none",
    provenance: {}, canonical_url: "https://example.com/" + id, citation: "",
  }, extra || {});
  return {
    query: "emphase contre-autorites", query_variants: [],
    answer: { status: "ready", method: "synthetic", model: "none",
      prose: "Réponse synthétique.", cited_decision_ids: [],
      statements: [] },
    decisions: [
      mk("em-qualified", {
        rank: 1, cluster_id: 0, x: 0.0, y: 0.0,
        snippet: "preuve commune qualifiee",
        counter_status: "candidate-limiting",
        counter_evidence: "La réserve est expresse.",
        counter_evidence_verified: true,
      }),
      mk("em-adv", {
        rank: 2, cluster_id: 0, x: 0.1, y: 0.0,
        snippet: "preuve adverse",
        channels: ["adversarial.minority"],
      }),
      mk("em-surface", {
        rank: 3, cluster_id: 1, x: 0.2, y: 0.1,
        snippet: "preuve surface",
        counter_surface_signal: {
          heuristic_status: "candidate", intent: "limitation",
          markers: ["sauf"], evidence: "sauf disposition contraire",
          text_source: "snippet",
        },
      }),
      mk("em-plain-1", {
        rank: 4, cluster_id: 0, x: -0.2, y: 0.0,
        snippet: "preuve commune ordinaire",
      }),
      mk("em-plain-2", {
        rank: 5, cluster_id: 1, x: -0.3, y: 0.1,
        snippet: "preuve autre",
      }),
    ],
    clusters: [
      { cluster_id: 0, size: 3, label: "cluster zéro", member_ids: ["em-qualified", "em-adv", "em-plain-1"] },
      { cluster_id: 1, size: 2, label: "cluster un", member_ids: ["em-surface", "em-plain-2"] },
    ],
    relations: [],
    provenance: {},
  };
}

function boot(bundle, html, fetchImpl) {
  const page = createPage({ html, bundle, search: "", fetchImpl });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });
  page.runScripts();
  return { page, ctx, cv };
}

function el(page, id) { return page.registry.get(id); }
function close(a, b) { return Math.abs(a - b) < EPS; }
function fills(ctx) {
  return ctx.ops.filter((op) => op.kind === "fill").map((op) => ({
    alpha: op.globalAlpha, style: op.fillStyle,
  }));
}
function strokes(ctx) {
  return ctx.ops.filter((op) => op.kind === "stroke");
}
function redraw(booted) {
  booted.ctx.reset();
  booted.page.evaluate("draw();");
  return fills(booted.ctx);
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html
    : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = syntheticBundle();
  const bytes0 = JSON.stringify(bundle);

  const invariants = {};
  const states = {};
  const ok = (name, condition, detail) => {
    invariants[name] = !!condition;
    states[name] = detail;
    return !!condition;
  };

  const booted = boot(bundle, html);
  const page = booted.page;
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const initialFills = redraw(booted);
  const initial = {
    emphasis: page.evaluate("COUNTER_EMPHASIS"),
    aria: el(page, "counterEmphasis") && el(page, "counterEmphasis").getAttribute("aria-pressed"),
    markup_aria_false: html.indexOf('id="counterEmphasis" aria-pressed="false"') !== -1,
    pts: page.evaluate("PTS.length"),
    fills: initialFills,
    alphas: initialFills.map((f) => f.alpha),
  };
  ok("default_off_keeps_all_points_and_contrast",
    initial.emphasis === false && initial.markup_aria_false
      && initial.aria !== "true"
      && initial.pts === 5 && initialFills.length === 5
      && initial.alphas.every((a) => close(a, FULL_ALPHA)),
    initial);

  /* Toggle ON through the page's own button click wiring. */
  el(page, "counterEmphasis").click();
  const onFills = redraw(booted);
  const onOps = strokes(booted.ctx);
  const signalIdx = [0, 1, 2], plainIdx = [3, 4];
  const onAlphas = onFills.map((f) => f.alpha);
  const signalBright = signalIdx.every((i) => close(onAlphas[i], FULL_ALPHA));
  const plainDim = plainIdx.every((i) => close(onAlphas[i], DIM_ALPHA));
  const redStroke = onOps.find((op) => op.strokeStyle === "#b72736");
  const discStroke = onOps.find((op) => op.strokeStyle === "#00b3c8");
  const surfStroke = onOps.find((op) => op.strokeStyle === "#7a4fd6");
  ok("emphasis_dims_only_non_signals",
    page.evaluate("COUNTER_EMPHASIS") === true
      && page.evaluate("PTS.length") === 5 && onFills.length === 5
      && signalBright && plainDim
      && !!redStroke && close(redStroke.globalAlpha, 1)
      && !!discStroke && close(discStroke.globalAlpha, 1)
      && !!surfStroke && close(surfStroke.globalAlpha, 1),
    { alphas: onAlphas, signal_bright: signalBright, plain_dim: plainDim,
      red_alpha: redStroke && redStroke.globalAlpha,
      disc_alpha: discStroke && discStroke.globalAlpha,
      surface_alpha: surfStroke && surfStroke.globalAlpha });

  /* Compose with a text filter that keeps one signal and one plain row. */
  page.evaluate('document.getElementById("filter").value="commune";draw();');
  const filterFills = redraw(booted);
  const filterState = {
    pts: page.evaluate("PTS.map(p=>p.decision_id)"),
    alphas: filterFills.map((f) => f.alpha),
  };
  ok("emphasis_composes_with_filter",
    filterState.pts.length === 2
      && filterState.pts[0] === "em-qualified" && filterState.pts[1] === "em-plain-1"
      && close(filterState.alphas[0], FULL_ALPHA)
      && close(filterState.alphas[1], DIM_ALPHA),
    filterState);
  page.evaluate('document.getElementById("filter").value="";draw();');

  /* Compose with cluster focus: inside cluster 0, signal bright / plain dim;
     the signal in the unfocused cluster 1 is dimmed by focus. */
  page.evaluate("focusCluster(0);");
  const focusFills = redraw(booted);
  const focusAlphas = focusFills.map((f) => f.alpha);
  page.evaluate("resetClusterFocus();");
  ok("emphasis_composes_with_cluster_focus",
    focusAlphas.length === 5
      && close(focusAlphas[0], FULL_ALPHA) && close(focusAlphas[1], FULL_ALPHA)
      && close(focusAlphas[2], DIM_ALPHA) && close(focusAlphas[3], DIM_ALPHA)
      && close(focusAlphas[4], DIM_ALPHA),
    { alphas: focusAlphas });

  const statusOn = el(page, "status").innerHTML || "";
  const ariaOn = el(page, "counterEmphasis").getAttribute("aria-pressed");
  ok("emphasis_discloses_counts_in_status_and_aria",
    ariaOn === "true" && statusOn.indexOf("3 / 5") !== -1
      && statusOn.indexOf("atténués") !== -1
      && statusOn.indexOf("aucun retiré") !== -1,
    { aria: ariaOn, status: statusOn });

  const geoBeforeOff = page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))");

  el(page, "counterEmphasis").click();
  const offFills = redraw(booted);
  const statusOff = el(page, "status").innerHTML || "";
  const offAlphas = offFills.map((f) => f.alpha);
  ok("emphasis_toggle_off_restores_full_map",
    page.evaluate("COUNTER_EMPHASIS") === false
      && el(page, "counterEmphasis").getAttribute("aria-pressed") === "false"
      && offFills.length === 5
      && offAlphas.every((a) => close(a, FULL_ALPHA))
      && statusOff.indexOf("désactivée") !== -1,
    { alphas: offAlphas, aria: el(page, "counterEmphasis").getAttribute("aria-pressed"),
      status: statusOff });

  const geoAfterOff = page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))");
  ok("emphasis_preserves_bundle_and_geometry",
    JSON.stringify(bundle) === bytes0 && geoBeforeOff === geoAfterOff,
    { bundle_equal: JSON.stringify(bundle) === bytes0,
      geometry_equal: geoBeforeOff === geoAfterOff });

  /* New question resets the emphasis control synchronously before retrieval. */
  const slow = boot(syntheticBundle(), html, () => new Promise(() => {}));
  slow.page.evaluate("renderBundle(__TEST_BUNDLE__);fit();setCounterEmphasis(true);");
  const pre = {
    emphasis: slow.page.evaluate("COUNTER_EMPHASIS"),
    aria: el(slow.page, "counterEmphasis").getAttribute("aria-pressed"),
  };
  slow.page.evaluate('document.getElementById("q").value="question suivante";'
    + "window.__LEX_PROBE_RUN__ = run(); 1;");
  const post = {
    emphasis: slow.page.evaluate("COUNTER_EMPHASIS"),
    aria: el(slow.page, "counterEmphasis").getAttribute("aria-pressed"),
  };
  ok("new_query_reset_clears_emphasis",
    pre.emphasis === true && pre.aria === "true"
      && post.emphasis === false && post.aria === "false",
    { pre, post });

  const failed = Object.keys(invariants).filter((k) => !invariants[k]);
  return {
    schema: "product-counter-emphasis-probe/1",
    all_invariants: failed.length === 0,
    invariants,
    failed_invariants: failed,
    states,
    claim_ceiling:
      "Display-state only: asserts that the emphasis toggle keeps every point on the map, dims only rows with no contrary signal, composes with filters and cluster focus, discloses its count, leaves bundle/geometry untouched and resets on a new question. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

module.exports = { measure, syntheticBundle };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const report = measure({ html: files[0] ? fs.readFileSync(files[0], "utf8") : undefined });
  const text = JSON.stringify(report, null, 1);
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text + "\n");
  }
  console.log(text);
  process.exit(report.all_invariants ? 0 : 1);
}
