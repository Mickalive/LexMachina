#!/usr/bin/env node
/* DOM-level probe for query isolation on bundle replacement and new search.
 *
 *   node product/query_reset_probe.js [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Every result panel on the shipped page is QUERY-SPECIFIC: the sourced
 * answer, its evidence excerpts, the counter / adversarial / cluster /
 * content-coverage / relation-channel panels, the filter match list and the
 * decision detail panel all describe the result set they were rendered from.
 * Before this leg two paths could leave the previous query on screen:
 *
 *   1. renderBundle() reset SELECTED_ID but never hid/cleared #detail, so a
 *      decision panel from query A stayed open over query B's map — a
 *      decision that may not even exist in the new result set;
 *   2. run() cleared only prose/answerMeta/answerEvidence while starting a
 *      new question, so the previous query's counter, adversarial, cluster,
 *      coverage, relation and detail panels (plus its filter and zoom/pan)
 *      remained visible during the new retrieval and on failure.
 *
 * This probe boots the UNMODIFIED shipped page in product/dom_shim.js and
 * asserts the display contract only:
 *   - bundle_switch_closes_stale_detail
 *   - bundle_switch_replaces_all_result_panels
 *   - bundle_switch_preserves_bundle_bytes
 *   - new_query_start_clears_previous_panels
 *   - new_query_start_resets_filters_and_view
 *   - new_query_start_closes_detail_and_selection
 *   - failed_query_start_keeps_clean_panels_and_shows_error
 *   - reset_keeps_bundle_objects_untouched
 *
 * No retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function syntheticBundle(tag) {
  const mk = (id, extra) => Object.assign({
    decision_id: id, court: "BGER", language: "fr", docket_number: "4A_" + id,
    rank: 1, score: 0.9, snippet: "snippet " + tag + " " + id,
    regeste: "regeste " + tag, full_text: "texte " + tag, title: "",
    cluster_id: 1, x: 0.4, y: 0.3, counter_status: "none", provenance: {},
    canonical_url: "https://example.com/" + id, citation: "",
  }, extra || {});
  return {
    query: "question " + tag,
    query_variants: [],
    answer: {
      status: "ready", method: "method-" + tag, model: "model-" + tag,
      prose: "prose-" + tag + " cite " + tag + "-1",
      cited_decision_ids: [tag + "-1"],
      statements: [{ decision_id: tag + "-1", text: "excerpt-" + tag, concept: "c-" + tag, relevance: 0.9 }],
    },
    decisions: [
      mk(tag + "-1", {
        rank: 1, counter_status: "candidate-limiting",
        counter_evidence: "contre-" + tag, counter_evidence_verified: true,
        channels: ["adversarial.contrary"], cluster_id: 1,
      }),
      mk(tag + "-2", { rank: 2, cluster_id: 2, x: -0.4, y: -0.3 }),
    ],
    clusters: [
      { cluster_id: 1, size: 1, label: "cluster-" + tag + "-one", member_ids: [tag + "-1"] },
      { cluster_id: 2, size: 1, label: "cluster-" + tag + "-two", member_ids: [tag + "-2"] },
    ],
    relations: [
      { source: tag + "-1", target: tag + "-2", kind: "citation", confidence: 0.5 },
    ],
    provenance: {
      relations_provenance: {
        channel_state: "POPULATED",
        channel: { state: "POPULATED", n_relations: 1, measured: {} },
      },
    },
  };
}

function boot(bundle, html, fetchImpl) {
  const page = createPage({ html, bundle, search: "", fetchImpl });
  const noop = () => {};
  const ctx = new Proxy({}, {
    get(target, prop) { return prop in target ? target[prop] : noop; },
    set(target, prop, value) { target[prop] = value; return true; },
  });
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });
  page.runScripts();
  return page;
}

function el(page, id) { return page.registry.get(id); }
function htmlOf(page, id) { const e = el(page, id); return (e && e.innerHTML) || ""; }

async function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundleA = syntheticBundle("alpha");
  const bundleB = syntheticBundle("bravo");
  const bytesA0 = JSON.stringify(bundleA);
  const bytesB0 = JSON.stringify(bundleB);

  const invariants = {};
  const states = {};
  const ok = (name, condition, detail) => {
    invariants[name] = !!condition;
    states[name] = detail;
    return !!condition;
  };

  /* ---- path 1: replacing the bundle closes the previous detail ---------- */
  const page = boot(bundleA, html);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  page.evaluate('showDetail("alpha-1");focusCluster(1);');
  page.evaluate('document.getElementById("filter").value="alpha";draw();');
  const dA = el(page, "detail");
  const preDetail = !!(dA && (dA.style.display || "") === "block"
    && (dA.innerHTML || "").indexOf("alpha-1") !== -1);
  const prePanels = {
    counter: htmlOf(page, "counterList").indexOf("alpha-1") !== -1,
    adversarial: htmlOf(page, "adversarialList").indexOf("alpha-1") !== -1,
    clusters: htmlOf(page, "clusterList").indexOf("cluster-alpha-one") !== -1,
    coverage: htmlOf(page, "contentCoverage").indexOf("Couverture locale") !== -1,
    answerEvidence: htmlOf(page, "answerEvidence").indexOf("excerpt-alpha") !== -1,
    filterList: htmlOf(page, "filterResults").indexOf("alpha") !== -1,
  };

  page.context.__TEST_BUNDLE_B__ = bundleB;
  page.evaluate("renderBundle(__TEST_BUNDLE_B__);");
  const postDetail = el(page, "detail");
  const postDetailText = (postDetail && postDetail.innerHTML) || "";
  ok("bundle_switch_closes_stale_detail",
    preDetail && page.evaluate("SELECTED_ID") === null
      && (postDetail.style.display || "") === "none"
      && postDetailText === ""
      && postDetailText.indexOf("alpha-1") === -1,
    { pre_detail_open: preDetail, selected: page.evaluate("SELECTED_ID"),
      display: postDetail.style.display, inner_len: postDetailText.length });

  const postPanels = {
    counter: htmlOf(page, "counterList"),
    adversarial: htmlOf(page, "adversarialList"),
    clusters: htmlOf(page, "clusterList"),
    coverage: htmlOf(page, "contentCoverage"),
    relation: htmlOf(page, "relationChannel"),
    answerEvidence: htmlOf(page, "answerEvidence"),
  };
  const staleGone = !/alpha/.test(postPanels.counter + postPanels.adversarial
      + postPanels.clusters + postPanels.coverage + postPanels.relation
      + postPanels.answerEvidence)
    && !/cluster-alpha/.test(htmlOf(page, "clusterList"));
  const freshPresent = postPanels.counter.indexOf("bravo-1") !== -1
    && postPanels.adversarial.indexOf("bravo-1") !== -1
    && postPanels.clusters.indexOf("cluster-bravo-one") !== -1
    && postPanels.coverage.indexOf("Couverture locale") !== -1
    && postPanels.relation.indexOf("arête") !== -1
    && postPanels.answerEvidence.indexOf("excerpt-bravo") !== -1
    && htmlOf(page, "prose").indexOf("prose-bravo") !== -1;
  ok("bundle_switch_replaces_all_result_panels",
    prePanels.counter && prePanels.adversarial && prePanels.clusters
      && prePanels.coverage && prePanels.answerEvidence && prePanels.filterList
      && staleGone && freshPresent,
    { pre: prePanels, stale_gone: staleGone, fresh_present: freshPresent });

  const bytesOk = JSON.stringify(bundleA) === bytesA0 && JSON.stringify(bundleB) === bytesB0;
  ok("bundle_switch_preserves_bundle_bytes", bytesOk,
    { a_equal: JSON.stringify(bundleA) === bytesA0, b_equal: JSON.stringify(bundleB) === bytesB0 });

  /* ---- path 2: starting a new query clears everything synchronously ----- */
  const slow = boot(bundleA, html, () => new Promise(() => {})); // unresolved fetch
  slow.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  slow.evaluate(
    'document.getElementById("q").value="question suivante";' +
    'showDetail("alpha-1");focusCluster(1);' +
    'document.getElementById("filter").value="alpha";' +
    'document.getElementById("counterFilter").value="counter";' +
    'document.getElementById("langFilter").value="fr";' +
    'zoomAt(400,300,2);draw();');
  const preSlow = {
    detail_open: (el(slow, "detail").style.display || "") === "block",
    zoom: slow.evaluate("VIEW.scale"),
    filter: el(slow, "filter").value,
    counter_filter: el(slow, "counterFilter").value,
    lang_filter: el(slow, "langFilter").value,
    answer_evidence: htmlOf(slow, "answerEvidence").indexOf("excerpt-alpha") !== -1,
    clusters: htmlOf(slow, "clusterList").indexOf("cluster-alpha-one") !== -1,
  };
  // run() executes its reset synchronously before its first await.
  slow.evaluate("window.__LEX_RUN_PROMISE__ = run(); 1;");
  const afterSlow = {
    counter: htmlOf(slow, "counterList"),
    adversarial: htmlOf(slow, "adversarialList"),
    clusters: htmlOf(slow, "clusterList"),
    coverage: htmlOf(slow, "contentCoverage"),
    relation: htmlOf(slow, "relationChannel"),
    answer_evidence: htmlOf(slow, "answerEvidence"),
    prose: htmlOf(slow, "prose"),
    filter_results: htmlOf(slow, "filterResults"),
    detail_display: el(slow, "detail").style.display || "",
    detail_html: el(slow, "detail").innerHTML || "",
    selected: slow.evaluate("SELECTED_ID"),
    focus_cluster: slow.evaluate("FOCUS_CLUSTER"),
    kb_id: slow.evaluate("KB_ID"),
    view: JSON.parse(slow.evaluate("JSON.stringify(VIEW)")),
    view_zoom: el(slow, "viewZoom").textContent || "",
    result_count: el(slow, "resultCount").textContent || "",
    filter: el(slow, "filter").value,
    counter_filter: el(slow, "counterFilter").value,
    lang_filter: el(slow, "langFilter").value,
    bundle_is_null: slow.evaluate("BUNDLE === null"),
  };
  ok("new_query_start_clears_previous_panels",
    preSlow.answer_evidence && preSlow.clusters
      && afterSlow.counter === "—" && afterSlow.adversarial === "—"
      && afterSlow.clusters === "—" && afterSlow.coverage === ""
      && afterSlow.relation === "" && afterSlow.answer_evidence === ""
      && afterSlow.prose === "" && afterSlow.filter_results === ""
      && afterSlow.bundle_is_null,
    { pre: preSlow, after: afterSlow });
  ok("new_query_start_resets_filters_and_view",
    afterSlow.filter === "" && afterSlow.counter_filter === "all"
      && afterSlow.lang_filter === "all"
      && afterSlow.view.scale === 1 && afterSlow.view.ox === 0 && afterSlow.view.oy === 0
      && afterSlow.view_zoom === "×1.00" && afterSlow.result_count === "—",
    { pre_zoom: preSlow.zoom, pre_filter: preSlow.filter,
      filter: afterSlow.filter, counter_filter: afterSlow.counter_filter,
      lang_filter: afterSlow.lang_filter, view: afterSlow.view,
      view_zoom: afterSlow.view_zoom, result_count: afterSlow.result_count });
  ok("new_query_start_closes_detail_and_selection",
    preSlow.detail_open && afterSlow.detail_display === "none"
      && afterSlow.detail_html === "" && afterSlow.selected === null
      && afterSlow.focus_cluster === null && afterSlow.kb_id === null,
    { pre_detail_open: preSlow.detail_open, display: afterSlow.detail_display,
      selected: afterSlow.selected, focus_cluster: afterSlow.focus_cluster,
      kb_id: afterSlow.kb_id });

  /* ---- path 3: a failed new query keeps the clean state + names the error */
  const failing = boot(bundleA, html, () => Promise.reject(new Error("offline-probe")));
  failing.evaluate("document.getElementById('q').value='question en echec';"
    + "renderBundle(__TEST_BUNDLE__);fit();showDetail('alpha-1');");
  await failing.evaluate("run()");
  const afterFail = {
    counter: htmlOf(failing, "counterList"),
    adversarial: htmlOf(failing, "adversarialList"),
    clusters: htmlOf(failing, "clusterList"),
    answer_evidence: htmlOf(failing, "answerEvidence"),
    detail_display: el(failing, "detail").style.display || "",
    detail_html: el(failing, "detail").innerHTML || "",
    meta: htmlOf(failing, "answerMeta"),
    selected: failing.evaluate("SELECTED_ID"),
  };
  ok("failed_query_start_keeps_clean_panels_and_shows_error",
    afterFail.counter === "—" && afterFail.adversarial === "—"
      && afterFail.clusters === "—" && afterFail.answer_evidence === ""
      && afterFail.detail_display === "none" && afterFail.detail_html === ""
      && afterFail.selected === null
      && afterFail.meta.indexOf("offline-probe") !== -1
      && afterFail.meta.indexOf("method-alpha") === -1,
    afterFail);

  ok("reset_keeps_bundle_objects_untouched",
    JSON.stringify(bundleA) === bytesA0 && JSON.stringify(bundleB) === bytesB0,
    { a_equal: JSON.stringify(bundleA) === bytesA0, b_equal: JSON.stringify(bundleB) === bytesB0 });

  const failed = Object.keys(invariants).filter((k) => !invariants[k]);
  return {
    schema: "product-query-reset-probe/1",
    all_invariants: failed.length === 0,
    invariants,
    failed_invariants: failed,
    states,
    claim_ceiling:
      "Display-state only: asserts that replacing the query result bundle or starting a new question clears every previous-query panel, detail, selection, filter and zoom/pan before any new result is shown. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

module.exports = { measure, syntheticBundle };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const reportPromise = measure({ html: files[0] ? fs.readFileSync(files[0], "utf8") : undefined });
  reportPromise.then((report) => {
    const text = JSON.stringify(report, null, 1);
    if (out) {
      fs.mkdirSync(path.dirname(out), { recursive: true });
      fs.writeFileSync(out, text + "\n");
    }
    console.log(text);
    process.exit(report.all_invariants ? 0 : 1);
  });
}
