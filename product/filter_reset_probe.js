#!/usr/bin/env node
/* DOM-level probe for the query map's in-result-set search, live result count,
 * empty state and reset control (FAST-MVP map usability).
 *
 *   node product/filter_reset_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires "result count", "search within current result set"
 * and "reset / fit view".  Before this delta the text filter searched only a
 * decision's id/court/docket/snippet/citation, so a doctrine term that appears
 * in the REGESTE, the court name, the legal area or the verbatim counter
 * evidence was unfindable on the map even though the detail panel showed it to
 * the jurist after a click.  There was also no live count of what the filters
 * left on the map, no message when a filter matched nothing, and no way to
 * clear text + language + counter filters, cluster focus, selection and
 * keyboard focus in one action.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, patches only
 * the `cv.getContext("2d")` acquisition with a recording context, and drives
 * the page's OWN input/click/keydown wiring — never a predicate copy.  It
 * proves:
 *
 *   - a regeste-only term now selects exactly the rows whose regeste carries it
 *     (and the legacy snippet-only filter could not have found them);
 *   - the result count describes the DRAWN set, not the retrieved pool;
 *   - a filter that matches nothing shows an explicit empty state, and an empty
 *     RETRIEVAL shows a different message;
 *   - the reset control clears the text/language/counter filters, cluster
 *     focus, selection and keyboard focus, returning to every retrieved row;
 *   - geometry, ranks and cluster ids are byte-identical throughout
 *     (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("filter_reset_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(
    path.join(__dirname, "static", "query.html"), "utf8"
  );

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  for (const id of ["filter", "counterFilter", "langFilter", "reset", "resultCount", "emptyState", "detail"]) {
    if (!page.registry.get(id)) throw new Error("query.html exposes no #" + id + " to the dom_shim");
  }

  /* Patch ONLY the context acquisition, before the inline page script evaluates
   * `const cv=..., ctx=cv.getContext("2d")`.  draw() itself is untouched. */
  const recording = recordingContext();
  cv.getContext = () => recording;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const filterEl = page.registry.get("filter");
  const counterEl = page.registry.get("counterFilter");
  const langEl = page.registry.get("langFilter");
  const resetEl = page.registry.get("reset");
  const countEl = page.registry.get("resultCount");
  const emptyEl = page.registry.get("emptyState");
  const detailEl = page.registry.get("detail");

  const total = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");
  if (!total) throw new Error("fixture bundle drew no decisions to filter");

  /* Display-only invariant: identity, geometry, rank and cluster must survive a
   * full filter/reset cycle untouched. */
  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();

  const drawnIds = () => JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
  const drawCount = () => page.evaluate("PTS.length");
  const countText = () => String(countEl.textContent || "");
  const emptyState = () => ({ hidden: emptyEl.hidden === true, html: String(emptyEl.innerHTML || "") });

  function typeFilter(term) {
    filterEl.value = term;
    filterEl.dispatchEvent("input", {});
  }

  const states = {};

  /* Baseline: every retrieved decision on the map, a count, no empty state. */
  states.baseline = {
    drawn: drawCount(),
    total,
    count_text: countText(),
    empty: emptyState(),
  };

  /* A regeste-only term.  The probe reads the bundle itself to prove the term
   * is genuinely invisible to the LEGACY snippet-only search text, so the
   * assertion cannot pass tautologically on a page that did not broaden it. */
  const TERM_REGESTE = "mahnung";
  const legacyHits = JSON.parse(
    page.evaluate(`(function(){
      function legacy(d){
        const c=Array.isArray(d.citation)?d.citation.join(" "):(d.citation||"");
        return [d.decision_id,d.court,d.docket_number,d.snippet,c].join(" ").toLowerCase();
      }
      return JSON.stringify((BUNDLE.decisions||[]).filter(d=>legacy(d).includes(${JSON.stringify(TERM_REGESTE)}))
        .map(d=>d.decision_id));
    })()`)
  );
  const regesteRows = JSON.parse(
    page.evaluate(`(function(){
      function legacy(d){
        const c=Array.isArray(d.citation)?d.citation.join(" "):(d.citation||"");
        return [d.decision_id,d.court,d.docket_number,d.snippet,c].join(" ").toLowerCase();
      }
      return JSON.stringify((BUNDLE.decisions||[]).filter(d=>
        String(d.regeste||"").toLowerCase().includes(${JSON.stringify(TERM_REGESTE)}) &&
        !legacy(d).includes(${JSON.stringify(TERM_REGESTE)})
      ).map(d=>d.decision_id));
    })()`)
  );
  typeFilter(TERM_REGESTE);
  states.regeste_term = {
    term: TERM_REGESTE,
    legacy_hits: legacyHits,
    regeste_only_rows: regesteRows,
    drawn_ids: drawnIds(),
    count_text: countText(),
    empty: emptyState(),
  };

  /* A term that matches nothing must say so instead of leaving a blank map. */
  typeFilter("zzzz-no-such-term-zzzz");
  states.no_match = {
    drawn: drawCount(),
    count_text: countText(),
    empty: emptyState(),
  };

  /* A non-default language + counter filter, then the reset control: the page's
   * own click handler must restore all defaults and every retrieved row. */
  filterEl.value = "";
  counterEl.value = "counter";
  langEl.value = "it";
  page.evaluate("draw()");
  /* Put the page in a non-default focus/selection state too. */
  page.evaluate("draw();");
  cv.dispatchEvent("keydown", { key: "ArrowRight" });
  const focusedBefore = page.evaluate("KB_ID");
  page.evaluate("(function(){const d=(BUNDLE.decisions||[])[0];if(d)showDetail(d.decision_id);})()");
  page.evaluate("focusCluster((BUNDLE.clusters&&BUNDLE.clusters[0])?BUNDLE.clusters[0].cluster_id:0);");
  states.before_reset = {
    counter_filter: counterEl.value,
    lang_filter: langEl.value,
    focused_id: focusedBefore,
    selected_id: page.evaluate("SELECTED_ID"),
    focus_cluster: page.evaluate("FOCUS_CLUSTER"),
    detail_display: detailEl.style.display || "none",
    drawn: drawCount(),
  };

  resetEl.click();
  states.after_reset = {
    counter_filter: counterEl.value,
    lang_filter: langEl.value,
    filter_text: filterEl.value,
    focused_id: page.evaluate("KB_ID"),
    selected_id: page.evaluate("SELECTED_ID"),
    focus_cluster: page.evaluate("FOCUS_CLUSTER"),
    detail_display: detailEl.style.display || "none",
    drawn: drawCount(),
    total,
    count_text: countText(),
    empty: emptyState(),
    drawn_ids: drawnIds(),
  };

  /* An empty RETRIEVAL (no decisions at all) must be distinguished from a
   * filter that matched nothing. */
  page.evaluate("renderBundle(Object.assign({},__TEST_BUNDLE__,{decisions:[],clusters:[],relations:[]}));draw();");
  states.empty_retrieval = {
    drawn: drawCount(),
    empty: emptyState(),
    count_text: countText(),
  };
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const after = snapshot();
  const geometryIdentical = before === after;

  const filteredCount = states.regeste_term.drawn_ids.length;
  const resultCountDescribesDrawn =
    filteredCount > 0 &&
    filteredCount < total &&
    states.baseline.count_text.includes(String(total)) &&
    states.baseline.count_text.indexOf(" / ") === -1 &&
    states.regeste_term.count_text.includes(filteredCount + " / " + total);

  const invariants = {
    regeste_search_selects_rows:
      regesteRows.length > 0 &&
      states.regeste_term.drawn_ids.length === regesteRows.length &&
      regesteRows.every((id) => states.regeste_term.drawn_ids.includes(id)),
    legacy_filter_would_have_missed:
      legacyHits.length === 0 && regesteRows.length > 0,
    result_count_describes_drawn: !!resultCountDescribesDrawn,
    no_match_shows_empty_state:
      states.no_match.drawn === 0 &&
      states.no_match.empty.hidden === false &&
      states.no_match.empty.html.length > 0,
    empty_retrieval_has_distinct_message:
      states.empty_retrieval.drawn === 0 &&
      states.empty_retrieval.empty.hidden === false &&
      states.empty_retrieval.empty.html !== states.no_match.empty.html &&
      /récupération/i.test(states.empty_retrieval.empty.html),
    reset_clears_all_filters:
      states.after_reset.counter_filter === "all" &&
      states.after_reset.lang_filter === "all" &&
      states.after_reset.filter_text === "",
    reset_clears_focus_and_selection:
      states.after_reset.focused_id === null &&
      states.after_reset.selected_id === null &&
      states.after_reset.focus_cluster === null &&
      states.after_reset.detail_display === "none",
    reset_restores_full_map:
      states.after_reset.drawn === total &&
      states.after_reset.drawn_ids.length === total &&
      states.after_reset.empty.hidden === true,
    pre_reset_was_actually_modified:
      states.before_reset.counter_filter === "counter" &&
      states.before_reset.lang_filter === "it" &&
      states.before_reset.focused_id != null &&
      states.before_reset.focus_cluster != null,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-filter-reset-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: total,
    n_clusters: nClusters,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page renders for real filter/reset/keydown events over an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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
    console.error("usage: node product/filter_reset_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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
