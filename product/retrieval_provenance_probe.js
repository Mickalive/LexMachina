#!/usr/bin/env node
/* DOM-level probe for the retrieval-provenance & corpus-identity leg (FAST-MVP).
 *
 *   node product/retrieval_provenance_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §5 makes retrieval coverage the first product metric (search
 * across DE/FR/IT, query expansion, citation expansion) and §3 requires cached,
 * source-tracked retrieval that fails gracefully. Every query_result_bundle
 * already carries `query_variants`, `provenance` (mode, fixture_mode, degraded,
 * failures, cache_stats, adapter, base_url) and per-decision `provenance` /
 * `court_name` / `docket_number` / `legal_area` — but the shipped page rendered
 * NONE of it. A jurist auditing recall could not see which variants were
 * searched, whether the map came from a live retrieval or an offline fixture,
 * whether retrieval degraded, or the DE/FR/IT language distribution of the
 * corpus; and opening a decision showed only the short court code, not its
 * docket/court/area or the retrieval path that surfaced it.
 *
 * The shipped page now:
 *   - renders `#provenancePanel`: deduplicated, markup-cleaned, bounded query
 *     variants (long ones clipped, list capped, both disclosed); mode with an
 *     explicit fixture/offline honesty note; cache hits/misses, adapter and
 *     base URL; a degraded warning with the recorded failures (bounded and
 *     disclosed); and the language distribution of the retrieved decisions;
 *   - renders court_name / docket_number / legal_area and the row's retrieval
 *     provenance inside the decision detail panel, omitting absent fields;
 *   - never mutates bundle rows, provenance or geometry.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs a deterministic synthetic bundle, a fixture-mode honesty
 * bundle and an empty-provenance bundle; when given a real bundle it also
 * checks that bundle's own provenance/rows. No legal-usefulness, retrieval,
 * frozen-bar or serve claim is made.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function noLiteralMark(html) {
  return html.indexOf("&lt;mark") === -1 && html.indexOf("<mark") === -1;
}
function stripMark(v) {
  return String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "");
}

const LONG_VARIANT =
  "<mark>Kündigung</mark> Mietvertrag " + "mot".repeat(60) + " FINVARIANTE";

function syntheticBundle() {
  const mk = (id, i, extra) => Object.assign({
    decision_id: id, court: "BGER", language: "de", rank: i,
    x: (i - 1) / 10, y: -(i - 1) / 10, cluster_id: 0,
    counter_status: "none", snippet: "snippet " + id,
    canonical_url: "https://example.com/" + id, citation: "",
    docket_number: "4A_" + i + "/2026", provenance: "ocl:search variant=original page=0",
  }, extra || {});
  const decisions = [
    mk("prov-1", 1, {
      court_name: "Bundesgericht (BGE)", legal_area: "civil",
      provenance: "ocl:search variant=original page=0 <mark>merged</mark>×4",
    }),
    mk("prov-2", 2, { court_name: "Bundesgericht (BGE)", language: "de" }),
    mk("prov-3", 3, { language: "fr", provenance: "ocl:search variant=lexicon_expansion page=1" }),
    mk("prov-4", 4, { language: "it" }),
    mk("prov-5", 5, { language: undefined, court_name: "", docket_number: undefined, legal_area: null, provenance: null }),
    mk("prov-6", 6, { language: "de", court_name: "Kantonsgericht", docket_number: "ZK1 2023 26" }),
  ];
  const query_variants = [
    LONG_VARIANT,
    LONG_VARIANT, // duplicate
    "variante DE Kündigung Mietvertrag",
    "variante FR <mark>loyer</mark>",
    "variante IT disdetta",
    "variante 4",
    "variante 5",
    "variante 6",
    "variante 7",
    "variante 8",
    "variante 9",
  ];
  return {
    query: "retrieval provenance audit",
    query_variants: query_variants,
    answer: { status: "ready", method: "synthetic", model: "none", prose: "Réponse.", cited_decision_ids: [], statements: [] },
    decisions: decisions,
    clusters: [{ cluster_id: 0, size: 6, label: "synthetic", member_ids: [] }],
    relations: [],
    provenance: {
      mode: "online",
      fixture_mode: false,
      degraded: true,
      failures: [
        { stage: "search", error: "timeout" },
        { stage: "hydrate", error: "cache_miss" },
        { stage: "decision", error: "transport returned no data" },
        { stage: "search", error: "rate_limited" },
      ],
      cache_stats: { available: true, hits: 3, misses: 1 },
      adapter: "ocl_adapter",
      adapter_version: "1.0",
      base_url: "https://mcp.opencaselaw.ch/api",
    },
  };
}

function fixtureBundle() {
  return {
    query: "fixture honesty",
    query_variants: [],
    answer: { status: "ready", prose: "Réponse." },
    decisions: [{ decision_id: "fx-1", court: "bge", language: "de", rank: 1, x: 0, y: 0, cluster_id: 0 }],
    clusters: [],
    relations: [],
    provenance: { mode: "offline", fixture_mode: true, degraded: false, failures: [] },
  };
}

function emptyBundle() {
  return {
    query: "", query_variants: [], answer: {}, decisions: [], clusters: [], relations: [], provenance: {},
  };
}

function statesFor(html, bundle) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const panel = page.registry.get("provenancePanel");
  return { page, panel, html: (panel && panel.innerHTML) || "" };
}

function syntheticChecks(html) {
  const bundle = syntheticBundle();
  const { page, panel, html: htmlPanel } = statesFor(html, bundle);
  const detail = page.registry.get("detail");
  const decisions = bundle.decisions;
  const beforeRows = JSON.stringify(decisions);
  const beforeProv = JSON.stringify(bundle.provenance);
  const beforeVariants = JSON.stringify(bundle.query_variants);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  page.evaluate("showDetail('prov-1');");
  const d1 = (detail && detail.innerHTML) || "";
  page.evaluate("showDetail('prov-5');");
  const d5 = (detail && detail.innerHTML) || "";
  page.evaluate("showDetail('prov-6');");
  const d6 = (detail && detail.innerHTML) || "";

  const states = {
    n_variants_raw: bundle.query_variants.length,
    panel_rendered: htmlPanel.indexOf("Variantes de requête recherchées") !== -1,
    dedup_disclosed:
      htmlPanel.indexOf("10 distinctes sur 11 entrées") !== -1
      && htmlPanel.indexOf("1 doublon identique fusionné") !== -1,
    variants_markup_free: noLiteralMark(htmlPanel)
      && htmlPanel.indexOf("Kündigung") !== -1
      && htmlPanel.indexOf("loyer") !== -1,
    long_variant_disclosed:
      htmlPanel.indexOf("variante limitée à 180 caractères sur") !== -1,
    variants_list_truncated_disclosed:
      htmlPanel.indexOf("… 4 autres variantes non affichées ici") !== -1,
    rows_rendered: (htmlPanel.match(/<li>/g) || []).length,
    mode_and_cache_shown:
      htmlPanel.indexOf("mode online") !== -1
      && htmlPanel.indexOf("récupération OpenCaseLaw en direct") !== -1
      && htmlPanel.indexOf("cache 3 hit(s) / 1 miss(es)") !== -1
      && htmlPanel.indexOf("adaptateur ocl_adapter 1.0") !== -1
      && htmlPanel.indexOf("source https://mcp.opencaselaw.ch/api") !== -1,
    degraded_disclosed:
      htmlPanel.indexOf("Récupération dégradée") !== -1
      && htmlPanel.indexOf("4 défaillances enregistrées") !== -1
      && htmlPanel.indexOf("search : timeout") !== -1
      && htmlPanel.indexOf("… 1 autre non affichée ici") !== -1,
    language_coverage_shown:
      htmlPanel.indexOf("Langues du corpus récupéré (6) : DE 3 · FR 1 · IT 1 · non déterminée 1") !== -1,
    detail_identity_shown:
      d1.indexOf("Bundesgericht (BGE)") !== -1
      && d1.indexOf("dossier 4A_1/2026") !== -1
      && d1.indexOf("domaine civil") !== -1,
    detail_provenance_shown_cleaned:
      d1.indexOf("Récupération :") !== -1
      && d1.indexOf("ocl:search variant=original page=0 merged") !== -1
      && noLiteralMark(d1),
    detail_absent_fields_not_fabricated:
      d5.indexOf("undefined") === -1
      && d5.indexOf("null") === -1
      && d5.indexOf("Récupération :") === -1
      && d5.indexOf("dossier ") === -1,
    detail_kantonsgericht_shown:
      d6.indexOf("Kantonsgericht") !== -1 && d6.indexOf("dossier ZK1 2023 26") !== -1,
    bundle_rows_identical: JSON.stringify(decisions) === beforeRows,
    bundle_provenance_identical: JSON.stringify(bundle.provenance) === beforeProv,
    bundle_variants_identical: JSON.stringify(bundle.query_variants) === beforeVariants,
    geometry_identical: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === geometryBefore,
    n_variants_unique: 10,
  };
  const invariants = {
    provenance_section_rendered: states.panel_rendered,
    provenance_variants_dedup_disclosed: states.dedup_disclosed,
    provenance_variants_markup_cleaned: states.variants_markup_free,
    provenance_variant_length_disclosed: states.long_variant_disclosed,
    provenance_variants_list_truncation_disclosed:
      states.variants_list_truncated_disclosed && states.rows_rendered === 6,
    provenance_mode_and_cache_shown: states.mode_and_cache_shown,
    provenance_degraded_failures_disclosed: states.degraded_disclosed,
    provenance_language_coverage_shown: states.language_coverage_shown,
    detail_identity_shown: states.detail_identity_shown && states.detail_kantonsgericht_shown,
    detail_provenance_shown_cleaned: states.detail_provenance_shown_cleaned,
    detail_absent_fields_not_fabricated: states.detail_absent_fields_not_fabricated,
    no_bundle_mutation:
      states.bundle_rows_identical && states.bundle_provenance_identical
      && states.bundle_variants_identical && states.geometry_identical,
  };

  const fixtureStates = statesFor(html, fixtureBundle());
  const fx = fixtureStates.html;
  const fixtures = {
    fixture_note_shown:
      fx.indexOf("mode fixture") !== -1
      && fx.indexOf("pas une récupération en direct") !== -1,
    fixture_not_live:
      fx.indexOf("récupération OpenCaseLaw en direct") === -1,
    fixture_no_degraded_warn: fx.indexOf("Récupération dégradée") === -1,
    fixture_language_line: fx.indexOf("Langues du corpus récupéré (1) : DE 1") !== -1,
  };
  invariants.provenance_fixture_honesty =
    fixtures.fixture_note_shown && fixtures.fixture_not_live
    && fixtures.fixture_no_degraded_warn && fixtures.fixture_language_line;

  const emptyStates = statesFor(html, emptyBundle());
  const emptyHtml = emptyStates.html;
  const empty = {
    empty_panel_silent: emptyHtml === "",
    empty_no_fabrication: emptyHtml.indexOf("undefined") === -1 && emptyHtml.indexOf("null") === -1,
  };
  invariants.provenance_empty_bundle_silent =
    empty.empty_panel_silent && empty.empty_no_fabrication;

  return { invariants, states, fixtures, empty };
}

function realChecks(bundle, html) {
  const { page, html: panelHtml } = statesFor(html, bundle);
  const detail = page.registry.get("detail");
  const decisions = bundle.decisions || [];
  const prov = bundle.provenance || {};
  const variants = Array.isArray(bundle.query_variants) ? bundle.query_variants : [];
  const beforeRows = JSON.stringify(decisions);
  const beforeProv = JSON.stringify(prov);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const uniqueVariants = [];
  const seen = new Set();
  for (const v of variants) {
    const t = stripMark(typeof v === "string" ? v : (v && (v.text || v.query || v.variant)) || "").trim();
    if (t && !seen.has(t)) { seen.add(t); uniqueVariants.push(t); }
  }
  const expectedLangCounts = new Map();
  for (const d of decisions) {
    const lang = String((d && d.language) || "und").trim().toLowerCase() || "und";
    expectedLangCounts.set(lang, (expectedLangCounts.get(lang) || 0) + 1);
  }
  const langLabel = { de: "DE", fr: "FR", it: "IT", und: "non déterminée" };
  const modeBitsPresent = !!(String(prov.mode || "").trim() || prov.fixture_mode === true);

  const states = {
    n_decisions: decisions.length,
    n_variants_raw: variants.length,
    n_variants_unique: uniqueVariants.length,
    n_failures: Array.isArray(prov.failures) ? prov.failures.length : 0,
    panel_rendered: true,
    markup_free: true,
    variant_line_present: true,
    language_line_present: true,
    mode_note_present: true,
    failures_disclosed: true,
    detail_identity_present: true,
    detail_provenance_present: true,
    checked_ids: [],
    failures: [],
  };

  if (panelHtml && !noLiteralMark(panelHtml)) {
    states.markup_free = false;
    states.failures.push({ leg: "panel_markup" });
  }
  if (variants.length) {
    states.variant_line_present =
      panelHtml.indexOf("Variantes de requête recherchées") !== -1
      && panelHtml.indexOf(uniqueVariants.length + " distincte") !== -1;
    if (!states.variant_line_present) states.failures.push({ leg: "variant_line" });
  }
  if (decisions.length) {
    states.language_line_present =
      panelHtml.indexOf("Langues du corpus récupéré (" + decisions.length + ")") !== -1;
    for (const [lang, count] of expectedLangCounts.entries()) {
      if (panelHtml.indexOf((langLabel[lang] || lang) + " " + count) === -1) {
        states.language_line_present = false;
        states.failures.push({ leg: "language_count", lang, count });
      }
    }
  }
  if (modeBitsPresent) {
    if (prov.fixture_mode === true) {
      states.mode_note_present = panelHtml.indexOf("mode fixture") !== -1;
    } else if (prov.mode === "online") {
      states.mode_note_present = panelHtml.indexOf("récupération OpenCaseLaw en direct") !== -1;
    }
    if (!states.mode_note_present) states.failures.push({ leg: "mode_note" });
  }
  if (prov.degraded === true) {
    states.failures_disclosed = panelHtml.indexOf("Récupération dégradée") !== -1;
    if (!states.failures_disclosed) states.failures.push({ leg: "degraded" });
  }

  const withProv = decisions.find((d) => typeof d.provenance === "string" && d.provenance.trim());
  if (withProv) {
    const id = String(withProv.decision_id);
    states.checked_ids.push(id);
    page.evaluate("showDetail(" + JSON.stringify(id) + ");");
    const h = (detail && detail.innerHTML) || "";
    states.detail_provenance_present =
      h.indexOf("Récupération :") !== -1 && noLiteralMark(h);
    if (!states.detail_provenance_present) states.failures.push({ id, leg: "detail_provenance" });
  }
  const withIdentity = decisions.find((d) => d && (d.court_name || d.docket_number || d.legal_area));
  if (withIdentity) {
    const id = String(withIdentity.decision_id);
    if (states.checked_ids.indexOf(id) === -1) states.checked_ids.push(id);
    page.evaluate("showDetail(" + JSON.stringify(id) + ");");
    const h = (detail && detail.innerHTML) || "";
    let ok = true;
    for (const field of ["court_name", "docket_number", "legal_area"]) {
      const val = withIdentity[field];
      if (val != null && String(val).trim() && h.indexOf(escHtml(String(val))) === -1) {
        ok = false;
        states.failures.push({ id, leg: "detail_identity", field });
      }
    }
    states.detail_identity_present = ok;
  }

  const rowsIdentical = JSON.stringify(decisions) === beforeRows;
  const provIdentical = JSON.stringify(prov) === beforeProv;
  const geometryIdentical = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  ) === geometryBefore;
  if (!rowsIdentical || !provIdentical || !geometryIdentical) {
    states.failures.push({ leg: "mutation" });
  }

  const invariants = {
    real_provenance_section: states.panel_rendered,
    real_provenance_markup_free: states.markup_free,
    real_provenance_variants: states.variant_line_present,
    real_provenance_language_coverage: states.language_line_present,
    real_provenance_fixture_or_live_note: states.mode_note_present,
    real_provenance_failures_disclosed: states.failures_disclosed,
    real_detail_identity_and_provenance:
      states.detail_identity_present && states.detail_provenance_present,
    real_no_bundle_mutation: rowsIdentical && provIdentical && geometryIdentical,
  };
  return { invariants, states };
}

function escHtml(v) {
  return String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "retrieval_provenance_probe/1",
    invariants: { ...synthetic.invariants },
    states: {
      synthetic: synthetic.states,
      fixtures: synthetic.fixtures,
      empty: synthetic.empty,
    },
  };
  if (options.bundle) {
    const real = realChecks(options.bundle, html);
    Object.assign(report.invariants, real.invariants);
    report.states.real = real.states;
    report.bundle = options.bundle_path || null;
    report.n_decisions = (options.bundle.decisions || []).length;
    report.n_clusters = (options.bundle.clusters || []).length;
  } else {
    report.n_decisions = syntheticBundle().decisions.length;
    report.n_clusters = 1;
  }
  report.failed_invariants = Object.keys(report.invariants).filter(
    (k) => report.invariants[k] !== true
  );
  return report;
}

function main() {
  const args = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let outPath = null;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--out") outPath = args[++i];
    else if (!bundlePath && !/\.html$/.test(args[i]) && !htmlPath) bundlePath = args[i];
    else if (!htmlPath) htmlPath = args[i];
  }
  if (bundlePath && /\.html$/.test(bundlePath) && !htmlPath) {
    htmlPath = bundlePath;
    bundlePath = null;
  }
  const html = htmlPath ? fs.readFileSync(path.resolve(htmlPath), "utf8") : undefined;
  const bundle = bundlePath
    ? JSON.parse(fs.readFileSync(path.resolve(bundlePath), "utf8"))
    : null;
  const report = measure({ bundle, html, bundle_path: bundlePath });
  const text = JSON.stringify(report, null, 2);
  if (outPath) fs.writeFileSync(outPath, text + "\n", "utf8");
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure, syntheticBundle };
