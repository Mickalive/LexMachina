#!/usr/bin/env node
/* DOM-level probe for the sourced-answer evidence leg (FAST-MVP).
 *
 *   node product/answer_evidence_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Every enriched query_result_bundle carries ``answer.statements``: the verbatim
 * excerpts the answer was built from, each bound to a retrieved ``decision_id``
 * (the extractive fallback, the concept-coverage repair and the generative-audit
 * path all emit them).  The shipped page rendered only the prose and the
 * cited-id chips, so the per-claim supporting excerpt - the thing that makes the
 * answer "sourced" auditable rather than asserted - was invisible in the very
 * interface offered to audit it.
 *
 * The shipped page now:
 *   - renders ``answer.statements`` beside the answer (``#answerEvidence``),
 *     each row carrying its decision id as a clickable link into the decision
 *     panel, stripping ONLY upstream ``<mark>`` tags for display;
 *   - bounds long excerpts at ANSWER_STATEMENT_CHARS and the list at
 *     ANSWER_STATEMENT_MAX with explicit disclosure of the hidden remainder;
 *   - discloses cited decisions that carry no supporting excerpt in the bundle;
 *   - never links a statement whose decision_id is absent from the map (it is
 *     shown with an explicit "décision absente de la carte" pill);
 *   - shows the same excerpt(s) inside the decision detail panel for a cited
 *     decision, so answer -> evidence -> map stay one audit loop.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs a deterministic synthetic bundle (markup, long excerpt, 15
 * statements for truncation, an unknown decision id, a cited decision with no
 * excerpt, an uncited decision with no excerpt) and, when given a real bundle,
 * also checks that bundle's own statements.  It makes no legal-usefulness,
 * retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function stripMark(v) {
  return String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "");
}
function noLiteralMark(html) {
  return html.indexOf("&lt;mark") === -1 && html.indexOf("<mark") === -1;
}
function wordFrom(text) {
  /* No apostrophe/quotes: esc() turns them into entities, and the probe checks
   * the rendered HTML text.  Accented letters survive esc unchanged. */
  const m = /[\wÀ-ÿ.-]{5,}/.exec(stripMark(text));
  return m ? m[0] : null;
}
function statementRows(answer) {
  const raw = (answer && Array.isArray(answer.statements)) ? answer.statements : [];
  return raw.filter((s) => s && typeof s === "object" && String(s.text || "").trim());
}

const LONG_TEXT = "LongExtrait " + "verjaehrung mehrheit ".repeat(40) + "FIN";
const SYNTH_STATEMENTS = [
  {
    decision_id: "ans-1",
    concept: "concept A",
    relevance: 0.91,
    text: "<mark>Verjährung</mark> prévient l'extinction du droit invoqué.",
  },
  { decision_id: "ans-1", text: LONG_TEXT },
  { decision_id: "ans-2", text: "Extrait pour la deuxième décision sans balise." },
  {
    decision_id: "ans-unknown",
    text: "Extrait rattaché à une décision absente de la carte.",
  },
];
for (let i = 1; i <= 11; i++) {
  SYNTH_STATEMENTS.push({
    decision_id: i % 2 ? "ans-2" : "ans-1",
    text: "Extrait additionnel numéro " + i + " à l'appui de la réponse.",
  });
}

function syntheticBundle() {
  const mk = (id, i) => ({
    decision_id: id, court: "BGER", language: "de", docket_number: "4A_" + i + "/2026",
    rank: i, score: 1 - i / 10, provenance: {}, cluster_id: 0,
    x: (i - 1) / 10, y: -(i - 1) / 10, counter_status: "none",
    snippet: "snippet " + id, canonical_url: "https://example.com/" + id, citation: "",
  });
  return {
    query: "answer evidence audit",
    query_variants: [],
    answer: {
      status: "ready",
      method: "synthetic",
      model: "none",
      prose: "Réponse synthétique citant ans-1, ans-2 et ans-3.",
      cited_decision_ids: ["ans-1", "ans-2", "ans-3"],
      statements: JSON.parse(JSON.stringify(SYNTH_STATEMENTS)),
    },
    decisions: [
      mk("ans-1", 1), mk("ans-2", 2), mk("ans-3", 3), mk("ans-4", 4),
    ],
    clusters: [{ cluster_id: 0, size: 4, label: "synthetic", member_ids: [] }],
    relations: [],
    provenance: {},
  };
}

function syntheticChecks(html) {
  const bundle = syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const evidenceEl = page.registry.get("answerEvidence");
  const detail = page.registry.get("detail");
  const decisions = bundle.decisions;
  const beforeRows = JSON.stringify(decisions);
  const beforeAnswer = JSON.stringify(bundle.answer);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const evHtml = (evidenceEl && evidenceEl.innerHTML) || "";

  page.evaluate("showDetail('ans-1');");
  const d1 = detail.innerHTML || "";
  page.evaluate("showDetail('ans-4');");
  const d4 = detail.innerHTML || "";

  const states = {
    n_statements: SYNTH_STATEMENTS.length,
    section_rendered: evHtml.indexOf("Extraits à l’appui de la réponse") !== -1,
    evidence_markup_free: noLiteralMark(evHtml),
    evidence_has_word: evHtml.indexOf("Verjährung") !== -1,
    evidence_links_decision:
      evHtml.indexOf('class="cited-ref" data-id="ans-1"') !== -1,
    unknown_id_shown_unlinked:
      evHtml.indexOf("ans-unknown") !== -1
      && evHtml.indexOf('data-id="ans-unknown"') === -1
      && evHtml.indexOf("décision absente de la carte") !== -1,
    rows_rendered: (evHtml.match(/class="card ev-stmt"/g) || []).length,
    list_truncation_disclosed:
      evHtml.indexOf("… 3 autres extraits") !== -1
      && evHtml.indexOf("non affichés ici") !== -1,
    long_text_truncation_disclosed:
      evHtml.indexOf("extrait limité à 420 caractères sur") !== -1,
    missing_citation_disclosed:
      evHtml.indexOf("1 décision citée sans extrait d’appui") !== -1
      && evHtml.indexOf("ans-3") !== -1,
    concept_and_relevance_shown:
      evHtml.indexOf("concept A") !== -1 && evHtml.indexOf("pertinence 0.91") !== -1,
    detail_evidence_present:
      d1.indexOf("Extraits à l’appui de la réponse :") !== -1
      && d1.indexOf("Verjährung") !== -1
      && d1.indexOf("LongExtrait") !== -1,
    detail_markup_free: noLiteralMark(d1),
    detail_long_disclosed:
      d1.indexOf("(extrait limité à 420 caractères sur") !== -1,
    uncited_decision_has_no_answer_evidence:
      d4.indexOf("l’appui de la réponse") === -1,
    bundle_rows_identical: JSON.stringify(decisions) === beforeRows,
    bundle_answer_identical: JSON.stringify(bundle.answer) === beforeAnswer,
    geometry_identical: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === geometryBefore,
  };
  const invariants = {
    answer_evidence_section_rendered: states.section_rendered,
    answer_evidence_markup_cleaned: states.evidence_markup_free && states.evidence_has_word,
    answer_evidence_links_decision: states.evidence_links_decision,
    answer_evidence_unknown_id_not_linked: states.unknown_id_shown_unlinked,
    answer_evidence_list_truncation_disclosed:
      states.rows_rendered === 12 && states.list_truncation_disclosed,
    answer_evidence_text_truncation_disclosed: states.long_text_truncation_disclosed,
    answer_evidence_missing_citation_disclosed: states.missing_citation_disclosed,
    answer_evidence_concept_and_relevance_shown: states.concept_and_relevance_shown,
    detail_shows_answer_evidence: states.detail_evidence_present && states.detail_markup_free,
    detail_answer_evidence_long_disclosed: states.detail_long_disclosed,
    uncited_decision_has_no_answer_evidence: states.uncited_decision_has_no_answer_evidence,
    no_bundle_mutation:
      states.bundle_rows_identical && states.bundle_answer_identical
      && states.geometry_identical,
  };
  return { invariants, states };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const evidenceEl = page.registry.get("answerEvidence");
  const detail = page.registry.get("detail");
  const evHtml = (evidenceEl && evidenceEl.innerHTML) || "";
  const decisions = bundle.decisions || [];
  const answer = bundle.answer || {};
  const rows = statementRows(answer);
  const onMap = new Set(decisions.map((d) => String(d.decision_id)));
  const beforeRows = JSON.stringify(decisions);
  const beforeAnswer = JSON.stringify(answer);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const covered = new Set(rows.map((r) => String(r.decision_id || "")).filter(Boolean));
  const citedMissing = (Array.isArray(answer.cited_decision_ids) ? answer.cited_decision_ids : [])
    .filter((id) => typeof id === "string" && id && !covered.has(id));

  const states = {
    n_statements: rows.length,
    n_cited_missing_evidence: citedMissing.length,
    n_unknown_decision_ids: rows.filter(
      (r) => r.decision_id && !onMap.has(String(r.decision_id))
    ).length,
    section_rendered: true,
    markup_free: true,
    links_present: true,
    truncation_disclosed: true,
    missing_disclosed: true,
    detail_evidence_present: true,
    detail_markup_free: true,
    checked_ids: [],
    failures: [],
  };

  if (!rows.length) {
    states.skipped = "bundle carries no answer.statements";
    /* Pending answers are silent; answered responses that cite decisions
     * without any excerpt must say so. */
    const answered = answer.status === "ready" || answer.status === "degraded";
    const cited = Array.isArray(answer.cited_decision_ids) ? answer.cited_decision_ids : [];
    if (answered && cited.length) {
      states.section_rendered =
        evHtml.indexOf("Aucun extrait d’appui n’est fourni dans ce bundle") !== -1;
      if (!states.section_rendered) states.failures.push({ leg: "missing_section" });
    } else {
      states.section_rendered = evHtml === "";
      if (!states.section_rendered) states.failures.push({ leg: "unexpected_section" });
    }
  } else {
    states.section_rendered = evHtml.indexOf("Extraits à l’appui de la réponse") !== -1;
    if (!states.section_rendered) states.failures.push({ leg: "section" });
    states.markup_free = noLiteralMark(evHtml);
    if (!states.markup_free) states.failures.push({ leg: "markup" });

    const shown = rows.slice(0, 12);
    for (let i = 0; i < shown.length; i++) {
      const r = shown[i];
      const clipped = stripMark(r.text).trim().slice(0, 420);
      const sample = wordFrom(clipped);
      if (sample && evHtml.toLowerCase().indexOf(sample.toLowerCase()) === -1) {
        states.failures.push({ leg: "statement_text", index: i, sample });
        states.section_rendered = false;
      }
      const id = String(r.decision_id || "");
      if (id && onMap.has(id) && evHtml.indexOf('data-id="' + id + '"') === -1) {
        /* Only the first occurrence of each on-map id is required to be a link;
         * a row beyond the list cap or an unknown id is handled elsewhere. */
        states.links_present = false;
        states.failures.push({ leg: "statement_link", id });
      }
    }
    if (rows.length > 12) {
      const hidden = rows.length - 12;
      states.truncation_disclosed =
        evHtml.indexOf("… " + hidden + " autre") !== -1;
      if (!states.truncation_disclosed) states.failures.push({ leg: "truncation" });
    }
    if (citedMissing.length) {
      states.missing_disclosed =
        evHtml.indexOf(citedMissing.length + " décision") !== -1;
      if (!states.missing_disclosed) states.failures.push({ leg: "missing_citations" });
    }
    const firstOnMap = rows.find((r) => r.decision_id && onMap.has(String(r.decision_id)));
    if (firstOnMap) {
      const id = String(firstOnMap.decision_id);
      states.checked_ids.push(id);
      page.evaluate("showDetail(" + JSON.stringify(id) + ");");
      const h = detail.innerHTML || "";
      const sample = wordFrom(stripMark(firstOnMap.text).trim().slice(0, 420));
      states.detail_evidence_present =
        h.indexOf("l’appui de la réponse") !== -1
        && (!sample || h.toLowerCase().indexOf(sample.toLowerCase()) !== -1);
      if (!states.detail_evidence_present) {
        states.failures.push({ id, leg: "detail_evidence", sample });
      }
      states.detail_markup_free = noLiteralMark(h);
      if (!states.detail_markup_free) states.failures.push({ id, leg: "detail_markup" });
    }
  }

  const bundleRowsIdentical = JSON.stringify(decisions) === beforeRows;
  const bundleAnswerIdentical = JSON.stringify(answer) === beforeAnswer;
  const geometryIdentical = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  ) === geometryBefore;

  const invariants = {
    real_answer_evidence_section: states.section_rendered,
    real_answer_evidence_markup_free: states.markup_free && states.detail_markup_free,
    real_answer_evidence_links: states.links_present,
    real_answer_evidence_truncation_disclosed: states.truncation_disclosed,
    real_answer_evidence_missing_citations_disclosed: states.missing_disclosed,
    real_answer_evidence_in_detail: states.detail_evidence_present,
    real_no_bundle_mutation:
      bundleRowsIdentical && bundleAnswerIdentical && geometryIdentical,
  };
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "answer_evidence_probe/1",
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
