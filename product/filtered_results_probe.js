#!/usr/bin/env node
/* Probe for the filtered-results reading order on the query map.
 *
 *   node product/filtered_results_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §9 requires "search within current result set" and a decision detail
 * panel.  A map filter already narrows the points, but overlapping points and
 * off-view branches have no reading order, and a filtered canvas gives no way
 * to enumerate which decisions matched.  The shipped page now renders a
 * "Résultats filtrés" list while any filter (text, counter, language) is
 * active: exactly the rows surviving `filtered()`, sorted by retrieval rank
 * then decision_id, with the same status marks as the map, each a direct link
 * into the decision detail panel, an explicit count, a clear-filters button,
 * and an omission disclosure when the list cap truncates the matches.
 *
 * This probe boots the unmodified page in product/dom_shim.js and drives the
 * page's own renderBundle() / applyMapFilters() / openFilteredResult() /
 * clearMapFilters() wiring.  Display-only: bundle rows and geometry are never
 * mutated.  It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const EXEMPT = ["none", "cited", "supporting-candidate", "context", "unclassified"];

function isCounter(d) {
  return !!(d && d.counter_status && EXEMPT.indexOf(d.counter_status) === -1);
}

function clean(v) {
  return String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "");
}

function evidenceText(d) {
  const cit = Array.isArray(d.citation) ? d.citation.join(" ") : d.citation;
  return clean([
    d.decision_id, d.court, d.docket_number, d.title, d.regeste, d.snippet,
    d.full_text, d.counter_evidence, d.legal_area, cit,
  ].join(" ")).toLowerCase();
}

function rankOf(d) {
  if (!d || d.rank == null || d.rank === "") return Infinity;
  const n = Number(d.rank);
  return Number.isFinite(n) ? n : Infinity;
}

function sortRows(rows) {
  return rows.slice().sort((a, b) => {
    const ra = rankOf(a), rb = rankOf(b);
    if (ra !== rb) return ra < rb ? -1 : 1;
    const ai = String(a.decision_id), bi = String(b.decision_id);
    return ai < bi ? -1 : (ai > bi ? 1 : 0);
  });
}

function renderedIds(html) {
  const out = [];
  const re = /data-filtered-id="([^"]+)"/g;
  let m;
  while ((m = re.exec(html || "")) !== null) {
    out.push(m[1].replace(/&amp;/g, "&").replace(/&quot;/g, '"')
      .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#39;/g, "'"));
  }
  return out;
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function readPanel(page) {
  return page.evaluate(
    "(function(){const h=document.getElementById('filteredHeading');" +
    "const e=document.getElementById('filteredResults');" +
    "return {heading_hidden:!!(h&&h.hidden),el_hidden:!!(e&&e.hidden)," +
    "html:(e&&e.innerHTML)||''};})()"
  );
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("filtered_results_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });

  const noop = () => {};
  const ctx = {
    clearRect: noop, beginPath: noop, arc: noop, fill: noop, stroke: noop,
    moveTo: noop, lineTo: noop, setLineDash: noop, fillText: noop,
    measureText: () => ({ width: 0 }),
    globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
  };
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });

  page.runScripts();
  const decisions = options.bundle.decisions || [];
  const total = decisions.length;
  const max = page.evaluate("FILTERED_LIST_MAX");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");
  const before = geometry(page);

  const initial = readPanel(page);
  const invariant = {};
  invariant.panel_hidden_without_filters =
    initial.el_hidden === true && initial.heading_hidden === true &&
    renderedIds(initial.html).length === 0;

  function scenario(setup, expectedRows) {
    for (const [id, value] of Object.entries(setup)) {
      page.evaluate("(document.getElementById(" + JSON.stringify(id) + ")||{}).value=" +
        JSON.stringify(value) + ";");
    }
    page.evaluate("applyMapFilters();");
    const panel = readPanel(page);
    const expected = sortRows(expectedRows);
    const expectedShown = expected.slice(0, max).map((d) => String(d.decision_id));
    const ids = renderedIds(panel.html);
    const omitted = expected.length - expectedShown.length;
    const countOk = panel.html.indexOf(
      expected.length + " / " + total + " décision" + (total > 1 ? "s" : "") + " correspond"
    ) !== -1;
    const omissionOk = omitted > 0
      ? panel.html.indexOf(omitted + " autre") !== -1 && panel.html.indexOf("non listée") !== -1
      : panel.html.indexOf("non listée") === -1;
    return {
      shown: !panel.el_hidden && !panel.heading_hidden,
      ids,
      expected_count: expected.length,
      expected_shown: expectedShown,
      ids_match: JSON.stringify(ids) === JSON.stringify(expectedShown),
      unique: new Set(ids).size === ids.length,
      count_ok: countOk,
      omission_expected: omitted > 0,
      omission_disclosed: omissionOk,
      panel,
    };
  }

  // Language filter
  const languages = [...new Set(decisions.map((d) => d.language).filter(Boolean))];
  const langChoice = languages.find((l) =>
    decisions.some((d) => d.language === l) &&
    decisions.some((d) => d.language !== l)) || languages[0] || "all";
  const langSc = scenario({ filter: "", langFilter: langChoice, counterFilter: "all" },
    decisions.filter((d) => d.language === langChoice));
  invariant.lang_filter_renders_exact_rows =
    langSc.shown && langSc.ids_match && langSc.unique && langSc.count_ok;

  // Counter filter
  const counterSc = scenario({ filter: "", langFilter: "all", counterFilter: "counter" },
    decisions.filter(isCounter));
  invariant.counter_filter_renders_exact_rows =
    counterSc.shown && counterSc.ids_match && counterSc.unique && counterSc.count_ok;

  // Combined language + counter filter (intersection, not union)
  const combinedExpected = decisions.filter(
    (d) => d.language === langChoice && isCounter(d));
  const combinedSc = scenario({ filter: "", langFilter: langChoice, counterFilter: "counter" },
    combinedExpected);
  invariant.combined_filters_intersect =
    combinedSc.shown && combinedSc.ids_match && combinedSc.count_ok;

  // Text filter: the exact decision id is always present in its own haystack.
  const qDec = decisions[0];
  const qToken = qDec ? String(qDec.decision_id) : "";
  const textExpected = decisions.filter(
    (d) => evidenceText(d).indexOf(qToken.toLowerCase()) !== -1);
  const textSc = scenario({ filter: qToken, langFilter: "all", counterFilter: "all" },
    textExpected);
  invariant.text_filter_renders_exact_rows =
    textSc.shown && textSc.ids_match && textSc.unique && textSc.count_ok;

  // Rows must be ordered by retrieval rank, not bundle order.
  let ranksByOrder = [];
  if (textSc.ids.length) {
    const byId = new Map(decisions.map((d) => [String(d.decision_id), d]));
    ranksByOrder = textSc.ids.map((id) => rankOf(byId.get(id)));
  }
  invariant.rows_sorted_by_rank = ranksByOrder.every(
    (r, i) => i === 0 || ranksByOrder[i - 1] <= r);

  // A rendered row link opens the decision detail panel on that exact row.
  let detail = { opened_id: null, opened: false, panel_contains_id: false };
  const firstId = textSc.ids[0] || null;
  if (firstId) {
    page.evaluate("openFilteredResult(" + JSON.stringify(firstId) + ");");
    const detailEl = page.registry.get("detail");
    detail = {
      opened_id: page.evaluate("SELECTED_ID"),
      opened: !!(detailEl && detailEl.style.display === "block"),
      panel_contains_id: !!(detailEl && String(detailEl.innerHTML || "").indexOf(firstId) !== -1),
    };
  }
  invariant.filtered_row_click_opens_detail = firstId
    ? detail.opened === true && detail.opened_id === firstId && detail.panel_contains_id === true
    : detail.opened === false;

  // Cap disclosure: exercise the list cap if some single token matches > max.
  let cap = { exercised: false, expected_count: 0, shown_count: 0, omission_disclosed: true };
  if (decisions.length > max) {
    for (const token of ["e", "a", "i", "n", " "]) {
      const exp = decisions.filter((d) => evidenceText(d).indexOf(token) !== -1);
      if (exp.length <= max) continue;
      const sc = scenario({ filter: token, langFilter: "all", counterFilter: "all" }, exp);
      cap = {
        exercised: true,
        token,
        expected_count: exp.length,
        shown_count: sc.ids.length,
        omission_disclosed: sc.omission_disclosed,
      };
      invariant.cap_omission_disclosed = sc.ids.length === max &&
        sc.omission_expected === true && sc.omission_disclosed === true;
      break;
    }
    if (!cap.exercised) invariant.cap_omission_disclosed = true;
  } else {
    invariant.cap_omission_disclosed = true;
  }

  // An active filter survives a new/re-rendered bundle and the panel is
  // re-derived from the NEW bundle on renderBundle().
  page.evaluate("(document.getElementById('filter')||{}).value='';" +
    "(document.getElementById('langFilter')||{}).value='all';" +
    "(document.getElementById('counterFilter')||{}).value='counter';" +
    "applyMapFilters();");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const refreshPanel = readPanel(page);
  const counterExpected = sortRows(decisions.filter(isCounter)).slice(0, max)
    .map((d) => String(d.decision_id));
  invariant.filtered_results_refresh_with_bundle =
    refreshPanel.el_hidden === false &&
    JSON.stringify(renderedIds(refreshPanel.html)) === JSON.stringify(counterExpected);

  // Clear filters restores the full map, hides the panel and resets controls.
  page.evaluate("clearMapFilters();");
  const afterClear = readPanel(page);
  const filterVals = page.evaluate(
    "(function(){return {f:document.getElementById('filter').value," +
    "cf:document.getElementById('counterFilter').value," +
    "lf:document.getElementById('langFilter').value};})()"
  );
  const mapCount = page.evaluate("PTS.length");
  invariant.clear_filters_restores_full_map_and_hides_panel =
    afterClear.el_hidden === true && afterClear.heading_hidden === true &&
    renderedIds(afterClear.html).length === 0 &&
    filterVals.f === "" && filterVals.cf === "all" && filterVals.lf === "all" &&
    mapCount === total;

  const after = geometry(page);
  invariant.geometry_identical = before === after;

  return {
    schema: "product-filtered-results-probe/1",
    n_decisions: total,
    n_languages: languages.length,
    list_cap: max,
    lang_scenario: { chosen: langChoice, expected_count: langSc.expected_count,
      rendered_count: langSc.ids.length },
    counter_scenario: { expected_count: counterSc.expected_count,
      rendered_count: counterSc.ids.length },
    text_scenario: { query: qToken, expected_count: textSc.expected_count,
      rendered_count: textSc.ids.length },
    cap_disclosure: cap,
    detail,
    invariants: invariant,
  };
}

function main(argv) {
  const positional = [];
  let runId = null;
  let out = null;
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === "--run-id") runId = argv[++i];
    else if (argv[i] === "--out") out = argv[++i];
    else positional.push(argv[i]);
  }
  const bundlePath = positional[0];
  if (!bundlePath) {
    console.error("usage: node product/filtered_results_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("filtered results probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
