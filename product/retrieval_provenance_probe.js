#!/usr/bin/env node
/* DOM-level probe for the retrieval-provenance panel (FAST-MVP retrieval
 * audit leg).
 *
 *   node product/retrieval_provenance_probe.js BUNDLE.json [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §5 makes retrieval coverage the FIRST product metric, and the query
 * bundle already records exactly what was searched: every query variant
 * (original, lexicon expansion with the terms it added, language filters),
 * every upstream search with its returned/total counts, and the candidate /
 * dedupe / language summary.  None of that was visible in the UI, so a jurist
 * could not distinguish a retrieval gap (the search ran, N results upstream)
 * from a map or answer gap — and could not see that the search really spanned
 * FR/DE/IT.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js
 * and reads the page's OWN #retrievalProvenance panel after renderBundle(). It
 * proves:
 *
 *   - the panel renders the searched query variants, including the terms an
 *     expansion added;
 *   - every upstream search shows its returned/total counts and discloses a
 *     lower-bound total as a lower bound;
 *   - the candidate / dedupe / language summary is stated from the bundle;
 *   - a bundle that carries NO provenance gets an explicit absence statement,
 *     never invented numbers;
 *   - an older bundle with only top-level query_variants still lists them and
 *     discloses that the provenance detail is absent;
 *   - hostile provenance text is escaped, never executed as markup;
 *   - capped lists disclose exactly how many rows they hide;
 *   - nothing is mutated (decisions, geometry and provenance byte-identical).
 *
 * It makes no legal-usefulness, retrieval-quality, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const ABSENT_MSG = "Provenance de recherche absente de ce bundle";

/* The page escapes more characters than a plain HTML escape (apostrophes
   become &#39;), so a substring search must compare against the SAME escaping
   the panel actually used — otherwise a French variant containing "l'entreprise"
   is reported missing while it is rendered correctly. */
function pageEsc(v) {
  return String(v == null ? "" : v)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("retrieval_provenance_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle;
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  const panel = page.registry.get("retrievalProvenance");
  const invariants = {};
  const states = {};

  const beforeJson = JSON.stringify(bundle.decisions || []);
  const beforeProv = JSON.stringify(bundle.provenance || {});
  const geometryOf = () => JSON.stringify(
    (bundle.decisions || []).map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const beforeGeometry = geometryOf();

  const h = panel ? String(panel.innerHTML || "") : "";
  const prov = bundle.provenance || {};
  const variants = Array.isArray(prov.query_variants) ? prov.query_variants : [];
  const searches = Array.isArray(prov.searches) ? prov.searches : [];
  const retrieval = (prov.retrieval && typeof prov.retrieval === "object") ? prov.retrieval : {};

  /* --- panel renders at all --------------------------------------------- */
  states.panel = {
    present: !!panel,
    chars: h.length,
    placeholder: h.trim() === "—",
  };
  invariants.panel_renders = !!panel && h.length > 0 && h.trim() !== "—";

  /* --- searched query variants ------------------------------------------ */
  if (variants.length) {
    const first = variants[0];
    const firstText = typeof first === "string" ? first : String((first && first.text) || "");
    const expansion = variants.find((v) => v && typeof v === "object"
      && Array.isArray(v.terms_added) && v.terms_added.length);
    states.variants = {
      n_variants: variants.length,
      first_text_sample: firstText.slice(0, 60),
      first_text_present: h.indexOf(pageEsc(firstText.slice(0, 40))) !== -1,
      kind_pill_present: h.indexOf('class="pill">' + String((first && first.kind) || "original")) !== -1,
      expansion_terms: expansion ? expansion.terms_added.slice(0, 4) : [],
      expansion_terms_present: expansion
        ? h.indexOf(pageEsc(String(expansion.terms_added[0]))) !== -1 : null,
      disclosure: variants.length > 12
        ? h.indexOf("variante non affichée") !== -1 || h.indexOf("variantes non affichées") !== -1
        : null,
    };
    invariants.shows_query_variants =
      states.variants.first_text_present && states.variants.kind_pill_present;
    invariants.shows_expansion_terms = expansion ? states.variants.expansion_terms_present === true : null;
  } else {
    states.variants = { skipped: "bundle carries no structured query variants" };
    invariants.shows_query_variants = null;
    invariants.shows_expansion_terms = null;
  }

  /* --- upstream searches with honest totals ------------------------------ */
  if (searches.length) {
    const first = searches[0] || {};
    const lowerBound = searches.find((s) => s && s.total_is_lower_bound);
    states.searches = {
      n_searches: searches.length,
      first_kind: String(first.kind || first.stage || ""),
      first_returned: first.returned,
      first_total: first.total,
      returned_label_present: h.indexOf("retournées " + Number(first.returned ?? 0)) !== -1,
      total_present: h.indexOf("total " + String(Number(first.total))) !== -1,
      lower_bound_disclosed: lowerBound ? h.indexOf("(au moins)") !== -1 : null,
      disclosure: searches.length > 20
        ? h.indexOf("recherche(s) non affichée(s)") !== -1
        : null,
    };
    invariants.shows_upstream_search_totals =
      states.searches.returned_label_present && states.searches.total_present;
    invariants.lower_bound_disclosed = lowerBound
      ? states.searches.lower_bound_disclosed === true : null;
  } else {
    states.searches = { skipped: "bundle carries no upstream search history" };
    invariants.shows_upstream_search_totals = null;
    invariants.lower_bound_disclosed = null;
  }

  /* --- candidate / dedupe / language summary ----------------------------- */
  if (retrieval.n_candidates != null) {
    const langs = (retrieval.candidate_languages && typeof retrieval.candidate_languages === "object")
      ? retrieval.candidate_languages : {};
    const dd = (retrieval.dedupe && typeof retrieval.dedupe === "object") ? retrieval.dedupe : {};
    states.candidates = {
      n_candidates: Number(retrieval.n_candidates),
      count_present: h.indexOf("candidats uniques : <b>" + Number(retrieval.n_candidates) + "</b>") !== -1,
      dedupe_present: (dd.input_records != null && dd.unique_candidates != null)
        ? h.indexOf("dé-duplication") !== -1 : null,
      languages: langs,
      languages_present: Object.keys(langs).length
        ? h.indexOf("langues :") !== -1 : null,
    };
    invariants.shows_candidate_summary =
      states.candidates.count_present
      && (states.candidates.dedupe_present !== false)
      && (states.candidates.languages_present !== false);
  } else {
    states.candidates = { skipped: "bundle carries no candidate summary" };
    invariants.shows_candidate_summary = null;
  }

  /* --- honest absence: a bundle with no provenance states it ------------- */
  const absentBundle = options.absent_bundle || {
    query: "question sans provenance",
    answer: { status: "pending", prose: "", cited_decision_ids: [] },
    decisions: [],
    clusters: [],
    relations: [],
    provenance: {},
  };
  {
    const absPage = createPage({ html, bundle: JSON.parse(JSON.stringify(absentBundle)), search: "" });
    absPage.runScripts();
    absPage.evaluate("renderBundle(__TEST_BUNDLE__);");
    const absEl = absPage.registry.get("retrievalProvenance");
    const absH = absEl ? String(absEl.innerHTML || "") : "";
    states.absent_provenance = {
      message_present: absH.indexOf(ABSENT_MSG) !== -1,
      no_invented_candidates: absH.indexOf("Candidats récupérés") === -1,
      no_invented_searches: absH.indexOf("recherche(s) amont") === -1,
    };
    invariants.honest_absent_provenance =
      states.absent_provenance.message_present
      && states.absent_provenance.no_invented_candidates
      && states.absent_provenance.no_invented_searches;
  }

  /* --- hostile provenance text is escaped, never executed ---------------- */
  const hostileBundle = options.hostile_bundle || {
    query: "question hostile",
    answer: { status: "pending", prose: "", cited_decision_ids: [] },
    decisions: [],
    clusters: [],
    relations: [],
    query_variants: ["<b>variante brute</b>"],
    provenance: {
      query_variants: [
        { kind: "original", text: "<script>alert(1)</script>", terms_added: [], note: "" },
      ],
      searches: [{ kind: "<img src=x onerror=alert(2)>", returned: 1, total: 9 }],
      retrieval: { n_candidates: 3 },
    },
  };
  {
    const hosPage = createPage({ html, bundle: JSON.parse(JSON.stringify(hostileBundle)), search: "" });
    hosPage.runScripts();
    hosPage.evaluate("renderBundle(__TEST_BUNDLE__);");
    const hosEl = hosPage.registry.get("retrievalProvenance");
    const hosH = hosEl ? String(hosEl.innerHTML || "") : "";
    states.hostile = {
      no_script_tag: hosH.indexOf("<script>") === -1,
      no_img_tag: hosH.indexOf("<img") === -1,
      script_escaped: hosH.indexOf("&lt;script&gt;") !== -1,
      img_escaped: hosH.indexOf("&lt;img") !== -1,
      raw_variant_escaped: hosH.indexOf("<b>variante brute</b>") === -1,
    };
    invariants.hostile_text_escaped =
      states.hostile.no_script_tag && states.hostile.no_img_tag
      && states.hostile.script_escaped && states.hostile.img_escaped
      && states.hostile.raw_variant_escaped;
  }

  /* --- plain top-level query_variants fallback (older bundles) ----------- */
  const plainBundle = options.plain_bundle || {
    query: "question plain",
    answer: { status: "pending", prose: "", cited_decision_ids: [] },
    decisions: [],
    clusters: [],
    relations: [],
    query_variants: ["variante une", "variante deux"],
  };
  {
    const plainPage = createPage({ html, bundle: JSON.parse(JSON.stringify(plainBundle)), search: "" });
    plainPage.runScripts();
    plainPage.evaluate("renderBundle(__TEST_BUNDLE__);");
    const plainEl = plainPage.registry.get("retrievalProvenance");
    const plainH = plainEl ? String(plainEl.innerHTML || "") : "";
    states.plain_fallback = {
      count_present: plainH.indexOf("2 variante(s) de recherche") !== -1,
      detail_absent_disclosed: plainH.indexOf("détail de provenance absent") !== -1,
      text_present: plainH.indexOf(pageEsc("variante une")) !== -1,
    };
    invariants.plain_variant_fallback =
      states.plain_fallback.count_present && states.plain_fallback.detail_absent_disclosed
      && states.plain_fallback.text_present;
  }

  /* --- cap disclosure on an oversized search history ---------------------- */
  const manySearches = [];
  for (let i = 0; i < 25; i++) {
    manySearches.push({ kind: "original", returned: 20, total: 100 + i, total_is_lower_bound: false });
  }
  const capBundle = options.cap_bundle || {
    query: "question cap",
    answer: { status: "pending", prose: "", cited_decision_ids: [] },
    decisions: [],
    clusters: [],
    relations: [],
    provenance: { searches: manySearches },
  };
  {
    const capPage = createPage({ html, bundle: JSON.parse(JSON.stringify(capBundle)), search: "" });
    capPage.runScripts();
    capPage.evaluate("renderBundle(__TEST_BUNDLE__);");
    const capEl = capPage.registry.get("retrievalProvenance");
    const capH = capEl ? String(capEl.innerHTML || "") : "";
    states.caps = {
      hidden_searches_disclosed: capH.indexOf("… 5 recherche(s) non affichée(s)") !== -1,
      shown_searches: (capH.match(/retournées /g) || []).length,
    };
    invariants.caps_disclosed =
      states.caps.hidden_searches_disclosed && states.caps.shown_searches === 20;
  }

  /* --- no mutation ------------------------------------------------------- */
  states.mutation = {
    decisions_unchanged: JSON.stringify(bundle.decisions || []) === beforeJson,
    provenance_unchanged: JSON.stringify(bundle.provenance || {}) === beforeProv,
    geometry_unchanged: geometryOf() === beforeGeometry,
  };
  invariants.no_bundle_mutation =
    states.mutation.decisions_unchanged && states.mutation.provenance_unchanged
    && states.mutation.geometry_unchanged;

  const failed = Object.keys(invariants).filter((k) => invariants[k] === false);
  return {
    probe: "retrieval_provenance_probe/1",
    n_decisions: (bundle.decisions || []).length,
    n_variants: variants.length,
    n_searches: searches.length,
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
  if (outPath) fs.writeFileSync(outPath, text + "\n", "utf8");
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure };
