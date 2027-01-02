#!/usr/bin/env node
/* DOM probe for the answer <-> counter-authority coverage panel.
 *
 *   node product/answer_counter_coverage_probe.js [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §8 requires the sourced answer to "mention material
 * counter-authorities / exceptions surfaced by the adversarial pass" and to
 * "provide links / identifiers so the user can inspect the underlying
 * decision".  The page never rewrites the model's prose, so what it CAN state
 * without inventing anything is the set relation the bundle already carries:
 * the rows the product qualifies as counter-authorities (isCounter, the ONE
 * predicate) versus the ids the answer cites.  This leg renders that relation
 * as an explicit panel, so the jurist reads "the answer left N qualified
 * counter-authorities uncited" instead of inferring silence from two panels
 * that never meet.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js and measures
 * what renderAnswerCounterCoverage() actually writes.  No predicate lives
 * here: this module measures, the test asserts.
 *
 * No retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function row(id, extra) {
  return Object.assign({
    decision_id: id, court: "BGER", language: "fr", docket_number: "4A_" + id,
    rank: 1, score: 0.9, snippet: "preuve " + id, regeste: "", full_text: "",
    title: "", cluster_id: 0, x: 0, y: 0, counter_status: "none",
    provenance: {}, canonical_url: "https://example.com/" + id, citation: "",
  }, extra || {});
}

/* Answered bundle: one cited qualified row, one uncited qualified row, one
 * adversarial DISCOVERY (channels only, never a qualification) and one plain
 * row.  The coverage must count exactly the two isCounter rows. */
function answeredBundle() {
  return {
    query: "couverture reponse contre-autorites", query_variants: [],
    answer: {
      status: "ready", method: "synthetic", model: "none",
      prose: "Réponse synthétique.", cited_decision_ids: ["cov-cited"],
      statements: [],
    },
    decisions: [
      row("cov-cited", {
        rank: 1, x: 0.0, y: 0.0, counter_status: "candidate-limiting",
        counter_evidence: "La réserve est expresse.", counter_evidence_verified: true,
      }),
      row("cov-uncited", {
        rank: 2, x: 0.1, y: 0.0, counter_status: "candidate-contrary",
        counter_evidence: "La jurisprudence admet l’exception.",
        counter_evidence_verified: true, counter_uncertainty: 0.2,
      }),
      row("cov-adv", {
        rank: 3, x: 0.2, y: 0.1, channels: ["adversarial.minority"],
      }),
      row("cov-plain", { rank: 4, x: -0.2, y: 0.1 }),
    ],
    clusters: [
      { cluster_id: 0, size: 4, label: "couverture", member_ids:
        ["cov-cited", "cov-uncited", "cov-adv", "cov-plain"] },
    ],
    relations: [], provenance: {},
  };
}

function bundleWith(decisions, answer) {
  const b = answeredBundle();
  b.decisions = decisions;
  b.answer = answer;
  b.clusters = [{ cluster_id: 0, size: decisions.length, label: "b",
    member_ids: decisions.map(d => d.decision_id) }];
  return b;
}

function answered(cited) {
  return { status: "ready", method: "synthetic", model: "none",
    prose: "Réponse.", cited_decision_ids: cited, statements: [] };
}

function idsIn(text) {
  const out = [];
  const re = /data-id="([^"]+)"/g;
  let m;
  while ((m = re.exec(text)) !== null) out.push(m[1]);
  return out;
}

function uncitedRegion(html) {
  const at = html.indexOf('id="answerCounterUncited"');
  return at === -1 ? "" : html.slice(at);
}

function boot(bundle, html, fetchImpl) {
  const page = createPage({ html, bundle, search: "", fetchImpl });
  page.runScripts();
  return page;
}

function coverageHtml(page) {
  const el = page.registry.get("answerCounterCoverage");
  return el ? el.innerHTML || "" : null;
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html
    : fs.readFileSync(HTML_PATH, "utf8");
  const invariants = {};
  const states = {};
  const ok = (name, condition, detail) => {
    invariants[name] = !!condition;
    states[name] = detail;
    return !!condition;
  };

  const bundle = answeredBundle();
  const bytes0 = JSON.stringify(bundle);
  const page = boot(bundle, html);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const main = coverageHtml(page);
  const headerOk = main.indexOf("2 contre-autorités qualifiées") !== -1
    && main.indexOf("1 citée dans la réponse") !== -1
    && main.indexOf("1 non citée") !== -1;
  ok("coverage_counts_qualified_cited_uncited", headerOk, { html: main.slice(0, 600) });

  const region = uncitedRegion(main);
  const uncitedIds = idsIn(region);
  ok("uncited_list_names_exactly_the_uncited_rows",
    uncitedIds.length === 1 && uncitedIds[0] === "cov-uncited"
      && main.indexOf('data-id="cov-adv"') === -1
      && region.indexOf('data-id="cov-cited"') === -1
      && main.indexOf('data-id="cov-cited"') !== -1,
    { uncited_ids: uncitedIds, cited_link_present:
      main.indexOf('data-id="cov-cited"') !== -1 });

  /* The panel's links target the SAME decision panel every other affordance
     opens; the shim does not replay per-node handlers, so the probe drives the
     named entry point and the contract asserts the wiring text uses it. */
  const detailBefore = page.evaluate("SELECTED_ID");
  page.evaluate("openCoverageDecision('cov-uncited');");
  const detailEl = page.registry.get("detail");
  ok("uncited_row_opens_the_decision_detail_panel",
    detailBefore === null
      && page.evaluate("SELECTED_ID") === "cov-uncited"
      && (detailEl.style.display || "") === "block"
      && (detailEl.innerHTML || "").indexOf("cov-uncited") !== -1
      && html.indexOf("openCoverageDecision(a.dataset.id)") !== -1,
    { selected: page.evaluate("SELECTED_ID"),
      display: detailEl.style.display,
      wiring: html.indexOf("openCoverageDecision(a.dataset.id)") !== -1 });
  page.evaluate("clearSelection();");

  /* No qualified counter row at all: no section, no verdict. */
  const none = bundleWith(
    [row("plain-1", { rank: 1 }), row("plain-2", { rank: 2 })],
    answered([]));
  const nonePage = boot(none, html);
  nonePage.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const noneHtml = coverageHtml(nonePage);

  /* Qualified rows exist but the answer has not arrived: publishing a
     coverage verdict now would claim the answer omitted something it never
     produced. */
  const pending = answeredBundle();
  pending.answer = { status: "pending", prose: "", cited_decision_ids: [],
    statements: [] };
  const pendingPage = boot(pending, html);
  pendingPage.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const pendingHtml = coverageHtml(pendingPage);
  ok("no_section_without_qualified_row_or_without_an_answer",
    noneHtml === "" && pendingHtml === "",
    { no_qualified: noneHtml, pending_answer: pendingHtml });

  /* Every qualified row cited: the page SAYS so, so silence is never
     ambiguous, and no uncited list is rendered. */
  const allCited = bundleWith(
    [row("cov-a", { rank: 1, counter_status: "candidate-limiting",
      counter_evidence: "La réserve est expresse.",
      counter_evidence_verified: true }),
     row("cov-b", { rank: 2, counter_status: "candidate-contrary",
      counter_evidence: "L’exception est recevable.",
      counter_evidence_verified: true })],
    answered(["cov-a", "cov-b"]));
  const allPage = boot(allCited, html);
  allPage.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const allHtml = coverageHtml(allPage);
  ok("all_cited_is_disclosed_explicitly",
    allHtml.indexOf("Toutes les contre-autorités qualifiées") !== -1
      && uncitedRegion(allHtml) === ""
      && allHtml.indexOf("2 citées dans la réponse") !== -1
      && allHtml.indexOf("0 non citée") !== -1,
    { html: allHtml.slice(0, 600) });

  /* Bounded list: 15 uncited rows -> 12 cards + an explicit disclosure that
     names where the rest live.  Never a silent truncation. */
  const manyRows = [];
  for (let i = 1; i <= 15; i += 1) {
    manyRows.push(row("many-" + i, {
      rank: i, counter_status: "candidate-limiting",
      counter_evidence: "Élément " + i, counter_evidence_verified: true,
    }));
  }
  const many = bundleWith(manyRows, answered([]));
  const manyPage = boot(many, html);
  manyPage.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const manyHtml = coverageHtml(manyPage);
  const manyRegion = uncitedRegion(manyHtml);
  const manyCards = (manyRegion.match(/class="card counter"/g) || []).length;
  ok("uncited_list_is_bounded_with_disclosure",
    manyCards === 12 && manyRegion.indexOf("… 3 autre") !== -1
      && manyRegion.indexOf("Contre-autorités / exceptions") !== -1
      && manyRegion.indexOf('data-id="many-13"') === -1
      && manyRegion.indexOf('data-id="many-12"') !== -1,
    { cards: manyCards, ids: idsIn(manyRegion).length });

  /* Display-only: the bundle bytes and the map geometry do not move. */
  const ptsBefore = page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))");
  page.evaluate("renderAnswerCounterCoverage();");
  const ptsAfter = page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))");
  ok("coverage_is_display_only",
    JSON.stringify(bundle) === bytes0 && ptsBefore === ptsAfter
      && page.evaluate("answerCounterCoverageData().qualified.length") === 2,
    { bundle_equal: JSON.stringify(bundle) === bytes0,
      geometry_equal: ptsBefore === ptsAfter });

  /* A new question clears the panel before retrieval, like every other
     query-scoped panel. */
  const slowBundle = answeredBundle();
  const slow = boot(slowBundle, html, () => new Promise(() => {}));
  slow.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const preReset = coverageHtml(slow);
  slow.evaluate('document.getElementById("q").value="question suivante";'
    + "window.__LEX_PROBE_RUN__ = run(); 1;");
  const postReset = coverageHtml(slow);
  ok("new_query_reset_clears_coverage",
    preReset.indexOf("1 non citée") !== -1 && postReset === "",
    { pre: preReset.slice(0, 200), post: postReset });

  const failed = Object.keys(invariants).filter(k => !invariants[k]);
  return {
    schema: "product-answer-counter-coverage-probe/1",
    all_invariants: failed.length === 0,
    invariants,
    failed_invariants: failed,
    states,
    claim_ceiling:
      "Display-state only: asserts that the answer panel states the set "
      + "relation between qualified counter-authorities and the ids the answer "
      + "cites, lists exactly the uncited rows one click from the decision "
      + "panel, discloses the all-cited and bounded-list cases, stays silent "
      + "without an answer, leaves bundle bytes and geometry untouched and "
      + "clears on a new question. No retrieval, answer-quality, "
      + "legal-usefulness, frozen-bar or serve claim.",
  };
}

module.exports = { measure, answeredBundle };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const report = measure({ html: files[0] ? fs.readFileSync(files[0], "utf8") : undefined });
  const text = JSON.stringify(report, null, 1);
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text + "\n");
  }
  console.log(text);
  process.exit(report.all_invariants ? 0 : 1);
}
