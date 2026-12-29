#!/usr/bin/env node
/* DOM-level probe for the decision detail panel's LOCAL evidence leg
 * (FAST-MVP inspection path).
 *
 *   node product/detail_evidence_probe.js BUNDLE.json [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The query bundle already carries regeste (headnote) and, for the evidence
 * subset, full_text (local body) for most rows.  Before this delta the detail
 * panel rendered only the short search snippet, so a jurist who clicked a
 * point could not read the local decision text the map had loaded — and the
 * snippet's upstream <mark> highlight tags leaked into the panel as literal
 * markup text.  The map filter likewise indexed only id/court/docket/snippet/
 * citation, so a term that occurred in the regeste or the body text was
 * unfindable "within current results" (MVP §9).
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js and
 * drives the page's OWN showDetail()/filtered()/draw() wiring.  It proves:
 *
 *   - clicking/opening a row shows its local regeste and a bounded full_text
 *     excerpt with the exact local character count;
 *   - <mark> highlight tags are stripped for DISPLAY (panel and tooltip) while
 *     the raw bundle fields stay byte-identical (no mutation);
 *   - the within-results filter finds a term that lives only in the regeste or
 *     only in full_text (terms the previous predicate could not see);
 *   - #resultCount publishes the filtered/total count after every draw;
 *   - a reference-only row still says so and invents no local text.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function esc(v) {
  return String(v == null ? "" : v)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function stripMark(v) {
  return String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "");
}
function oldBody(d) {
  return [d.decision_id, d.court, d.docket_number, d.snippet,
    Array.isArray(d.citation) ? d.citation.join(" ") : d.citation]
    .join(" ").toLowerCase();
}
function firstToken(text, predicate) {
  const tokens = stripMark(text).toLowerCase().match(/[a-zA-ZÀ-ÿ]{5,}/g) || [];
  for (const t of tokens) if (!predicate || predicate(t)) return t;
  return null;
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("detail_evidence_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle;
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const detail = page.registry.get("detail");
  const tooltip = page.registry.get("tooltip");
  const filter = page.registry.get("filter");
  const resultCount = page.registry.get("resultCount");
  const decisions = bundle.decisions || [];
  const invariants = {};
  const states = {};

  const beforeJson = JSON.stringify(decisions);
  const geometryOf = () => JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const beforeGeometry = geometryOf();

  const openHtml = (id) => {
    page.evaluate("showDetail(" + JSON.stringify(id) + ");");
    return detail.innerHTML || "";
  };

  /* --- baseline visible count ------------------------------------------- */
  const initialCount = (resultCount && resultCount.textContent) || "";
  states.initial_count = { text: initialCount, total: decisions.length };
  invariants.result_count_initial =
    initialCount === decisions.length + " / " + decisions.length + " décisions visibles";

  /* --- local regeste ----------------------------------------------------- */
  const regRow = decisions.find((d) => stripMark(d.regeste).trim());
  if (regRow) {
    const h = openHtml(regRow.decision_id);
    const plain = stripMark(regRow.regeste).trim();
    const sample = plain.slice(0, 60);
    states.regeste = {
      id: regRow.decision_id,
      length: plain.length,
      label_present: h.indexOf("Regeste") !== -1,
      text_present: h.indexOf(esc(sample)) !== -1,
      snippet_only: !stripMark(regRow.snippet).trim(),
    };
    invariants.detail_renders_regeste =
      states.regeste.label_present && states.regeste.text_present;
  } else {
    states.regeste = { skipped: "bundle carries no regeste row" };
  }

  /* --- local full_text excerpt ------------------------------------------ */
  const fullRow = decisions.find((d) => stripMark(d.full_text).trim().length > 1200);
  if (fullRow) {
    const h = openHtml(fullRow.decision_id);
    const plain = stripMark(fullRow.full_text).trim();
    const sample = plain.slice(0, 80);
    const beyond = plain.slice(1300, 1400);
    states.full_text = {
      id: fullRow.decision_id,
      total_chars: plain.length,
      label_present: h.indexOf("Texte local") !== -1,
      sample_present: h.indexOf(esc(sample)) !== -1,
      truncation_disclosed: h.indexOf("extrait limité à 1200") !== -1
        && h.indexOf(String(plain.length)) !== -1,
      beyond_cap_not_dumped: !beyond || h.indexOf(esc(beyond)) === -1,
    };
    invariants.detail_renders_full_text_excerpt =
      states.full_text.label_present && states.full_text.sample_present
      && states.full_text.truncation_disclosed && states.full_text.beyond_cap_not_dumped;
  } else {
    states.full_text = { skipped: "bundle carries no >1200-char full_text row" };
  }

  /* --- <mark> highlight cleanup (panel + tooltip, no mutation) ---------- */
  const MARK_RE = /<mark\b[^>]*>([^<]+)<\/mark>/i;
  let markRow = null;
  let markInner = null;
  for (const d of decisions) {
    for (const field of ["snippet", "regeste", "full_text"]) {
      const m = MARK_RE.exec(String(d[field] || ""));
      if (m) { markRow = d; markInner = m[1]; break; }
    }
    if (markRow) break;
  }
  if (markRow) {
    const h = openHtml(markRow.decision_id);
    page.evaluate(
      "showTooltipAt(PTS.find(p=>p.decision_id===" + JSON.stringify(markRow.decision_id)
      + ")||PTS[0], 10, 10);"
    );
    const th = tooltip.innerHTML || "";
    const panelNoTag = h.indexOf("&lt;mark") === -1 && h.indexOf("<mark") === -1
      && h.indexOf("&lt;/mark") === -1 && h.indexOf("</mark>") === -1;
    const panelHasWord = h.indexOf(esc(markInner)) !== -1;
    const rawHasTag = /<\/?mark\b[^>]*>/i.test(
      String(markRow.snippet || "") + String(markRow.regeste || "")
      + String(markRow.full_text || "")
    );
    const tipClean = th.indexOf("&lt;mark") === -1 && th.indexOf("<mark") === -1;
    const snippetHasMark = /<mark\b[^>]*>/i.test(String(markRow.snippet || ""));
    /* An evidenced counter row's tooltip shows the verbatim counter_evidence
       instead of the snippet; the snippet word only belongs in the card when
       that branch is actually the one rendered. */
    const tipUsesSnippet = page.evaluate(
      "(function(){var d=(BUNDLE.decisions||[]).find(x=>x.decision_id==="
      + JSON.stringify(markRow.decision_id) + ");return !!d && !counterEvidenced(d);})()"
    );
    /* The preview card deliberately shows only the first 200 characters of the
       excerpt; the highlighted word must be in that window to be expected. */
    const tipSource = stripMark(markRow.snippet || markRow.title || markRow.regeste || "");
    const tipWordExpected = snippetHasMark && tipUsesSnippet
      && tipSource.indexOf(markInner) !== -1 && tipSource.indexOf(markInner) < 200;
    states.markup_cleanup = {
      id: markRow.decision_id,
      word: markInner,
      panel_no_literal_tag: panelNoTag,
      panel_has_word: panelHasWord,
      tooltip_no_literal_tag: tipClean,
      tooltip_has_word: tipWordExpected ? th.indexOf(esc(markInner)) !== -1 : null,
      raw_bundle_still_has_tag: rawHasTag,
    };
    invariants.markup_never_literal =
      panelNoTag && panelHasWord && tipClean && rawHasTag
      && (!tipWordExpected || th.indexOf(esc(markInner)) !== -1);
  } else {
    states.markup_cleanup = { skipped: "bundle carries no <mark> highlight" };
  }

  /* --- filter matches regeste-only and full_text-only terms ------------- */
  const runFilter = (token, id) => {
    filter.value = token;
    page.evaluate("draw()");
    const ids = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
    const countText = (resultCount && resultCount.textContent) || "";
    const res = {
      token,
      row_id: id,
      visible: ids.length,
      total: decisions.length,
      row_visible: ids.indexOf(id) !== -1,
      count_text: countText,
      count_ok: countText === ids.length + " / " + decisions.length + " décisions visibles",
    };
    filter.value = "";
    page.evaluate("draw()");
    return res;
  };

  let regFilterRow = null;
  for (const d of decisions) {
    const tok = firstToken(d.regeste, (t) => oldBody(d).indexOf(t) === -1);
    if (tok) { regFilterRow = { row: d, token: tok }; break; }
  }
  if (regFilterRow) {
    const res = runFilter(regFilterRow.token, regFilterRow.row.decision_id);
    states.filter_regeste = res;
    invariants.filter_matches_regeste = res.row_visible;
    invariants.result_count_filtered = res.count_ok;
  } else {
    states.filter_regeste = { skipped: "no regeste-only token left after old fields" };
  }

  let fullFilterRow = null;
  for (const d of decisions) {
    if (!stripMark(d.full_text).trim()) continue;
    const exclude = oldBody(d) + " " + stripMark(d.regeste).toLowerCase();
    const tok = firstToken(d.full_text, (t) => exclude.indexOf(t) === -1);
    if (tok) { fullFilterRow = { row: d, token: tok }; break; }
  }
  if (fullFilterRow) {
    const res = runFilter(fullFilterRow.token, fullFilterRow.row.decision_id);
    states.filter_full_text = res;
    invariants.filter_matches_full_text = res.row_visible;
    if (!invariants.result_count_filtered) invariants.result_count_filtered = res.count_ok;
  } else {
    states.filter_full_text = { skipped: "no full_text-only token left after old fields" };
  }

  /* --- reference-only row stays honest ---------------------------------- */
  const ptrRow = decisions.find((d) =>
    !stripMark(d.full_text).trim() && !stripMark(d.regeste).trim()
    && !stripMark(d.snippet).trim() && !stripMark(d.title).trim());
  if (ptrRow) {
    const h = openHtml(ptrRow.decision_id);
    states.pointer_only = {
      id: ptrRow.decision_id,
      labelled: h.indexOf("Référence seule") !== -1,
      source_link: h.indexOf("Ouvrir la source") !== -1,
      no_invented_local_section: h.indexOf("ev-regeste") === -1
        && h.indexOf("ev-full_text") === -1 && h.indexOf("ev-snippet") === -1,
    };
    invariants.pointer_only_stays_honest =
      states.pointer_only.labelled && states.pointer_only.source_link
      && states.pointer_only.no_invented_local_section;
  } else {
    states.pointer_only = { skipped: "bundle carries no reference-only row" };
  }

  /* --- no bundle mutation and no geometry movement ----------------------- */
  states.mutation = {
    decisions_unchanged: JSON.stringify(decisions) === beforeJson,
    geometry_unchanged: geometryOf() === beforeGeometry,
  };
  invariants.no_bundle_mutation =
    states.mutation.decisions_unchanged && states.mutation.geometry_unchanged;

  const failed = Object.keys(invariants).filter((k) => invariants[k] !== true);
  return {
    probe: "detail_evidence_probe/1",
    n_decisions: decisions.length,
    n_clusters: (bundle.clusters || []).length,
    invariants,
    failed_invariants: failed,
    states,
  };
}

function main() {
  const args = process.argv.slice(2);
  const bundlePath = args[0];
  if (!bundlePath) {
    console.error("usage: node product/detail_evidence_probe.js BUNDLE.json [HTML_PATH] [--out PATH]");
    process.exit(2);
  }
  const bundle = JSON.parse(fs.readFileSync(path.resolve(bundlePath), "utf8"));
  let htmlPath = null;
  let outPath = null;
  for (let i = 1; i < args.length; i++) {
    if (args[i] === "--out") outPath = args[++i];
    else if (!htmlPath) htmlPath = args[i];
  }
  const html = htmlPath ? fs.readFileSync(path.resolve(htmlPath), "utf8") : undefined;
  const report = measure({ bundle, html });
  report.bundle = bundlePath;
  const text = JSON.stringify(report, null, 2);
  if (outPath) fs.writeFileSync(outPath, text + "\n", "utf8");
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure };
