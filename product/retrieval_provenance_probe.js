#!/usr/bin/env node
/* DOM-level probe for the query map's RETRIEVAL PROVENANCE panel
 * (QUERY_MAP_MVP §§7-9: how the result set was built, before the jurist
 * trusts the map).
 *
 *   node product/retrieval_provenance_probe.js BUNDLE.json [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * --------------
 * The bundle already records its own construction — the query variants that
 * were run (original / lexicon expansion / per-language server-side filter),
 * the searches each produced, the dedupe funnel from raw hits to the
 * candidates drawn on the map, and the candidate language/channel mix — but
 * the page only ever showed the OUTPUT.  A jurist could not tell a 105-row map
 * that came from 159 raw hits across 7 searches in 3 languages from one that
 * came from a single search.  That is a provenance gap, not a legal claim:
 * the panel must state the numbers the bundle published, exactly, and must
 * state nothing at all when the bundle publishes none.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js
 * and drives its own renderRetrievalProvenance() wiring.  It proves:
 *
 *   - the panel renders with its title and its "provenance, not a
 *     qualification" disclosure;
 *   - every query variant is named with its kind and its own term count;
 *   - the search count, the dedupe funnel (raw / unique / merged) and the
 *     candidate language and channel mixes match bundle.provenance exactly —
 *     no invented number, no dropped number;
 *   - a bundle that publishes NO provenance renders NO panel (an absent panel
 *     must never read as a measured zero);
 *   - 0 network calls, and the bundle's rows, provenance block and geometry
 *     are byte-identical afterwards.
 *
 * It is a display contract over committed bundle bytes.  It is NOT a claim
 * about retrieval quality, recall, answer correctness or legal usefulness.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const PROBE = "retrieval_provenance_probe/1";

/* Escape exactly the way the page does (product/static/query.html esc():
 * `& < > " '` with the apostrophe as `&#39;`), so a substring match cannot
 * pass on a differently-escaped string — and cannot fail on French text
 * containing "d'habitation". */
function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function syntheticWithoutProvenance() {
  return {
    query: "provenance-absent",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: [{
      decision_id: "prov-none", court: "BGER", language: "de", rank: 1, score: 1.0,
      provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0,
      counter_status: "none", canonical_url: "https://example.com/pn", citation: "",
    }],
    clusters: [{ cluster_id: 0, size: 1, label: "synthetic" }],
    relations: [],
    provenance: {},
  };
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("retrieval_provenance_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle;
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  const documentShim = page.documentShim;
  const decisions = bundle.decisions || [];
  const pv = bundle.provenance || {};
  const variants = Array.isArray(pv.query_variants) ? pv.query_variants : [];
  const searches = Array.isArray(pv.searches) ? pv.searches : [];
  const ret = pv.retrieval || {};
  const dedupe = ret.dedupe || {};
  const langs = ret.candidate_languages || {};
  const chans = ret.candidate_channels || {};
  const langKeys = Object.keys(langs);
  const chanKeys = Object.keys(chans);

  const invariants = {};
  const states = {};

  const beforeRows = JSON.stringify(decisions);
  const beforeProvenance = JSON.stringify(pv);
  const beforeGeometry = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const panel = documentShim.getElementById("retrievalProvenance");
  const panelHtml = panel ? (panel.innerHTML || "") : "";

  states.n_variants = variants.length;
  states.n_searches = searches.length;
  states.dedupe = dedupe;
  states.languages = langs;
  states.channels = chans;
  states.panel_chars = panelHtml.length;

  /* --- the panel exists and is honestly labelled ------------------------ */
  invariants.panel_present = panelHtml.indexOf("<h3>Provenance de la récupération</h3>") !== -1;
  invariants.panel_states_provenance_not_qualification =
    panelHtml.indexOf("marqueur de provenance de recherche, pas une qualification juridique") !== -1;

  if (variants.length) {
    /* --- every variant named, with its kind and its own term count ------- */
    const variantRows = [];
    const rowRe = /<div class="prov-variant" data-variant-kind="([^"]*)" data-variant-index="(\d+)">([\s\S]*?)<\/div>/g;
    let m;
    while ((m = rowRe.exec(panelHtml)) !== null) {
      variantRows.push({ kind: m[1], index: Number(m[2]), body: m[3] });
    }
    states.rendered_variant_rows = variantRows.length;
    invariants.variant_row_count_matches = variantRows.length === variants.length;
    invariants.every_variant_named = variants.every(
      (v, i) => panelHtml.indexOf(esc(String(v.text || ""))) !== -1
        && variantRows.some((r) => r.index === i));
    invariants.every_variant_kind_published = variants.every(
      (v, i) => variantRows.some(
        (r) => r.index === i && r.kind === esc(String(v.kind || ""))));
    let termErrors = 0;
    let termChecked = 0;
    variants.forEach((v, i) => {
      const want = Array.isArray(v.terms_added) ? v.terms_added.length : 0;
      if (!want) return;
      termChecked += 1;
      const row = variantRows.find((r) => r.index === i);
      if (!row || row.body.indexOf("+" + want + " terme(s)") === -1) termErrors += 1;
    });
    states.variant_term_check = { checked: termChecked, errors: termErrors };
    invariants.variant_term_counts_match_bundle =
      termChecked === 0 || termErrors === 0;
  } else {
    invariants.variant_row_count_matches = true;
    invariants.every_variant_named = true;
    invariants.every_variant_kind_published = true;
    invariants.variant_term_counts_match_bundle = true;
  }

  /* --- search count ----------------------------------------------------- */
  if (searches.length) {
    invariants.search_count_matches_bundle =
      panelHtml.indexOf(searches.length + " recherche(s)") !== -1;
  } else {
    invariants.search_count_matches_bundle =
      panelHtml.indexOf("recherche(s)") === -1;
  }

  /* --- dedupe funnel ---------------------------------------------------- */
  if (dedupe.input_records != null) {
    invariants.dedupe_funnel_matches_bundle =
      panelHtml.indexOf(dedupe.input_records + " enregistrements bruts") !== -1
      && panelHtml.indexOf(dedupe.unique_candidates + " candidats uniques") !== -1
      && panelHtml.indexOf(dedupe.merged_away + " fusionné(s)") !== -1;
    states.funnel = {
      raw: dedupe.input_records,
      unique: dedupe.unique_candidates,
      merged_away: dedupe.merged_away,
    };
  } else {
    /* No published funnel => no funnel line.  A panel that invented one would
     * be exactly the dishonesty this probe exists to stop. */
    invariants.dedupe_funnel_matches_bundle =
      panelHtml.indexOf("enregistrements bruts") === -1;
  }

  /* --- candidate language / channel mixes -------------------------------- */
  invariants.language_mix_matches_bundle = langKeys.every(
    (k) => panelHtml.indexOf(esc(String(k)) + " " + langs[k]) !== -1);
  invariants.channel_mix_matches_bundle = chanKeys.every(
    (k) => panelHtml.indexOf(esc(String(k)) + " " + chans[k]) !== -1);
  if (langKeys.length) {
    invariants.language_mix_row_present = panelHtml.indexOf("langues des candidats") !== -1;
  } else {
    invariants.language_mix_row_present = panelHtml.indexOf("langues des candidats") === -1;
  }
  if (chanKeys.length) {
    invariants.channel_mix_row_present = panelHtml.indexOf("canaux de récupération") !== -1;
  } else {
    invariants.channel_mix_row_present = panelHtml.indexOf("canaux de récupération") === -1;
  }

  /* --- a bundle with NO provenance renders NO panel ---------------------- */
  const bare = syntheticWithoutProvenance();
  const bareBefore = JSON.stringify(bare);
  page.evaluate("renderBundle(" + JSON.stringify(bare) + ");");
  const barePanel = documentShim.getElementById("retrievalProvenance");
  const bareHtml = barePanel ? (barePanel.innerHTML || "") : "";
  states.bare_panel_html = bareHtml;
  invariants.no_provenance_renders_nothing = bareHtml === "";
  invariants.bare_bundle_unchanged = JSON.stringify(bare) === bareBefore;
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  /* --- nothing fetched, nothing mutated --------------------------------- */
  states.fetch_calls = (page.fetchCalls || []).length;
  invariants.no_network = states.fetch_calls === 0;
  states.mutation = {
    decisions_unchanged: JSON.stringify(decisions) === beforeRows,
    provenance_unchanged: JSON.stringify(bundle.provenance || {}) === beforeProvenance,
    geometry_unchanged: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === beforeGeometry,
  };
  invariants.no_bundle_mutation =
    states.mutation.decisions_unchanged
    && states.mutation.provenance_unchanged
    && states.mutation.geometry_unchanged;

  const failed = Object.keys(invariants).filter((k) => invariants[k] !== true);
  return {
    probe: PROBE,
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
    console.error("usage: node product/retrieval_provenance_probe.js BUNDLE.json [HTML_PATH] [--out PATH]");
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
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, text + "\n", "utf8");
  }
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure };
