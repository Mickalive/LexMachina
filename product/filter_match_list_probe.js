#!/usr/bin/env node
/* DOM-level probe for the filter match list ("search within the current
 * result set", QUERY_MAP_MVP §9).
 *
 *   node product/filter_match_list_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The toolbar filter already reduced the map to the matching points and the
 * toolbar counted them — but a count does not NAME the matches, so a jurist
 * searching within the 100–300 decision result set had to hunt the surviving
 * canvas points one by one (or click each cluster's member list and hope).
 * §9 asks for "search within current result set"; an enumerable result set is
 * the search, the map is the geometry.
 *
 * The list is deliberately read from PTS — the very array draw() just
 * computed from filtered() — so list, count and canvas are one computation
 * per frame and can never drift apart.  Neutral filter => empty panel, so the
 * sidebar is byte-for-byte the pre-filter layout.
 *
 * This probe boots the UNMODIFIED shipped page in product/dom_shim.js and
 * asserts:
 *   1. no_list_without_filter      - neutral filters render an empty panel;
 *   2. filter_names_exact_matches  - an isolating term lists exactly that row,
 *                                    wired to openFilterHit();
 *   3. list_agrees_with_map_count  - heading, PTS and #resultCount agree;
 *   4. hit_opens_the_detail_panel - openFilterHit() selects and opens the
 *                                    same decision panel a map click opens;
 *   5. neutral_filter_clears_list - returning to neutral empties the panel;
 *   6. empty_result_disclosure    - a matchless filter says so instead of
 *                                    rendering a stale list;
 *   7. truncation_disclosure      - >40 matches list 40 and disclose the rest;
 *   8. filter_preserves_bundle_bytes - rows, clusters, geometry untouched.
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.  Inline `onclick` wiring is asserted as hook text (the DOM shim does
 * not compile inline handlers); the handler itself is executed directly.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const FILTER_HITS_LIMIT = 40;

/* Two decision_ids each present in exactly one row's searchable evidence, so
 * filtering on the second id provably excludes the first on ANY bundle. */
function isolatedIds(bundle) {
  const rows = bundle.decisions || [];
  const evidence = (x) => String(
    [x.decision_id, x.court, x.docket_number, x.title, x.regeste, x.snippet,
      x.full_text, x.counter_evidence, x.legal_area,
      Array.isArray(x.citation) ? x.citation.join(" ") : x.citation].join(" ")
  ).toLowerCase();
  const iso = rows.filter((d) => {
    const q = String(d.decision_id || "").trim().toLowerCase();
    return q.length >= 4 && rows.filter((x) => evidence(x).includes(q)).length === 1;
  });
  if (iso.length < 2) throw new Error("filter_match_list_probe: bundle needs two isolatable decision_ids");
  return { target: iso[0].decision_id, other: iso[1].decision_id };
}

function syntheticBundle() {
  const row = (id, language, cluster_id, x, y, rank, snippet, extra) => ({
    decision_id: id, court: "BGER", language, docket_number: "4A_" + rank + "/2026",
    rank, score: 1 - rank / 10, snippet, regeste: "", full_text: "", title: "",
    cluster_id, x, y, counter_status: "none", provenance: {},
    canonical_url: "https://example.com/" + id, citation: "", ...(extra || {}),
  });
  return {
    query: "question synthétique",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: ["rev-c"] },
    decisions: [
      row("rev-alpha", "fr", 0, -0.8, 0.6, 1, "loyer loyer", {}),
      row("rev-bravo", "de", 0, -0.3, 0.2, 2, "miete miete", {}),
      row("rev-cible", "fr", 1, 0.5, -0.4, 3, "kündigung kündigung", {
        counter_status: "candidate-limiting",
        counter_evidence: "Le tribunal s'écarte de la solution précédente.",
      }),
      row("rev-delta", "it", 1, 0.8, 0.7, 4, "disdetta disdetta", {}),
    ],
    clusters: [
      { cluster_id: 0, size: 2, label: "C0", member_ids: ["rev-alpha", "rev-bravo"] },
      { cluster_id: 1, size: 2, label: "C1", member_ids: ["rev-cible", "rev-delta"] },
    ],
    relations: [],
    provenance: {},
  };
}

/* 45 rows that all share one searchable token, for the truncation leg. */
function truncationBundle() {
  const decisions = [];
  for (let i = 0; i < 45; i++) {
    decisions.push({
      decision_id: "big-" + String(i).padStart(2, "0"),
      court: "BGER", language: "fr", docket_number: "5A_" + i + "/2026",
      rank: i + 1, score: 1 - i / 100,
      snippet: "clause de loyer abusive " + i, regeste: "", full_text: "", title: "",
      cluster_id: i % 3, x: -0.9 + (i % 15) / 10, y: -0.9 + Math.floor(i / 15) / 5,
      counter_status: "none", provenance: {},
      canonical_url: "https://example.com/big-" + i, citation: "",
    });
  }
  return {
    query: "loyer", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions,
    clusters: [0, 1, 2].map((c) => ({
      cluster_id: c, size: decisions.filter((d) => d.cluster_id === c).length,
      label: "C" + c,
      member_ids: decisions.filter((d) => d.cluster_id === c).slice(0, 50).map((d) => d.decision_id),
    })),
    relations: [], provenance: {},
  };
}

function bootPage(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  const noop = () => {};
  const strokes = [];
  const rec = {
    strokes,
    ctx: {
      clearRect: noop, beginPath: noop, arc: (x, y, r) => strokes.push({ x, y, r }),
      fill: noop, stroke: noop, moveTo: noop, lineTo: noop, setLineDash: noop,
      fillText: noop, measureText: () => ({ width: 0 }),
      globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
    },
  };
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => rec.ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  return { page, rec };
}

/* Excerpt leg (MVP §9): a listed hit must show the bounded local evidence that
 * matched, with upstream <mark> tags stripped and all markup escaped.  This
 * dedicated fixture pins the three display invariants independently of the
 * bundle being probed; the probe adds a per-bundle presence check as well. */
function excerptCases(html) {
  const longSnippet = "remplissage ".repeat(3)
    + "<script>alert(1)</script> <mark>loyer</mark> abusif " + "suite ".repeat(30);
  const bundle = {
    query: "loyer", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: [
      { decision_id: "ex-1", court: "BGER", language: "fr", docket_number: "4A_1/2026",
        rank: 1, score: 0.9, snippet: longSnippet, regeste: "", full_text: "", title: "",
        cluster_id: 0, x: 0, y: 0, counter_status: "none", provenance: {},
        canonical_url: "https://example.com/ex-1", citation: "" },
      { decision_id: "ex-2", court: "BGER", language: "de", docket_number: "4A_2/2026",
        rank: 2, score: 0.8, snippet: "autre contenu sans le terme", regeste: "",
        full_text: "", title: "", cluster_id: 0, x: 0.1, y: 0.1,
        counter_status: "none", provenance: {},
        canonical_url: "https://example.com/ex-2", citation: "" },
    ],
    clusters: [{ cluster_id: 0, size: 2, label: "ex", member_ids: ["ex-1", "ex-2"] }],
    relations: [], provenance: {},
  };
  const { page } = bootPage(bundle, html);
  const filter = page.registry.get("filter");
  const results = page.registry.get("filterResults");
  filter.value = "loyer";
  page.evaluate("draw();");
  const htmlOut = (results && results.innerHTML) || "";
  const m = htmlOut.match(/<div class="hit-excerpt">([\s\S]*?)<\/div>/);
  const excerpt = m ? m[1] : "";
  const plain = excerpt.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
  const inv = {};
  const st = {};
  inv.hit_excerpt_shows_matched_term =
    htmlOut.indexOf('data-hit-id="ex-1"') !== -1 &&
    htmlOut.indexOf('data-hit-id="ex-2"') === -1 &&
    excerpt.toLowerCase().indexOf("loyer") !== -1;
  st.hit_excerpt_shows_matched_term = {
    excerpt_len: plain.length,
    has_term: excerpt.toLowerCase().indexOf("loyer") !== -1,
    ex2_listed: htmlOut.indexOf('data-hit-id="ex-2"') !== -1,
  };
  inv.hit_excerpt_strips_markup_and_escapes_html =
    excerpt.indexOf("<mark") === -1 &&
    excerpt.indexOf("<script") === -1 &&
    excerpt.indexOf("&lt;script&gt;") !== -1 &&
    excerpt.indexOf("&lt;/script&gt;") !== -1;
  st.hit_excerpt_strips_markup_and_escapes_html = {
    raw_mark: excerpt.indexOf("<mark") !== -1,
    raw_script: excerpt.indexOf("<script") !== -1,
    escaped_script: excerpt.indexOf("&lt;script&gt;") !== -1,
  };
  inv.hit_excerpt_bounds_long_evidence =
    plain.length <= 165 &&
    excerpt.indexOf("…") !== -1 &&
    excerpt.trim().indexOf("…") === 0 &&
    /…\s*$/.test(excerpt.trim());
  st.hit_excerpt_bounds_long_evidence = {
    plain_len: plain.length,
    leading_ellipsis: excerpt.trim().indexOf("…") === 0,
    trailing_ellipsis: /…\s*$/.test(excerpt.trim()),
  };
  return { invariants: inv, states: st };
}

function hasLocalEvidenceText(row) {
  return [row.snippet, row.regeste, row.title, row.full_text, row.counter_evidence]
    .map((v) => String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "").trim())
    .some((v) => v.length > 0);
}

function measure(options) {
  const opts = options || {};
  const bundle = opts.bundle || syntheticBundle();
  const html = opts.html != null
    ? (opts.html.indexOf("<!DOCTYPE html") === 0 ? opts.html : fs.readFileSync(opts.html, "utf8"))
    : fs.readFileSync(HTML_PATH, "utf8");

  const { page } = bootPage(bundle, html);
  const filter = page.registry.get("filter");
  const counterFilter = page.registry.get("counterFilter");
  const langFilter = page.registry.get("langFilter");
  const results = page.registry.get("filterResults");
  const resultCount = page.registry.get("resultCount");
  const detail = page.registry.get("detail");
  if (!results) throw new Error("query.html exposes no #filterResults panel");
  const { target, other } = isolatedIds(bundle);

  const listHtml = () => results.innerHTML || "";
  const rowIds = () => Array.from(listHtml().matchAll(/data-hit-id="([^"]*)"/g)).map((m) => m[1]);
  const headingCount = () => {
    const m = listHtml().match(/Résultats du filtre · (\d+)/);
    return m ? Number(m[1]) : null;
  };
  const ptsLen = () => page.evaluate("PTS.length");
  const countText = () => (resultCount && resultCount.textContent) || "";
  const bytesOf = () => page.evaluate(
    "JSON.stringify({d:(BUNDLE.decisions||[]),c:(BUNDLE.clusters||[]),r:(BUNDLE.relations||[])})"
  );
  const geometryOf = () => JSON.stringify(
    (bundle.decisions || []).map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const resetFilters = () => {
    filter.value = "";
    counterFilter.value = "all";
    langFilter.value = "all";
    page.evaluate("draw();");
  };

  const beforeBytes = bytesOf();
  const beforeGeometry = geometryOf();
  const invariants = {};
  const states = {};
  const ok = (name, condition, detailState) => {
    invariants[name] = !!condition;
    if (detailState !== undefined) states[name] = detailState;
    return !!condition;
  };

  /* ---- 1: neutral filters render no list at all ----------------------- */
  resetFilters();
  ok("no_list_without_filter", listHtml() === "", { html: listHtml() });

  /* ---- 2: an isolating term names exactly that row -------------------- */
  filter.value = String(other).toLowerCase();
  page.evaluate("draw();");
  const ids = rowIds();
  ok("filter_names_exact_matches",
    ids.length === 1 && ids[0] === other && headingCount() === 1 &&
    listHtml().indexOf('onclick="return openFilterHit(this.dataset.hitId)"') !== -1,
    { listed: ids, heading: headingCount(), pts: ptsLen(), target: other });

  /* ---- excerpt: a listed hit shows bounded local evidence ------------- */
  const targetRow = (bundle.decisions || []).find((d) => d.decision_id === other);
  const targetRowHtml = (() => {
    const m = listHtml().match(new RegExp('<li[^>]*>[\\s\\S]*?data-hit-id="'
      + String(other).replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + '[\\s\\S]*?</li>'));
    return m ? m[0] : "";
  })();
  const expectExcerpt = targetRow ? hasLocalEvidenceText(targetRow) : false;
  const targetExcerpt = (targetRowHtml.match(/<div class="hit-excerpt">([\s\S]*?)<\/div>/) || ["", ""])[1];

  /* ---- 4: the hit opens the same detail panel a map click opens -------- */
  page.evaluate("openFilterHit(" + JSON.stringify(other) + ");");
  ok("hit_opens_the_detail_panel",
    page.evaluate("SELECTED_ID") === other && (detail.innerHTML || "").indexOf(other) !== -1,
    { selected: page.evaluate("SELECTED_ID"), detail_has_hit: (detail.innerHTML || "").indexOf(other) !== -1 });

  /* ---- 3: heading, PTS and the toolbar count agree --------------------- */
  resetFilters();
  langFilter.value = "fr";
  page.evaluate("draw();");
  const heading = headingCount();
  const pts = ptsLen();
  const countNum = Number((countText().match(/^(\d+) \//) || [0, 0])[1]);
  ok("list_agrees_with_map_count",
    heading !== null && heading === pts && countNum === pts && pts > 1 &&
    rowIds().length === Math.min(pts, FILTER_HITS_LIMIT),
    { heading, pts, result_count: countNum, listed: rowIds().length });

  /* ---- 5: back to neutral empties the panel --------------------------- */
  resetFilters();
  ok("neutral_filter_clears_list", listHtml() === "", { html: listHtml() });

  /* ---- 6: a matchless filter says so, map and list both empty ---------- */
  filter.value = "zzz-aucune-decision-ne-correspond";
  page.evaluate("draw();");
  ok("empty_result_disclosure",
    ptsLen() === 0 && listHtml().indexOf("Aucune décision ne correspond au filtre actif.") !== -1 &&
    countText().indexOf("0 /") === 0,
    { pts: ptsLen(), html: listHtml().slice(0, 200), count: countText() });

  /* ---- 7: >40 matches list 40 and disclose the rest ------------------- */
  resetFilters();
  const big = truncationBundle();
  const { page: bigPage } = bootPage(big, html);
  const bigFilter = bigPage.registry.get("filter");
  const bigResults = bigPage.registry.get("filterResults");
  bigFilter.value = "loyer";
  bigPage.evaluate("draw();");
  const bigHtml = bigResults.innerHTML || "";
  const bigRows = Array.from(bigHtml.matchAll(/data-hit-id="/g)).length;
  ok("truncation_disclosure",
    bigRows === FILTER_HITS_LIMIT &&
    bigHtml.indexOf("… 5 autres résultats non listés") !== -1 &&
    bigHtml.indexOf("liste limitée à " + FILTER_HITS_LIMIT) !== -1 &&
    (bigPage.evaluate("PTS.length")) === 45,
    { listed: bigRows, pts: bigPage.evaluate("PTS.length"),
      has_disclosure: bigHtml.indexOf("… 5 autres résultats non listés") !== -1 });

  /* ---- 8: display state only ------------------------------------------ */
  ok("filter_preserves_bundle_bytes",
    bytesOf() === beforeBytes && geometryOf() === beforeGeometry,
    { bytes_equal: bytesOf() === beforeBytes, geometry_equal: geometryOf() === beforeGeometry });

  const excerpt = excerptCases(html);
  excerpt.invariants.hit_excerpt_matches_local_evidence =
    expectExcerpt
      ? (targetExcerpt.length > 0 && targetExcerpt.indexOf("<mark") === -1)
      : targetExcerpt.length === 0;
  excerpt.states.hit_excerpt_matches_local_evidence = {
    target: other,
    expected: expectExcerpt,
    rendered_len: targetExcerpt.length,
    raw_mark: targetExcerpt.indexOf("<mark") !== -1,
  };
  const allInvariants = Object.assign({}, invariants, excerpt.invariants);
  const failed = Object.keys(allInvariants).filter((k) => !allInvariants[k]);
  return {
    schema: "product-filter-match-list-probe/1",
    n_decisions: (bundle.decisions || []).length,
    target,
    other,
    all_invariants: failed.length === 0,
    invariants,
    excerpt_invariants: excerpt.invariants,
    failed_invariants: failed,
    states,
    excerpt_states: excerpt.states,
    claim_ceiling:
      "Display-state only: asserts that the toolbar filter enumerates the same matches the map paints, one click from the decision panel, and shows bounded escaped evidence excerpts for the matches. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

module.exports = { measure, syntheticBundle, truncationBundle, isolatedIds };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const bundlePath = files[0];
  const htmlPath = files[1];
  const report = measure({
    bundle: bundlePath ? JSON.parse(fs.readFileSync(bundlePath, "utf8")) : undefined,
    html: htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined,
  });
  const text = JSON.stringify(report, null, 1);
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text + "\n");
  }
  console.log(text);
  process.exit(report.all_invariants ? 0 : 1);
}
