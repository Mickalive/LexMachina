#!/usr/bin/env node
/* DOM-level probe for answer uncertainty disclosure (FAST-MVP, QUERY_MAP_MVP §8).
 *
 *   node product/answer_uncertainty_disclosure_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * §8 requires a sourced answer that is honest about what the retrieved corpus
 * supports.  The server already writes two provenance records for that:
 *
 *   - provenance.answer_gap_contract: when the generative model declined to
 *     cite, the product measured per-concept lexical coverage of the retrieved
 *     result set, quoted verbatim passages for the covered concepts from
 *     decisions in this bundle, and named the concepts the corpus does NOT
 *     cover (with the row counts that back it).
 *   - provenance.answer_coverage: when a topic completeness contract matched,
 *     the product appended verbatim quotes to fill omitted material conditions
 *     and recorded both the fills (with their source decision) and the
 *     elements it could NOT fill.
 *
 * Before this leg neither record was rendered anywhere on the shipped page:
 * a jurist saw an extractive answer referencing
 * "provenance.answer_gap_contract" in prose and had no way to read the
 * measurement on the page, and a product-appended completeness fill was
 * indistinguishable from the model's own statement.
 *
 * The shipped page now renders, in the ANSWER panel:
 *   - id="answerGapCoverage" only when answer_gap_contract.fired === true:
 *     under-covered concept tokens with their measured row counts over the
 *     retrieved denominator, covered concepts with counts, the reason code,
 *     the measurement's claim ceiling, and every quoted decision as a link
 *     into the decision panel (an id not present in this bundle is disclosed
 *     as absent, never rendered as a dead link; quotes beyond the cap are
 *     disclosed, never silently dropped);
 *   - id="answerCompleteness" only when answer_coverage carries at least one
 *     fill or unfilled element: what the PRODUCT filled from cited sources
 *     (with its source decision linked) and what remains unsupported;
 *   - neither card for a bundle whose gap did not fire and whose coverage
 *     report has nothing to say.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js and
 * always runs deterministic synthetic bundles plus, when a real bundle is
 * given, that bundle's own provenance.  It reads the reports, never mutates
 * them, and makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function row(id, rank, x, y) {
  return {
    decision_id: id, court: "BGER", language: "de", docket_number: "4A_" + rank + "/2026",
    rank, score: 1 - rank / 100, provenance: {}, cluster_id: 0, x, y,
    counter_status: "none", snippet: "snippet " + id,
    canonical_url: "https://example.com/" + id, citation: "",
  };
}

function clustersFor(rows) {
  return [{ cluster_id: 0, size: rows.length, label: "uncertainty", member_ids: [] }];
}

function gapBundle() {
  const rows = [row("ug-1", 1, 0, 0), row("ug-2", 2, 0.1, 0.1),
                row("ug-3", 3, -0.1, 0.1), row("ug-4", 4, 0.1, -0.1)];
  const quotes = [
    { concept: "fursorgepflicht", decision_id: "ug-2", quote: "Q1", citation: "C1" },
    { concept: "fursorgepflicht", decision_id: "ug-absent", quote: "Q2", citation: "C2" },
  ];
  for (let i = 3; i <= 14; i++) {
    quotes.push({
      concept: "fursorgepflicht",
      decision_id: (i % 2 === 0) ? "ug-2" : "ug-3",
      quote: "Q" + i, citation: "C" + i,
    });
  }
  return {
    query: "Aktive Fursorgepflicht bei Kapitalverletzung?", query_variants: [],
    answer: {
      status: "degraded", method: "concept_coverage_extractive_v1", model: "none",
      prose: "Abdeckung der Anfrage durch den abgerufenen Bestand",
      cited_decision_ids: ["ug-2", "ug-3"],
    },
    decisions: rows,
    clusters: clustersFor(rows),
    relations: [],
    provenance: {
      answer_gap_contract: {
        schema: "product-answer-gap-contract/1",
        fired: true,
        reason: "generative_answer_declined_to_cite",
        coverage: {
          concepts: ["kapitalverletzung", "fursorgepflicht", "uberwachungspflicht", "vertrag"],
          rows_per_concept: {
            kapitalverletzung: 0, fursorgepflicht: 12,
            uberwachungspflicht: 0, vertrag: 3,
          },
          covered: ["fursorgepflicht", "vertrag"],
          under_covered: ["kapitalverletzung", "uberwachungspflicht"],
          n_decisions: 40,
          n_decisions_with_text: 31,
        },
        under_covered: ["kapitalverletzung", "uberwachungspflicht"],
        quotes,
        n_quotes: quotes.length,
        claimed_ids: ["ug-2", "ug-3"],
        claim_ceiling: "lexical coverage measurement of the retrieved set only",
      },
      answer_coverage: {
        method: "answer_completeness_contract_v1", contract: null,
        checked_elements: [], missing_before: [], fills: [], unfilled: [],
        changed: false,
      },
    },
  };
}

function coverageBundle() {
  const rows = [row("cov-1", 1, 0, 0), row("cov-2", 2, 0.1, 0.1)];
  return {
    query: "Art. 257d OR: quand le congé prend-il effet ?", query_variants: [],
    answer: {
      status: "ready", method: "synthetic", model: "none",
      prose: "Réponse sourcée avec condition ajoutée par le produit.",
      cited_decision_ids: ["cov-1"],
    },
    decisions: rows,
    clusters: clustersFor(rows),
    relations: [],
    provenance: {
      answer_gap_contract: {
        schema: "product-answer-gap-contract/1", fired: false,
        reason: "answer already cites retrieved decisions",
        coverage: {}, quotes: [], under_covered: [],
      },
      answer_coverage: {
        method: "answer_completeness_contract_v1",
        contract: "rent-arrears-termination",
        checked_elements: ["notice-period-30-days", "good-faith-limitation"],
        missing_before: ["notice-period-30-days", "good-faith-limitation"],
        fills: [{
          element: "notice-period-30-days",
          label: "30-day payment/notice period before termination",
          decision_id: "cov-1", decision_rank: 1, court: "BGER", language: "fr",
          matched_pattern: "30", quote: "un délai de 30 jours",
        }],
        unfilled: [{
          element: "good-faith-limitation",
          reason: "no_retrieved_source_states_it",
        }],
        changed: true,
      },
    },
  };
}

function quietBundle() {
  const rows = [row("qt-1", 1, 0, 0)];
  return {
    query: "quiet", query_variants: [],
    answer: { status: "ready", method: "synthetic", prose: "Réponse.", cited_decision_ids: [] },
    decisions: rows,
    clusters: clustersFor(rows),
    relations: [],
    provenance: {
      answer_gap_contract: { fired: false, reason: "answer already cites retrieved decisions" },
      answer_coverage: {
        method: "answer_completeness_contract_v1", contract: "rent-arrears-termination",
        checked_elements: [], missing_before: [], fills: [], unfilled: [], changed: false,
      },
    },
  };
}

function malformedBundle() {
  const rows = [row("mal-1", 1, 0, 0)];
  return {
    query: "malformed", query_variants: [],
    answer: { status: "ready", method: "synthetic", prose: "Réponse.", cited_decision_ids: [] },
    decisions: rows,
    clusters: clustersFor(rows),
    relations: [],
    provenance: {
      answer_gap_contract: {
        fired: true, coverage: "not-an-object", quotes: "not-an-array",
        under_covered: [1, null, "kapitalverletzung"],
      },
      answer_coverage: { fills: [null, { element: "orphan-element" }], unfilled: [] },
    },
  };
}

function hasCard(html, id) {
  return String(html || "").indexOf('id="' + id + '"') !== -1;
}

/* The card's own HTML slice, so a token in the Sources row or elsewhere in the
 * answer panel can never satisfy an assertion written for this card. */
function cardOf(html, id) {
  const source = String(html || "");
  const at = source.indexOf('id="' + id + '"');
  if (at === -1) return "";
  const start = source.lastIndexOf("<div", at);
  const end = source.indexOf("</div>", at);
  return source.slice(start === -1 ? at : start, end === -1 ? source.length : end + 6);
}

function renderOf(html, bundle) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  const before = JSON.stringify(bundle);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  return { page, before, meta: page.registry.get("answerMeta").innerHTML || "" };
}

function syntheticChecks(html) {
  const invariants = {};
  const states = { failures: [] };
  const fail = (leg, detail) => states.failures.push(Object.assign({ leg }, detail || {}));

  /* 1. Gap fired: measured under-coverage + quotes + links. */
  const gap = gapBundle();
  const gapView = renderOf(html, gap);
  const gm = gapView.meta;
  const gc = cardOf(gm, "answerGapCoverage");
  const underText = "«kapitalverletzung» (0 / 40)";
  const coveredText = "«fursorgepflicht» (12 / 40)";
  states.gap_card_present = hasCard(gm, "answerGapCoverage") && gc !== "";
  states.gap_under_covered = gc.indexOf(underText) !== -1
    && gc.indexOf("«uberwachungspflicht» (0 / 40)") !== -1;
  states.gap_covered = gc.indexOf(coveredText) !== -1
    && gc.indexOf("«vertrag» (3 / 40)") !== -1;
  states.gap_reason = gc.indexOf("generative_answer_declined_to_cite") !== -1;
  states.gap_claim_ceiling = gc.indexOf(
    "pas une affirmation sur l’ensemble de la jurisprudence suisse") !== -1;
  states.gap_denominator_detail = gc.indexOf("dont 31 avec texte") !== -1;

  const anchors = (gc.match(/data-id="ug-2"/g) || []).length;
  const quoteSpans = (gc.match(/class="answer-gap-quote"/g) || []).length;
  states.gap_quotes_listed = anchors === 6 && quoteSpans === 12;
  states.gap_quotes_truncation = gc.indexOf("2 autres extraits non listés ici") !== -1;
  states.gap_absent_quote = gc.indexOf("ug-absent") !== -1
    && gc.indexOf("absent du bundle") !== -1
    && gc.indexOf('data-id="ug-absent"') === -1;
  invariants.gap_coverage_measurement_published =
    states.gap_card_present && states.gap_under_covered && states.gap_covered
    && states.gap_denominator_detail;
  if (!invariants.gap_coverage_measurement_published) fail("gap_measurement");
  invariants.gap_reason_and_ceiling_published =
    states.gap_reason && states.gap_claim_ceiling;
  if (!invariants.gap_reason_and_ceiling_published) fail("gap_claim_ceiling");
  invariants.gap_quotes_disclosed_without_dead_link =
    states.gap_quotes_listed && states.gap_quotes_truncation && states.gap_absent_quote;
  if (!invariants.gap_quotes_disclosed_without_dead_link) fail("gap_quotes");

  gapView.page.evaluate("openCited('ug-2');");
  const gapDetail = gapView.page.registry.get("detail").innerHTML || "";
  states.gap_quote_link_opens_detail = gapDetail.indexOf("ug-2") !== -1
    && gapDetail.indexOf("Ouvrir la source") !== -1;
  invariants.gap_quote_link_opens_decision = states.gap_quote_link_opens_detail;
  if (!invariants.gap_quote_link_opens_decision) fail("gap_link");

  states.gap_bundle_identical = gapView.before
    === gapView.page.evaluate("JSON.stringify(BUNDLE)");
  invariants.gap_rendering_never_mutates_bundle = states.gap_bundle_identical;
  if (!invariants.gap_rendering_never_mutates_bundle) fail("gap_mutation");

  /* 2. Coverage report: product fills and unfilled elements. */
  const cov = coverageBundle();
  const covView = renderOf(html, cov);
  const cm = covView.meta;
  const cc = cardOf(cm, "answerCompleteness");
  states.coverage_card_present = hasCard(cm, "answerCompleteness") && cc !== "";
  states.coverage_gap_card_absent = !hasCard(cm, "answerGapCoverage");
  states.coverage_fill = cc.indexOf("30-day payment/notice period before termination") !== -1
    && cc.indexOf('data-id="cov-1"') !== -1
    && cc.indexOf("par le produit à partir de sources citées") !== -1;
  states.coverage_unfilled = cc.indexOf("good-faith-limitation") !== -1
    && cc.indexOf("no_retrieved_source_states_it") !== -1;
  states.coverage_contract = cc.indexOf("rent-arrears-termination") !== -1;
  invariants.coverage_card_reports_fills_and_unfilled =
    states.coverage_card_present && states.coverage_gap_card_absent
    && states.coverage_fill && states.coverage_unfilled && states.coverage_contract;
  if (!invariants.coverage_card_reports_fills_and_unfilled) fail("coverage_card");

  covView.page.evaluate("openCited('cov-1');");
  const covDetail = covView.page.registry.get("detail").innerHTML || "";
  states.coverage_fill_link_opens_detail = covDetail.indexOf("cov-1") !== -1
    && covDetail.indexOf("Ouvrir la source") !== -1;
  invariants.coverage_fill_link_opens_decision = states.coverage_fill_link_opens_detail;
  if (!invariants.coverage_fill_link_opens_decision) fail("coverage_link");

  states.coverage_bundle_identical = covView.before
    === covView.page.evaluate("JSON.stringify(BUNDLE)");
  invariants.coverage_rendering_never_mutates_bundle = states.coverage_bundle_identical;
  if (!invariants.coverage_rendering_never_mutates_bundle) fail("coverage_mutation");

  /* 3. Quiet bundle: no fired gap, nothing filled/unfilled -> no cards, no
   *    "not covered" claim. */
  const quiet = quietBundle();
  const quietView = renderOf(html, quiet);
  const qm = quietView.meta;
  states.quiet_no_gap_card = !hasCard(qm, "answerGapCoverage");
  states.quiet_no_coverage_card = !hasCard(qm, "answerCompleteness");
  states.quiet_no_claim = qm.indexOf("non couverte") === -1
    && qm.indexOf("non couvert") === -1;
  invariants.quiet_bundle_makes_no_uncertainty_claim =
    states.quiet_no_gap_card && states.quiet_no_coverage_card && states.quiet_no_claim;
  if (!invariants.quiet_bundle_makes_no_uncertainty_claim) fail("quiet_claim");

  /* 4. Malformed reports: never throw, never print undefined/NaN, never
   *    claim coverage that the report does not carry. */
  const mal = malformedBundle();
  let threw = null;
  let mm = "";
  try {
    mm = renderOf(html, mal).meta;
  } catch (err) {
    threw = String(err && err.message || err);
  }
  states.malformed_threw = threw;
  states.malformed_no_literals =
    threw === null && mm.indexOf("undefined") === -1 && mm.indexOf("NaN") === -1;
  states.malformed_no_false_gap_claim =
    threw === null && mm.indexOf("Aucune notion mesurée comme non couverte") === -1;
  states.malformed_under_token_published =
    threw === null && mm.indexOf("kapitalverletzung") !== -1;
  invariants.malformed_reports_render_safely_and_honestly =
    states.malformed_threw === null && states.malformed_no_literals
    && states.malformed_no_false_gap_claim && states.malformed_under_token_published;
  if (!invariants.malformed_reports_render_safely_and_honestly) {
    fail("malformed", { threw, meta: mm.slice(0, 300) });
  }

  return { invariants, states };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  const before = JSON.stringify(bundle);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const prov = (bundle && bundle.provenance) || {};
  const gap = prov.answer_gap_contract;
  const cov = prov.answer_coverage;
  const gapFired = !!gap && typeof gap === "object" && gap.fired === true;
  const fills = cov && typeof cov === "object" && Array.isArray(cov.fills) ? cov.fills : [];
  const unfilled = cov && typeof cov === "object" && Array.isArray(cov.unfilled)
    ? cov.unfilled : [];
  const coverageApplicable = fills.length > 0 || unfilled.length > 0;
  const meta = page.registry.get("answerMeta").innerHTML || "";
  const states = {
    failures: [],
    gap_fired: gapFired,
    coverage_applicable: coverageApplicable,
    n_fills: fills.length,
    n_unfilled: unfilled.length,
    skipped: null,
  };
  const invariants = {};

  states.gap_card_present = hasCard(meta, "answerGapCoverage");
  invariants.real_gap_card_present_iff_fired = states.gap_card_present === gapFired;
  if (!invariants.real_gap_card_present_iff_fired) {
    states.failures.push({ leg: "gap_presence", gapFired, present: states.gap_card_present });
  }
  states.coverage_card_present = hasCard(meta, "answerCompleteness");
  invariants.real_coverage_card_present_iff_applicable =
    states.coverage_card_present === coverageApplicable;
  if (!invariants.real_coverage_card_present_iff_applicable) {
    states.failures.push({ leg: "coverage_presence", coverageApplicable,
      present: states.coverage_card_present });
  }

  if (gapFired) {
    const c = (gap.coverage && typeof gap.coverage === "object") ? gap.coverage : {};
    const rpc = (c.rows_per_concept && typeof c.rows_per_concept === "object")
      ? c.rows_per_concept : {};
    const under = Array.isArray(gap.under_covered) && gap.under_covered.length
      ? gap.under_covered : (Array.isArray(c.under_covered) ? c.under_covered : []);
    const total = typeof c.n_decisions === "number" ? c.n_decisions : null;
    const missing = under.filter((token) => {
      const want = total !== null
        ? "«" + token + "» (" + String(rpc[token] == null ? "?" : rpc[token]) + " / " + total + ")"
        : "«" + token + "»";
      return meta.indexOf(want) === -1;
    });
    states.missing_under_covered = missing;
    invariants.real_under_covered_tokens_and_counts_published = missing.length === 0;
    if (missing.length) states.failures.push({ leg: "gap_tokens", missing });
    states.reason_published = typeof gap.reason !== "string"
      || gap.reason === "" || meta.indexOf(gap.reason) !== -1;
    invariants.real_gap_reason_published = states.reason_published;
    if (!states.reason_published) states.failures.push({ leg: "gap_reason", reason: gap.reason });
  }
  if (coverageApplicable) {
    const missing = [];
    for (const u of unfilled) {
      if (!u || typeof u !== "object") continue;
      if (u.element && meta.indexOf(String(u.element)) === -1) missing.push(String(u.element));
    }
    for (const f of fills) {
      if (!f || typeof f !== "object") continue;
      if (f.element && meta.indexOf(String(f.element)) === -1) missing.push(String(f.element));
      if (f.decision_id) {
        const id = String(f.decision_id);
        const inBundle = (bundle.decisions || []).some((d) => String(d.decision_id) === id);
        if (inBundle && meta.indexOf('data-id="' + id + '"') === -1) missing.push(id);
      }
    }
    states.missing_coverage_elements = missing;
    invariants.real_coverage_elements_published = missing.length === 0;
    if (missing.length) states.failures.push({ leg: "coverage_elements", missing });
  }

  states.bundle_identical = before === page.evaluate("JSON.stringify(BUNDLE)");
  invariants.real_rendering_never_mutates_bundle = states.bundle_identical;
  if (!states.bundle_identical) states.failures.push({ leg: "mutation" });

  if (!gapFired && !coverageApplicable) {
    states.skipped = "bundle carries neither a fired answer_gap_contract nor an applied answer_coverage report";
  }
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "answer_uncertainty_disclosure_probe/1",
    invariants: { ...synthetic.invariants },
    states: { synthetic: synthetic.states },
  };
  if (options.bundle) {
    const real = realChecks(options.bundle, html);
    Object.assign(report.invariants, real.invariants);
    report.states.real = real.states;
    report.bundle = options.bundle_path || null;
    report.n_decisions = (options.bundle.decisions || []).length;
    report.n_clusters = (options.bundle.clusters || []).length;
  } else {
    report.n_decisions = gapBundle().decisions.length;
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
module.exports = { measure, gapBundle, coverageBundle, quietBundle, malformedBundle };
