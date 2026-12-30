#!/usr/bin/env node
/* Answer-citation audit probe for the REAL page product/static/query.html.
 *
 *   node product/answer_citation_probe.js BUNDLE.json [HTML_PATH]
 *
 * Why this exists
 * ---------------
 * `answer.cited_decision_ids` is the authoritative fact that a decision is
 * cited in the generated answer.  `counter_status` is a separate field set by
 * the counter-authority pass; a cited row can still carry
 * `candidate-limiting` / `candidate-contrary` from that pass.  Before this
 * cycle the page linked such a row from the source list but gave it no marker
 * on the map, no citation pill in tooltip/detail, and the "Citées" filter
 * ignored it (it tested `counter_status === "cited"` only).  Cited ids absent
 * from the bundle were silently filtered out of the audit trail.
 *
 * This probe boots the unmodified page in product/dom_shim.js, patches ONLY
 * `cv.getContext("2d")` with product/canvas_probe.js's recording context, and
 * runs the page's own renderBundle/draw/tooltip/showDetail/filter operations.
 * It measures facts; no assertion lives here and nothing in the page is
 * modified.  Offline: dom_shim's fetch always rejects unless injected, and any
 * network attempt is reported in the output.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const ANSWER_RING = "#1d7a46";

function esc(v) {
  return String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function countOlder(ctx) {
  const out = { red: 0, amber: 0, gold: 0, discovery: 0, dashed_other: 0 };
  for (const op of ctx.ops) {
    if (op.kind !== "stroke") continue;
    if (op.strokeStyle === "#b72736") out.red += 1;
    else if (op.strokeStyle === "#8a6d1f") out.amber += 1;
    else if (op.strokeStyle === "#d59b00") out.gold += 1;
    else if (op.strokeStyle === "#00b3c8") out.discovery += 1;
    else if (op.dash && op.dash.length) out.dashed_other += 1;
  }
  return out;
}

function measure(bundlePath, htmlPath) {
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath
    ? fs.readFileSync(htmlPath, "utf8")
    : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle });
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas");
  const ctx = recordingContext();
  /* Patch BEFORE the page script acquires `ctx` (same seam as canvas_probe). */
  cv.getContext = () => ctx;
  page.runScripts();

  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");
  ctx.reset();
  page.evaluate("draw();");

  const answerCited = Array.isArray(bundle.answer && bundle.answer.cited_decision_ids)
    ? bundle.answer.cited_decision_ids.map(String)
    : [];
  const decisions = Array.isArray(bundle.decisions) ? bundle.decisions : [];
  const byId = new Map(decisions.map((d) => [d.decision_id, d]));
  const presentCited = answerCited.filter((id) => byId.has(id));
  const missingCited = answerCited.filter((id) => !byId.has(id));
  const divergentCited = presentCited.filter(
    (id) => byId.get(id).counter_status !== "cited");
  const statusCited = decisions
    .filter((d) => d.counter_status === "cited")
    .map((d) => d.decision_id);

  const ringOps = ctx.ops.filter(
    (op) => op.kind === "stroke" && op.strokeStyle === ANSWER_RING);
  const ringCenters = ringOps.map((op) => ({ x: op.x, y: op.y, r: op.r }));
  const expectedRingCenters = divergentCited.map((id) => {
    const hit = page.evaluate(
      "(function(id){var p=PTS.find(function(q){return q.decision_id===id});return p?{x:p._px,y:p._py}:null;})(" +
      JSON.stringify(id) + ")");
    return hit;
  }).filter((x) => x != null);
  const centerKey = (c) => Number(c.x).toFixed(6) + "," + Number(c.y).toFixed(6);
  const ringCenterKeys = ringCenters.map(centerKey).sort();
  const expectedRingCenterKeys = expectedRingCenters.map(centerKey).sort();
  const ringRadii = ringOps.map((op) => op.r).filter((r) => r != null);
  const olderCounts = countOlder(ctx);
  const geometryAfterDraw = page.evaluate(
    "JSON.stringify(PTS.map(function(p){return {id:p.decision_id,x:p._px,y:p._py,rank:p.rank,cluster_id:p.cluster_id};}))");

  const answerMeta = page.evaluate("document.getElementById('answerMeta').innerHTML");
  const missingWarning = answerMeta.indexOf("Citations absentes de la carte") !== -1;
  const missingMentioned = missingCited.map((id) => answerMeta.indexOf(esc(id)) !== -1);
  const missingLinked = missingCited.filter(
    (id) => answerMeta.indexOf('data-id="' + esc(id) + '"') !== -1);

  const tooltipAnswerPill = {};
  const tooltipPlainCitedPill = {};
  for (const id of divergentCited) {
    const htmlT = page.evaluate(
      "(function(id){var d=BUNDLE.decisions.find(function(x){return x.decision_id===id});return tooltipHtml(d);})(" +
      JSON.stringify(id) + ")");
    tooltipAnswerPill[id] = htmlT.indexOf("citée dans la réponse") !== -1;
  }
  for (const id of statusCited) {
    const htmlT = page.evaluate(
      "(function(id){var d=BUNDLE.decisions.find(function(x){return x.decision_id===id});return tooltipHtml(d);})(" +
      JSON.stringify(id) + ")");
    tooltipPlainCitedPill[id] = {
      plain: htmlT.indexOf('<span class="pill gold">citée</span>') !== -1,
      answer: htmlT.indexOf("citée dans la réponse") !== -1,
    };
  }

  const detailAnswerPill = {};
  for (const id of divergentCited) {
    const htmlD = page.evaluate(
      "(function(id){showDetail(id);return document.getElementById('detail').innerHTML;})(" +
      JSON.stringify(id) + ")");
    detailAnswerPill[id] = htmlD.indexOf("citée dans la réponse") !== -1;
  }
  const detailStatusCited = {};
  for (const id of statusCited) {
    const htmlD = page.evaluate(
      "(function(id){showDetail(id);return document.getElementById('detail').innerHTML;})(" +
      JSON.stringify(id) + ")");
    detailStatusCited[id] = {
      plain: htmlD.indexOf('<span class="pill gold">citée</span>') !== -1,
      answer: htmlD.indexOf("citée dans la réponse") !== -1,
    };
  }
  page.evaluate("clearSelection();");

  const geometryAfterDom = page.evaluate(
    "JSON.stringify(PTS.map(function(p){return {id:p.decision_id,x:p._px,y:p._py,rank:p.rank,cluster_id:p.cluster_id};}))");

  // Cited filter: must include status-cited rows AND answer-cited non-status rows.
  page.evaluate("document.getElementById('counterFilter').value='cited';draw();");
  const citedFilterIds = page.evaluate(
    "PTS.map(function(p){return p.decision_id;}).sort()");
  const expectedCitedFilterIds = Array.from(new Set(
    statusCited.concat(presentCited))).sort();
  page.evaluate("document.getElementById('counterFilter').value='all';draw();");

  const bundleAfter = JSON.stringify(page.evaluate("BUNDLE"));
  return {
    schema: "product-answer-citation-probe/1",
    bundle: bundlePath,
    html: htmlPath || HTML_PATH,
    n_decisions: decisions.length,
    answer_cited_ids: answerCited,
    present_cited_ids: presentCited,
    missing_cited_ids: missingCited,
    divergent_cited_ids: divergentCited,
    status_cited_ids: statusCited,
    answer_ring_count: ringOps.length,
    answer_ring_centers: ringCenters,
    expected_answer_ring_centers: expectedRingCenters,
    answer_ring_centers_match:
      JSON.stringify(ringCenterKeys) === JSON.stringify(expectedRingCenterKeys),
    answer_ring_radii: ringRadii,
    expected_answer_ring_count: divergentCited.length,
    older_counts: olderCounts,
    answer_meta_has_missing_warning: missingWarning,
    missing_ids_mentioned: missingCited.length > 0 ? missingMentioned : [],
    missing_ids_linked: missingLinked,
    tooltip_answer_pill: tooltipAnswerPill,
    tooltip_plain_cited_pill: tooltipPlainCitedPill,
    detail_answer_pill: detailAnswerPill,
    detail_status_cited: detailStatusCited,
    cited_filter_ids: citedFilterIds,
    cited_filter_expected_ids: expectedCitedFilterIds,
    cited_filter_matches: JSON.stringify(citedFilterIds) === JSON.stringify(expectedCitedFilterIds),
    geometry_point_stable: geometryAfterDraw === geometryAfterDom,
    bundle_mutated: bundleAfter !== JSON.stringify(bundle),
    network_calls: page.fetchCalls.length,
  };
}

function main(argv) {
  const bundlePath = argv[2];
  if (!bundlePath) {
    console.error("usage: node product/answer_citation_probe.js BUNDLE.json [HTML_PATH]");
    process.exit(2);
  }
  const report = measure(bundlePath, argv[3]);
  process.stdout.write(JSON.stringify(report, null, 2) + "\n");
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("answer citation probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure, ANSWER_RING };
