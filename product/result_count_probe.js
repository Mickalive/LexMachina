#!/usr/bin/env node
/* DOM-level probe for the map's result count and empty-filter disclosure.
 *
 *   node product/result_count_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §9 requires a "result count" and "search within current
 * result set".  The page updated the sidebar status only on load/progressive
 * events; narrowing the map with the toolbar filters left the status stale,
 * and a zero-match filter produced an unexplained blank canvas.  draw() now
 * writes the displayed-pool count into #resultCount, including an explicit
 * "aucun résultat" line when the active filter matches nothing.
 *
 * The probe drives the REAL page + committed fixture bundle:
 *
 *   - initial full pool count is visible and equals the bundle decision count;
 *   - a matching text filter narrows the count and names the active filter;
 *   - a zero-match filter renders an explicit empty-result line (never blank);
 *   - counter/language filters re-derive the count from the same bundle;
 *   - resetView() restores the full-pool count;
 *   - a progressive bundle refresh keeps the count coherent;
 *   - the bundle geometry is byte-identical throughout (display state only).
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: result_count_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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

function readState(page) {
  return JSON.parse(page.evaluate(`(function(){
    const el=document.getElementById('resultCount');
    return JSON.stringify({
      countText: el ? String(el.textContent || '') : null,
      hasCountEl: !!el,
      role: el ? (el.getAttribute('role') || '') : '',
      ariaLive: el ? (el.getAttribute('aria-live') || '') : '',
      pts: PTS.length,
      nDecisions: (BUNDLE && BUNDLE.decisions || []).length,
      filter: document.getElementById('filter').value,
      counterFilter: document.getElementById('counterFilter').value,
      langFilter: document.getElementById('langFilter').value
    });
  })()`));
}

function geometry(page) {
  return page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>[
    d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier
  ]))`);
}

function bodyText(d) {
  return [d.decision_id, d.court, d.docket_number, d.title, d.regeste,
    d.snippet, Array.isArray(d.citation) ? d.citation.join(" ") : d.citation]
    .join(" ").toLowerCase();
}

function isCounter(d) {
  const st = d && d.counter_status;
  return !!st && !["none", "cited", "supporting-candidate", "context", "unclassified"].includes(st);
}

function measure(options) {
  if (!options.bundle) throw new Error("result_count_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const initial = readState(page);
  const geomBefore = geometry(page);
  const decisions = bundle.decisions || [];
  const total = decisions.length;
  if (!total) throw new Error("fixture bundle has no decisions");
  const pick = decisions.find((d) => d.decision_id) || decisions[0];
  const pickedId = String(pick.decision_id || "");

  // 1. A matching text filter narrows the count through the real input listener.
  page.evaluate(`(function(){
    const el=document.getElementById('filter');el.value=${JSON.stringify(pickedId)};
    el.dispatchEvent('input',{});
    return true;
  })()`);
  const filtered = readState(page);
  const expectedMatch = decisions.filter((d) => bodyText(d).includes(pickedId.toLowerCase())).length;
  const geomAfterFilter = geometry(page);

  // 2. A zero-match filter must announce the empty pool instead of a blank map.
  page.evaluate(`(function(){
    const el=document.getElementById('filter');
    el.value='zzz-no-such-decision-zzz';el.dispatchEvent('input',{});
    return true;
  })()`);
  const empty = readState(page);

  // 3. Reset returns to the full unfiltered pool.
  page.evaluate("resetView();");
  const reset = readState(page);

  // 4. Counter filter: count the same predicate the page uses.
  const expectedCounter = decisions.filter(isCounter).length;
  page.evaluate(`(function(){
    const el=document.getElementById('counterFilter');el.value='counter';
    el.dispatchEvent('change',{});
    return true;
  })()`);
  const counter = readState(page);

  // 5. Language filter on a language that exists in the bundle.
  const lang = (decisions.find((d) => d.language) || {}).language || "de";
  const expectedLang = decisions.filter((d) => d.language === lang).length;
  page.evaluate(`(function(){
    resetView();
    const el=document.getElementById('langFilter');el.value=${JSON.stringify(lang)};
    el.dispatchEvent('change',{});
    return true;
  })()`);
  const langState = readState(page);

  // 6. Progressive bundle refresh still publishes the right count.
  page.evaluate("resetView();renderBundle(__TEST_BUNDLE__);");
  const refresh = readState(page);
  const geomAfter = geometry(page);

  // 7. An empty bundle clears the count without throwing.
  let emptyBundleOk = false;
  try {
    page.evaluate("renderBundle(Object.assign({}, __TEST_BUNDLE__, {decisions:[], clusters:[]}));");
    const s = readState(page);
    emptyBundleOk = s.countText === "" && s.pts === 0;
  } catch (err) {
    emptyBundleOk = false;
  }

  const fullText = `${total} décision${total > 1 ? "s" : ""} sur la carte`;

  const invariants = {
    count_element_present: initial.hasCountEl === true,
    count_is_live_status: initial.role === "status" && initial.ariaLive === "polite",
    initial_count_is_full_pool: initial.countText === fullText && initial.pts === total,
    text_filter_count_matches:
      filtered.countText.startsWith(`${expectedMatch} / ${total}`)
      && /filtre actif/.test(filtered.countText) && filtered.pts === expectedMatch,
    empty_filter_is_named:
      empty.countText.startsWith(`0 / ${total}`)
      && /aucun résultat/i.test(empty.countText) && empty.pts === 0,
    reset_restores_full_count: reset.countText === fullText && reset.pts === total
      && reset.filter === "",
    counter_filter_count_matches:
      counter.countText.startsWith(`${expectedCounter} / ${total}`)
      && counter.pts === expectedCounter,
    language_filter_count_matches:
      langState.countText.startsWith(`${expectedLang} / ${total}`)
      && langState.pts === expectedLang,
    refresh_keeps_full_count: refresh.countText === fullText && refresh.pts === total,
    empty_bundle_clears_count: emptyBundleOk,
    geometry_identical: geomBefore === geomAfter && geomBefore === geomAfterFilter,
  };
  const allInvariants = Object.values(invariants).every(Boolean);

  return {
    schema: "product-result-count-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    picks: {
      decision_id: pickedId,
      expected_match: expectedMatch,
      expected_counter: expectedCounter,
      language: lang,
      expected_language: expectedLang,
      total,
    },
    states: { initial, filtered, empty, reset, counter, lang: langState, refresh },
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

if (require.main === module) main();
module.exports = { measure, readState, geometry };
