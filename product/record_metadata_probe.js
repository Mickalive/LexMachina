#!/usr/bin/env node
/* DOM-level probe for record-metadata search and detail display.
 *
 *   node product/record_metadata_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §9 requires "search within current result set" and a "decision
 * detail panel".  The bundle carries each decision's own title and regeste
 * (contentState() already calls a regeste row locally inspectable), but the
 * shipped page searched only decision_id/court/docket/citation/snippet and its
 * detail panel rendered only the snippet.  A jurist searching a term from the
 * Regeste or title got an empty map, and clicking a regeste row showed no
 * regeste.
 *
 * The probe drives the REAL page against the committed fixture bundle:
 *
 *   - finds a regeste-only term (absent from every row's legacy searchable
 *     fields) and a title-only term;
 *   - applies each through the real #filter input listener and asserts the
 *     drawn pool equals the rows whose full record metadata contains it, the
 *     target row is present, the count follows, and the geometry is untouched;
 *   - verifies uppercase/case-insensitive matching and that legacy fields still
 *     match;
 *   - resetView() restores the full pool;
 *   - opens the detail panel for a regeste-only row and a titled row and
 *     asserts the title/regeste are rendered escaped and verbatim alongside
 *     the snippet and source link.
 *
 * Display/search state only: no retrieval, re-ranking, legal-usefulness,
 * frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: record_metadata_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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

function esc(v) {
  return String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function citationText(d) {
  return Array.isArray(d.citation) ? d.citation.join(" ") : (d.citation || "");
}

/* Pre-change searchable fields (used only to pick genuinely hidden terms and
   to prove the probe discriminates; the expected pool is derived from the
   current record fields below). */
function legacyBody(d) {
  return [d.decision_id, d.court, d.docket_number, d.snippet, citationText(d)]
    .join(" ").toLowerCase();
}

function recordBody(d) {
  return [d.decision_id, d.court, d.docket_number, d.title, d.regeste,
    d.snippet, citationText(d)]
    .join(" ").toLowerCase();
}

function words(text) {
  return String(text || "").match(/[A-Za-zÄÖÜäöüßÉéÀàÈèÇçÂâÊêÎîÔôÛûŒœ']{5,}/g) || [];
}

function hiddenTerm(decisions, legacyAll, field) {
  for (const d of decisions) {
    for (const w of words(d[field])) {
      const wl = w.toLowerCase();
      if (!legacyAll.some((b) => b.includes(wl))) {
        return { decision_id: d.decision_id, field, term: w };
      }
    }
  }
  return null;
}

function readState(page) {
  return JSON.parse(page.evaluate(`(function(){
    const el=document.getElementById('resultCount');
    const detail=document.getElementById('detail');
    return JSON.stringify({
      countText: el ? String(el.textContent || '') : null,
      filter: document.getElementById('filter').value,
      ptsIds: PTS.map(p => p.decision_id),
      nDecisions: (BUNDLE && BUNDLE.decisions || []).length,
      detailHtml: detail ? String(detail.innerHTML || '') : '',
      detailDisplay: detail && detail.style ? (detail.style.display || 'none') : 'none'
    });
  })()`));
}

function geometry(page) {
  return page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>[
    d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier
  ]))`);
}

function setFilter(page, value) {
  page.evaluate(`(function(){
    const el=document.getElementById('filter');el.value=${JSON.stringify(value)};
    el.dispatchEvent('input',{});
    return true;
  })()`);
}

function setDetail(page, id) {
  page.evaluate(`showDetail(${JSON.stringify(id)});`);
  return readState(page);
}

function expectedIds(decisions, term) {
  const q = String(term).toLowerCase();
  return decisions.filter((d) => recordBody(d).includes(q))
    .map((d) => d.decision_id).sort();
}

function sameSet(a, b) {
  const x = [...a].sort();
  const y = [...b].sort();
  return x.length === y.length && x.every((v, i) => v === y[i]);
}

function measure(options) {
  if (!options.bundle) throw new Error("record_metadata_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const decisions = bundle.decisions || [];
  const total = decisions.length;
  if (!total) throw new Error("fixture bundle has no decisions");
  const legacyAll = decisions.map(legacyBody);
  const hiddenRegeste = hiddenTerm(decisions, legacyAll, "regeste");
  const hiddenTitle = hiddenTerm(decisions, legacyAll, "title");
  if (!hiddenRegeste || !hiddenTitle) {
    throw new Error("fixture bundle lacks a regeste/title term hidden from legacy search fields");
  }

  const geomBefore = geometry(page);
  const initial = readState(page);

  // 1. Regeste-only term: absent from every legacy field, present in regeste.
  const regesteExpected = expectedIds(decisions, hiddenRegeste.term);
  const regesteLegacy = decisions.filter((d) => legacyBody(d).includes(hiddenRegeste.term.toLowerCase())).length;
  setFilter(page, hiddenRegeste.term);
  const regesteFiltered = readState(page);
  const geomAfterRegeste = geometry(page);

  // 2. Same term uppercased must match identically (case-insensitive search).
  setFilter(page, hiddenRegeste.term.toUpperCase());
  const regesteUpper = readState(page);

  // 3. Title-only term.
  const titleExpected = expectedIds(decisions, hiddenTitle.term);
  const titleLegacy = decisions.filter((d) => legacyBody(d).includes(hiddenTitle.term.toLowerCase())).length;
  setFilter(page, hiddenTitle.term);
  const titleFiltered = readState(page);

  // 4. Reset and verify the full pool returns.
  page.evaluate("resetView();");
  const reset = readState(page);

  // 5. Legacy fields still match (decision_id regression).
  const legacyPick = decisions.find((d) => d.decision_id) || decisions[0];
  const legacyExpected = expectedIds(decisions, legacyPick.decision_id);
  setFilter(page, legacyPick.decision_id);
  const legacyFiltered = readState(page);
  page.evaluate("resetView();");

  // 6. Detail panel: pick a row whose regeste is not already inside its snippet
  //    and a row that carries a title; render both through the real showDetail.
  const detailRegestePick = decisions.find((d) => {
    const r = String(d.regeste || "").replace(/\s+/g, " ").trim().toLowerCase();
    const s = String(d.snippet || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim().toLowerCase();
    return r && !s.includes(r);
  });
  const detailTitlePick = decisions.find((d) => String(d.title || "").trim());
  if (!detailRegestePick || !detailTitlePick) {
    throw new Error("fixture bundle lacks a regeste-only-in-detail row or a titled row");
  }
  const regesteDetail = setDetail(page, detailRegestePick.decision_id);
  const titleDetail = setDetail(page, detailTitlePick.decision_id);

  const geomAfter = geometry(page);
  const actif = (s) => /filtre actif/.test(s.countText || "");
  const countMatches = (s, ids) => {
    const n = ids.length;
    const noun = `décision${total > 1 ? "s" : ""}`;
    return String(s.countText || "").startsWith(`${n} / ${total} ${noun}`);
  };

  const regesteText = esc(String(detailRegestePick.regeste || "").trim());
  const titleText = esc(String(detailTitlePick.title || "").trim());
  const snippetText = esc(String(detailTitlePick.snippet || ""));
  const detailHasSource = !!detailTitlePick.canonical_url;

  const invariants = {
    regeste_term_hidden_from_legacy_fields: regesteLegacy === 0 && regesteExpected.length >= 1,
    title_term_hidden_from_legacy_fields: titleLegacy === 0 && titleExpected.length >= 1,
    regeste_term_filters_pool:
      sameSet(regesteFiltered.ptsIds, regesteExpected)
      && regesteFiltered.ptsIds.includes(hiddenRegeste.decision_id)
      && regesteFiltered.ptsIds.length < total
      && countMatches(regesteFiltered, regesteExpected) && actif(regesteFiltered),
    regeste_term_case_insensitive:
      sameSet(regesteUpper.ptsIds, regesteExpected) && countMatches(regesteUpper, regesteExpected),
    title_term_filters_pool:
      sameSet(titleFiltered.ptsIds, titleExpected)
      && titleFiltered.ptsIds.includes(hiddenTitle.decision_id)
      && titleFiltered.ptsIds.length < total
      && countMatches(titleFiltered, titleExpected) && actif(titleFiltered),
    legacy_fields_still_match:
      sameSet(legacyFiltered.ptsIds, legacyExpected) && countMatches(legacyFiltered, legacyExpected),
    reset_clears_filter_and_restores_pool:
      reset.filter === "" && reset.ptsIds.length === total,
    detail_regeste_rendered:
      regesteDetail.detailDisplay === "block"
      && regesteDetail.detailHtml.includes("Regeste :")
      && regesteDetail.detailHtml.includes(regesteText),
    detail_title_rendered:
      titleDetail.detailDisplay === "block"
      && titleDetail.detailHtml.includes("Titre :")
      && titleDetail.detailHtml.includes(titleText),
    detail_snippet_preserved:
      titleDetail.detailHtml.includes(snippetText) && snippetText.length > 0,
    detail_source_link_present:
      !detailHasSource || titleDetail.detailHtml.includes("Ouvrir la source"),
    geometry_identical:
      geomBefore === geomAfterRegeste && geomBefore === geomAfter
      && initial.ptsIds.length === total,
  };
  const allInvariants = Object.values(invariants).every(Boolean);

  return {
    schema: "product-record-metadata-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    picks: {
      regeste_term: hiddenRegeste.term,
      regeste_decision_id: hiddenRegeste.decision_id,
      regeste_expected_matches: regesteExpected.length,
      regeste_legacy_matches: regesteLegacy,
      title_term: hiddenTitle.term,
      title_decision_id: hiddenTitle.decision_id,
      title_expected_matches: titleExpected.length,
      title_legacy_matches: titleLegacy,
      legacy_decision_id: legacyPick.decision_id,
      detail_regeste_decision_id: detailRegestePick.decision_id,
      detail_title_decision_id: detailTitlePick.decision_id,
      total,
    },
    states: {
      initial,
      regeste_filtered: regesteFiltered,
      regeste_upper: regesteUpper,
      title_filtered: titleFiltered,
      legacy_filtered: legacyFiltered,
      reset,
    },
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
module.exports = { measure, readState, geometry, legacyBody, recordBody };
