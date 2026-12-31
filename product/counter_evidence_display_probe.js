#!/usr/bin/env node
/* DOM-level probe for the counter-authority display/audit leg (FAST-MVP).
 *
 *   node product/counter_evidence_display_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Counter rows carry verbatim upstream evidence that can include <mark>
 * highlight tags.  Cycle 52431781119 cleaned those tags for local decision
 * text, but the counter card, tooltip and detail panel still escaped the raw
 * string, so a jurist saw literal "<mark>…</mark>" markup in the very evidence
 * the product uses to justify a counter-authority classification.
 *
 * The v68 rejection/incumbent leg also writes
 * ``counter_evidence_unevidenced_reason`` on a row it downgrades, and
 * ``counter_uncertainty`` is numeric on most counter rows.  The page rendered
 * neither on an evidenced row and never named the downgrade reason, so a
 * downgraded row looked like a generic "non étayée".
 *
 * The shipped page now:
 *   - strips ONLY <mark> tags for DISPLAY on the counter card, tooltip,
 *     detail panel and adversarial sidebar snippet (raw bundle rows unchanged);
 *   - publishes counter_uncertainty on counter cards, tooltip and detail;
 *   - publishes counter_evidence_unevidenced_reason wherever a downgraded row
 *     is shown, so the v68 content rejection is auditable in the UI;
 *   - discloses (never silently truncates) the counter-card list beyond 20
 *     rows and the detail relation list beyond 8 rows.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs a deterministic synthetic bundle (markup, downgrade reason,
 * uncertainty, 23 counters for truncation, 10 relations for truncation, one
 * adversarial row) and, when given a real bundle, also checks that bundle's
 * own counter rows.  It makes no legal-usefulness, retrieval, frozen-bar or
 * serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const NON_COUNTER = new Set(["none", "cited", "supporting-candidate", "context", "unclassified"]);
function isCounterRow(d) {
  return !!d && !!d.counter_status && !NON_COUNTER.has(d.counter_status);
}
function stripMark(v) {
  return String(v == null ? "" : v).replace(/<\/?mark\b[^>]*>/gi, "");
}
function hasMark(v) {
  return /<\/?mark\b[^>]*>/i.test(String(v == null ? "" : v));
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

function syntheticBundle() {
  const rows = [];
  for (let i = 1; i <= 23; i++) {
    const id = "ce-" + i;
    const row = {
      decision_id: id, court: "BGER", language: "de",
      docket_number: "4A_" + i + "/2026", rank: i, score: 1 - i / 100,
      provenance: {}, cluster_id: 0, x: (i % 5) / 10, y: ((i * 3) % 7) / 10,
      counter_status: "candidate-limiting",
      counter_evidence: i === 1
        ? "<mark>Verjährung</mark> Unterbrechung der <mark>Mietzins</mark> Forderung"
        : (i === 2
          ? "<mark>pivot</mark> absent header text"
          : "Evidence <mark>clean</mark> body " + i),
      counter_evidence_verified: i !== 2,
      counter_uncertainty: i === 2 ? 0.85 : 0.2,
      counter_confidence: 0.9, counter_reason: "limiting",
      canonical_url: "https://example.com/" + id, citation: "",
      snippet: "Snippet <mark>alpha</mark> " + i,
    };
    if (i === 2) {
      row.counter_evidence_unevidenced = true;
      row.counter_evidence_unevidenced_reason = "pivot_absent";
    }
    rows.push(row);
  }
  for (let j = 1; j <= 10; j++) {
    rows.push({
      decision_id: "rt-" + j, court: "BGER", language: "fr",
      docket_number: "5A_" + j + "/2026", rank: 30 + j, score: 0.2,
      provenance: {}, cluster_id: 0, x: -0.2 - j / 100, y: 0.1 + j / 100,
      counter_status: "none", snippet: "target",
      canonical_url: "https://example.com/rt-" + j, citation: "",
    });
  }
  rows.push({
    decision_id: "ce-adv", court: "BGER", language: "it",
    docket_number: "6B_1/2026", rank: 33, score: 0.1,
    provenance: {}, cluster_id: 0, x: 0.9, y: -0.9, counter_status: "none",
    channels: ["adversarial.minority"],
    snippet: "Extrait <mark>minoritaire</mark> à auditer",
    canonical_url: "https://example.com/ce-adv", citation: "",
  });
  const relations = [];
  for (let j = 1; j <= 10; j++) {
    relations.push({ source: "ce-1", target: "rt-" + j, kind: "shared_citation", shared: ["BGE 1 II 1"] });
  }
  return {
    query: "counter evidence audit", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: rows,
    clusters: [{ cluster_id: 0, size: rows.length, label: "synthetic", member_ids: [] }],
    relations,
    provenance: {},
  };
}

function syntheticChecks(html) {
  const bundle = syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const detail = page.registry.get("detail");
  const tooltip = page.registry.get("tooltip");
  const counterList = page.registry.get("counterList");
  const adversarialList = page.registry.get("adversarialList");
  const decisions = bundle.decisions;
  const before = JSON.stringify(decisions);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const cardHtml = counterList.innerHTML || "";
  const advHtml = adversarialList.innerHTML || "";

  page.evaluate("showDetail('ce-1');");
  const evDetail = detail.innerHTML || "";
  page.evaluate(
    "showTooltipAt(PTS.find(p=>p.decision_id==='ce-1'),10,10);"
  );
  const evTip = tooltip.innerHTML || "";

  page.evaluate("showDetail('ce-2');");
  const unDetail = detail.innerHTML || "";
  page.evaluate(
    "showTooltipAt(PTS.find(p=>p.decision_id==='ce-2'),10,10);"
  );
  const unTip = tooltip.innerHTML || "";

  const states = {
    n_counters: decisions.filter(isCounterRow).length,
    card_has_head: cardHtml.indexOf("23 contre-autorités") !== -1,
    card_markup_free: noLiteralMark(cardHtml),
    card_has_evidence_word: cardHtml.indexOf("Verjährung") !== -1,
    card_has_reason: cardHtml.indexOf("pivot_absent") !== -1,
    card_has_uncertainty: cardHtml.indexOf("incertitude 0.2") !== -1
      && cardHtml.indexOf("incertitude 0.85") !== -1,
    card_truncation_disclosed: cardHtml.indexOf("3 autres contre-autorités") !== -1
      && cardHtml.indexOf("Contre-autorités") !== -1,
    card_cards_rendered: (cardHtml.match(/class="card counter"/g) || []).length,
    evidentiary_detail_markup_free: noLiteralMark(evDetail),
    evidentiary_detail_has_word: evDetail.indexOf("Verjährung") !== -1,
    evidentiary_detail_has_uncertainty: evDetail.indexOf("incertitude 0.2") !== -1,
    evidentiary_tip_markup_free: noLiteralMark(evTip),
    evidentiary_tip_has_word: evTip.indexOf("Verjährung") !== -1,
    evidence_clean_has_no_bare_mark_word: cardHtml.indexOf("mark&gt;") === -1,
    unevidenced_detail_has_reason: unDetail.indexOf("pivot_absent") !== -1,
    unevidenced_detail_has_uncertainty: unDetail.indexOf("0.85") !== -1,
    unevidenced_detail_markup_free: noLiteralMark(unDetail),
    unevidenced_tip_has_reason: unTip.indexOf("pivot_absent") !== -1,
    unevidenced_tip_has_uncertainty: unTip.indexOf("0.85") !== -1,
    unevidenced_tip_markup_free: noLiteralMark(unTip),
    adversarial_markup_free: noLiteralMark(advHtml) && advHtml.indexOf("minoritaire") !== -1,
    relations_shown: (evDetail.match(/data-rel-id="/g) || []).length,
    relation_truncation_disclosed: evDetail.indexOf("2 autres relations non affichées") !== -1,
    bundle_rows_identical: JSON.stringify(decisions) === before,
    geometry_identical: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === geometryBefore,
  };
  const invariants = {
    counter_card_markup_cleaned: states.card_markup_free && states.card_has_evidence_word
      && states.evidence_clean_has_no_bare_mark_word,
    counter_detail_markup_cleaned: states.evidentiary_detail_markup_free
      && states.evidentiary_detail_has_word,
    counter_tooltip_markup_cleaned: states.evidentiary_tip_markup_free
      && states.evidentiary_tip_has_word,
    adversarial_snippet_markup_cleaned: states.adversarial_markup_free,
    unevidenced_reason_disclosed: states.card_has_reason
      && states.unevidenced_detail_has_reason && states.unevidenced_tip_has_reason,
    uncertainty_disclosed_on_counter: states.card_has_uncertainty
      && states.evidentiary_detail_has_uncertainty
      && states.unevidenced_detail_has_uncertainty
      && states.unevidenced_tip_has_uncertainty,
    counter_list_truncation_disclosed: states.card_truncation_disclosed
      && states.card_cards_rendered === 20,
    relation_list_truncation_disclosed: states.relations_shown === 8
      && states.relation_truncation_disclosed,
    no_bundle_mutation: states.bundle_rows_identical && states.geometry_identical,
  };
  return { invariants, states };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const detail = page.registry.get("detail");
  const tooltip = page.registry.get("tooltip");
  const counterList = page.registry.get("counterList");
  const decisions = bundle.decisions || [];
  const counters = decisions.filter(isCounterRow);
  const cardHtml = counterList.innerHTML || "";
  const before = JSON.stringify(decisions);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const states = {
    n_counters: counters.length,
    n_markup_counters: counters.filter(
      (d) => hasMark(d.counter_evidence) || hasMark(d.snippet)
    ).length,
    n_reason_counters: counters.filter(
      (d) => d.counter_evidence_unevidenced === true && String(d.counter_evidence_unevidenced_reason || "").trim()
    ).length,
    n_uncertainty_counters: counters.filter(
      (d) => typeof d.counter_uncertainty === "number" && Number.isFinite(d.counter_uncertainty)
    ).length,
    card_markup_free: noLiteralMark(cardHtml),
    detail_markup_free: true,
    detail_evidence_present: true,
    reason_detail_disclosed: true,
    reason_card_disclosed: true,
    uncertainty_detail_disclosed: true,
    tooltip_markup_free: true,
    checked_ids: [],
    failures: [],
  };

  const firstN = counters.slice(0, 20).map((d) => String(d.decision_id));
  for (const d of counters) {
    const id = String(d.decision_id);
    states.checked_ids.push(id);
    page.evaluate("showDetail(" + JSON.stringify(id) + ");");
    const h = detail.innerHTML || "";
    if (!noLiteralMark(h)) {
      states.detail_markup_free = false;
      states.failures.push({ id, leg: "detail_markup" });
    }
    const sample = wordFrom(d.counter_evidence) || wordFrom(d.snippet);
    if (sample && h.toLowerCase().indexOf(sample.toLowerCase()) === -1) {
      states.detail_evidence_present = false;
      states.failures.push({ id, leg: "detail_evidence", sample });
    }
    const reason = d.counter_evidence_unevidenced === true
      ? String(d.counter_evidence_unevidenced_reason || "").trim() : "";
    if (reason) {
      if (h.indexOf(reason) === -1) {
        states.reason_detail_disclosed = false;
        states.failures.push({ id, leg: "reason_detail", reason });
      }
      if (firstN.indexOf(id) !== -1 && cardHtml.indexOf(reason) === -1) {
        states.reason_card_disclosed = false;
        states.failures.push({ id, leg: "reason_card", reason });
      }
    }
    const u = d.counter_uncertainty;
    if (typeof u === "number" && Number.isFinite(u) && h.indexOf("incertitude " + u) === -1) {
      states.uncertainty_detail_disclosed = false;
      states.failures.push({ id, leg: "uncertainty_detail", value: u });
    }
  }
  if (counters.length) {
    const first = counters[0];
    page.evaluate(
      "showTooltipAt(PTS.find(p=>p.decision_id===" + JSON.stringify(first.decision_id) + "),10,10);"
    );
    const th = tooltip.innerHTML || "";
    states.tooltip_markup_free = noLiteralMark(th);
    if (!states.tooltip_markup_free) states.failures.push({ id: first.decision_id, leg: "tooltip_markup" });
  }

  states.bundle_rows_identical = JSON.stringify(decisions) === before;
  states.geometry_identical = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  ) === geometryBefore;

  const invariants = {
    real_counter_card_markup_cleaned: states.card_markup_free,
    real_counter_detail_markup_cleaned: states.detail_markup_free,
    real_counter_evidence_present: states.detail_evidence_present,
    real_unevidenced_reason_disclosed: states.reason_detail_disclosed && states.reason_card_disclosed,
    real_counter_uncertainty_disclosed: states.uncertainty_detail_disclosed,
    real_tooltip_markup_free: states.tooltip_markup_free,
    real_no_bundle_mutation: states.bundle_rows_identical && states.geometry_identical,
  };
  if (!counters.length) {
    states.skipped = "bundle carries no counter-authority row";
  }
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "counter_evidence_display_probe/1",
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
  /* A positional .html path with no bundle is also accepted for the
   * discrimination controls (mutant page, synthetic bundle). */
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
