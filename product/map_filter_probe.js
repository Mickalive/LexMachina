#!/usr/bin/env node
/* DOM-level probe for search-within-the-result-set + visible result count.
 *
 *   node product/map_filter_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires "search within current result set" and a visible
 * "result count".  The shipped toolbar filter previously matched only
 * decision_id/court/docket/snippet/citation, so a jurist searching a term that
 * exists in the decision's regeste, full_text, title, counter evidence, channel
 * or cluster label got an empty map with no explanation.  The page now
 * searches every locally inspectable text field and shows "<shown> / <total>
 * décisions affichées" (with an explicit empty-result message) from the points
 * draw() actually painted.
 *
 * This probe boots the unmodified page in product/dom_shim.js, drives the
 * page's OWN input wiring through dispatchEvent, and reports both the drawn
 * points and the #mapCount text.  It never touches the network, retrieval
 * settings, geometry or the bundle; a filter is display state only.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function syntheticBundle() {
  const base = (id, rank, extra) => Object.assign({
    decision_id: id, court: "BGER", language: "de", rank, score: 1 - rank / 10,
    snippet: "snippet " + rank, cluster_id: 0, x: 0, y: 0,
    counter_status: "none", canonical_url: "https://example.test/" + id,
    citation: "", channels: [],
  }, extra || {});
  return {
    query: "filter probe", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: [
      base("bge_1", 1, { full_text: "uniquealphaword appears only in the body" }),
      base("bge_2", 2, { snippet: "snippet two", regeste: "regeste uniquebetaword",
        cluster_id: 1 }),
      base("bge_3", 3, { snippet: "snippet three", counter_status: "candidate-limiting",
        counter_evidence: "uniquegammaword exception reasoning",
        counter_evidence_verified: true, counter_uncertainty: 0.4 }),
      base("bge_4", 4, { snippet: "", title: "uniquedeltatitle", cluster_id: 2 }),
      base("bge_5", 5, { snippet: "snippet five", cluster_id: 1,
        channels: ["adversarial.contrary"] }),
    ],
    clusters: [
      { cluster_id: 0, size: 1, label: "clusterlabeluniqueeps alpha branch" },
      { cluster_id: 1, size: 2, label: "cluster beta" },
      { cluster_id: 2, size: 1, label: "cluster gamma" },
    ],
    relations: [],
    provenance: {},
  };
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("map_filter_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);draw();");

  const input = page.registry.get("filter");
  const countEl = page.registry.get("mapCount");
  if (!input) throw new Error("query.html exposes no #filter input");
  if (!countEl) throw new Error("query.html exposes no #mapCount element");

  const ids = () => JSON.parse(page.evaluate(
    "JSON.stringify(PTS.map(p=>p.decision_id))"
  ));
  const countText = () => page.evaluate("document.getElementById('mapCount').innerHTML");
  const setFilter = (value) => {
    input.value = value;
    input.dispatchEvent("input", {});
    return { ids: ids(), count: countText() };
  };

  const snapshot = () => page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
  );

  // Real committed fixture: all decisions draw, and a token that lives only in
  // a decision's regeste/full_text still finds that decision.
  const real = { total: (options.bundle.decisions || []).length };
  real.initial = { ids: ids(), count: countText() };
  const realToken = page.evaluate(`(function(){
    const ds=BUNDLE.decisions||[];
    for(const d of ds){
      const legacy=[d.decision_id,d.court,d.docket_number,d.snippet,
        Array.isArray(d.citation)?d.citation.join(" "):d.citation]
        .filter(Boolean).join(" ").toLowerCase();
      const local=[d.regeste,d.full_text,d.title,d.counter_evidence]
        .filter(Boolean).join(" ").toLowerCase();
      const m=/([a-zà-ÿ0-9._/-]{8,})/i.exec(local);
      if(m&&!legacy.includes(m[1]))return JSON.stringify({id:d.decision_id,token:m[1]});
    }
    return "null";
  })()`);
  if (realToken) {
    const pick = JSON.parse(realToken);
    real.local_field_token = pick;
    const hit = setFilter(pick.token);
    real.local_field_hit = { ids: hit.ids, count: hit.count,
      includes_decision: hit.ids.includes(pick.id) };
  }
  setFilter("");

  // Deterministic synthetic bundle: every locally inspectable field is searched.
  page.evaluate("renderBundle(" + JSON.stringify(syntheticBundle()) + ");draw();");
  const before = snapshot();
  const states = {};
  states.initial = { ids: ids(), count: countText() };
  const terms = {
    full_text: "uniquealphaword",
    regeste: "uniquebetaword",
    counter_evidence: "uniquegammaword",
    title: "uniquedeltatitle",
    cluster_label: "clusterlabeluniqueeps",
    channel: "adversarial.contrary",
  };
  states.hits = {};
  for (const [field, term] of Object.entries(terms)) {
    const r = setFilter(term);
    states.hits[field] = { token: term, ids: r.ids, count: r.count };
  }
  states.empty = setFilter("zzzz-no-such-token");
  states.cleared = setFilter("");

  // Counter filter still behaves and count reflects the filtered points.
  const cf = page.registry.get("counterFilter");
  cf.value = "counter";
  page.evaluate("draw();");
  states.counter_filter = { ids: ids(), count: countText() };
  cf.value = "all";
  page.evaluate("draw();");

  // A new bundle redraws the count against that bundle (filter is cleared).
  page.evaluate("renderBundle(" + JSON.stringify(syntheticBundle()) + ");draw();");
  states.new_bundle = { ids: ids(), count: countText() };

  const after = snapshot();
  const geometryIdentical = before === after;

  const has = (h, id) => h.ids.includes(id);
  const invariants = {
    real_fixture_all_drawn: real.initial.ids.length === real.total
      && real.initial.count.indexOf(real.initial.ids.length + " / " + real.total) === 0,
    real_local_field_search_finds_decision: !real.local_field_token
      || (real.local_field_hit.includes_decision === true
          && real.local_field_hit.ids.length < real.total),
    full_text_is_searchable: has(states.hits.full_text, "bge_1"),
    regeste_is_searchable: has(states.hits.regeste, "bge_2"),
    counter_evidence_is_searchable: has(states.hits.counter_evidence, "bge_3"),
    title_is_searchable: has(states.hits.title, "bge_4"),
    cluster_label_is_searchable: has(states.hits.cluster_label, "bge_1"),
    discovery_channel_is_searchable: has(states.hits.channel, "bge_5"),
    empty_filter_reports_zero_and_message: states.empty.ids.length === 0
      && states.empty.count.indexOf("0 / 5") === 0
      && states.empty.count.indexOf("aucun résultat") !== -1,
    clearing_filter_restores_all_points: states.cleared.ids.length === 5
      && states.cleared.count.indexOf("5 / 5") === 0,
    counter_filter_keeps_count_honest: states.counter_filter.ids.length === 1
      && states.counter_filter.ids[0] === "bge_3"
      && states.counter_filter.count.indexOf("1 / 5") === 0,
    new_bundle_resets_count: states.new_bundle.ids.length === 5
      && states.new_bundle.count.indexOf("5 / 5") === 0,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-map-filter-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    real_fixture: real,
    states,
    synthetic_total: 5,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page searches and counts from an already-loaded bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--run-id") { runId = argv[++i]; continue; }
    if (argv[i] === "--out") { outPath = argv[++i]; continue; }
    if (!bundlePath) { bundlePath = argv[i]; continue; }
    if (!htmlPath) { htmlPath = argv[i]; continue; }
  }
  if (!bundlePath) {
    console.error("usage: node product/map_filter_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const report = measure({
    bundle: loadBundle(bundlePath),
    bundlePath: path.resolve(bundlePath),
    html: htmlPath ? fs.readFileSync(htmlPath, "utf8") : null,
    runId,
  });
  const json = JSON.stringify(report, null, 2);
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(path.resolve(outPath), json + "\n");
  }
  console.log(json);
  process.exit(report.all_invariants ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure, syntheticBundle };
