#!/usr/bin/env node
/* DOM-level probe for the disclosed-quote-clipping leg (FAST-MVP).
 *
 *   node product/quote_truncation_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * LexMachina's counter-authority and adversarial-discovery panels exist to show
 * a jurist a VERBATIM excerpt from a retrieved decision.  Before this delta the
 * shipped page hard-sliced five of those quote sites with no notice:
 *   - counter-list evidence at 260 chars;
 *   - adversarial-list snippet at 240 chars;
 *   - hover-tooltip evidence/snippet at 200 chars (and cluster label at 60);
 *   - detail-panel counter-surface evidence at 300 chars.
 * A cut quote can drop the proviso ("sauf", "toutefois", "sous réserve") that
 * changes the holding, so a silent slice is an audit-integrity defect, not a
 * cosmetic one.  The shipped page now clips every bounded quote through one pure
 * helper (clipQuote) and publishes the local total whenever it cut.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs a deterministic synthetic bundle that triggers every site and
 * its short-evidence negative control, and when given a real bundle it checks
 * that bundle's own rows.  It makes no legal-usefulness, retrieval, frozen-bar
 * or serve claim.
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
function countOf(haystack, needle) {
  if (!needle) return 0;
  let n = 0, i = 0;
  for (;;) {
    const k = haystack.indexOf(needle, i);
    if (k === -1) return n;
    n += 1;
    i = k + needle.length;
  }
}
/* Same escaping the page's esc() applies, so real-bundle checks compare the
 * rendered HTML text rather than the raw row string. */
function esc(v) {
  return String(v == null ? "" : v).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

const LONG_LABEL =
  "Groupe de jurisprudence très longue étiquette explicative " +
  "sur la résiliation du bail et les exceptions " +
  "ENDLABEL";
const COUNTER_LONG_EVIDENCE =
  "<mark>Verjährung</mark> " +
  "proviso ".repeat(45) +
  "SAUF-PROVISO-END";
const COUNTER_SHORT_EVIDENCE = "Preuve courte: sauf à respecter le délai.";
const ADV_LONG_SNIPPET =
  "<mark>Toutefois</mark> " + "discovery ".repeat(30) + "ADV-TAIL-END";
const ADV_SHORT_SNIPPET = "Découverte courte sans balise.";
const SURFACE_LONG_EVIDENCE =
  "Surface evidence " + "sous réserve ".repeat(30) + "SURF-TAIL-END";
const SURFACE_SHORT_EVIDENCE = "Surface courte.";

function mkDecision(id, i, extra) {
  return Object.assign(
    {
      decision_id: id,
      court: "BGER",
      language: "de",
      docket_number: "4A_" + i + "/2026",
      rank: i,
      score: 1 - i / 20,
      provenance: {},
      cluster_id: 0,
      x: (i - 1) / 10,
      y: -(i - 1) / 10,
      counter_status: "none",
      snippet: "snippet " + id,
      canonical_url: "https://example.com/" + id,
      citation: "",
    },
    extra || {}
  );
}

function syntheticBundle() {
  const decisions = [
    mkDecision("qt-counter-long", 1, {
      counter_status: "contrary",
      counter_evidence_verified: true,
      counter_uncertainty: 0.2,
      counter_evidence: COUNTER_LONG_EVIDENCE,
    }),
    mkDecision("qt-counter-short", 2, {
      counter_status: "contrary",
      counter_evidence_verified: true,
      counter_uncertainty: 0.3,
      counter_evidence: COUNTER_SHORT_EVIDENCE,
    }),
    mkDecision("qt-adv-long", 3, {
      channels: ["adversarial.contrary"],
      snippet: ADV_LONG_SNIPPET,
    }),
    mkDecision("qt-adv-short", 4, {
      channels: ["adversarial.older_line"],
      snippet: ADV_SHORT_SNIPPET,
    }),
    mkDecision("qt-surface-long", 5, {
      counter_surface_signal: {
        heuristic_status: "heuristic",
        intent: "limitative_marker",
        markers: ["sauf"],
        text_source: "regeste",
        evidence: SURFACE_LONG_EVIDENCE,
      },
    }),
    mkDecision("qt-surface-short", 6, {
      counter_surface_signal: {
        heuristic_status: "heuristic",
        intent: "limitative_marker",
        markers: ["toutefois"],
        text_source: "regeste",
        evidence: SURFACE_SHORT_EVIDENCE,
      },
    }),
  ];
  return {
    query: "quote truncation disclosure audit",
    query_variants: [],
    answer: { status: "pending", cited_decision_ids: [], statements: [] },
    decisions,
    clusters: [
      {
        cluster_id: 0,
        size: decisions.length,
        label: LONG_LABEL,
        member_ids: decisions.map((d) => d.decision_id),
      },
    ],
    relations: [],
    provenance: {},
  };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const registry = page.registry;
  const counterEl = registry.get("counterList");
  const advEl = registry.get("adversarialList");
  const clusterEl = registry.get("clusterList");
  const detail = registry.get("detail");
  const tooltip = registry.get("tooltip");

  const decisions = bundle.decisions;
  const beforeRows = JSON.stringify(decisions);
  const beforeClusters = JSON.stringify(bundle.clusters);
  const beforeRelations = JSON.stringify(bundle.relations);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const counterHtml = (counterEl && counterEl.innerHTML) || "";
  const advHtml = (advEl && advEl.innerHTML) || "";
  const clusterHtml = (clusterEl && clusterEl.innerHTML) || "";

  function tooltipFor(id) {
    page.evaluate(
      `(function(){const p=PTS.find(x=>x.decision_id===${JSON.stringify(id)});` +
        `if(!p)return;HOVER_ID=p.decision_id;HOVER_ANCHOR={x:p._px,y:p._py};paintTooltip();})()`
    );
    return (tooltip && tooltip.innerHTML) || "";
  }

  const tipCounterLong = tooltipFor("qt-counter-long");
  const tipCounterShort = tooltipFor("qt-counter-short");
  const tipAdvLong = tooltipFor("qt-adv-long");
  const tipAdvShort = tooltipFor("qt-adv-short");

  page.evaluate("showDetail('qt-surface-long');");
  const detailSurfaceLong = (detail && detail.innerHTML) || "";
  page.evaluate("showDetail('qt-surface-short');");
  const detailSurfaceShort = (detail && detail.innerHTML) || "";
  page.evaluate("showDetail('qt-counter-long');");
  const detailCounterLong = (detail && detail.innerHTML) || "";

  const counterLongTotal = stripMark(COUNTER_LONG_EVIDENCE).trim().length;
  const advLongTotal = stripMark(ADV_LONG_SNIPPET).trim().length;
  const surfaceLongTotal = String(SURFACE_LONG_EVIDENCE).trim().length;

  const longLabelPrefix = LONG_LABEL.slice(0, 60);

  const states = {
    counter_list_markup_free: noLiteralMark(counterHtml),
    counter_long_disclosure:
      counterHtml.indexOf("extrait limité à 260 caractères sur " + counterLongTotal) !== -1,
    counter_long_disclosure_count: countOf(
      counterHtml,
      "extrait limité à 260 caractères sur"
    ),
    counter_short_not_cut: counterHtml.indexOf(COUNTER_SHORT_EVIDENCE) !== -1,
    counter_long_prefix_shown:
      counterHtml.indexOf(stripMark(COUNTER_LONG_EVIDENCE).slice(0, 200)) !== -1,
    counter_long_tail_hidden_in_list: counterHtml.indexOf("SAUF-PROVISO-END") === -1,

    adversarial_list_markup_free: noLiteralMark(advHtml),
    adversarial_long_disclosure:
      advHtml.indexOf("extrait limité à 240 caractères sur " + advLongTotal) !== -1,
    adversarial_long_disclosure_count: countOf(
      advHtml,
      "extrait limité à 240 caractères sur"
    ),
    adversarial_short_not_cut: advHtml.indexOf(ADV_SHORT_SNIPPET) !== -1,
    adversarial_long_tail_hidden_in_list: advHtml.indexOf("ADV-TAIL-END") === -1,

    tooltip_counter_markup_free: noLiteralMark(tipCounterLong),
    tooltip_counter_disclosure:
      tipCounterLong.indexOf("Élément contraire") !== -1 &&
      tipCounterLong.indexOf("extrait limité à 200 caractères sur " + counterLongTotal) !== -1,
    tooltip_counter_short_not_cut:
      tipCounterShort.indexOf(COUNTER_SHORT_EVIDENCE) !== -1 &&
      tipCounterShort.indexOf("extrait limité à 200 caractères sur") === -1,
    tooltip_snippet_markup_free: noLiteralMark(tipAdvLong),
    tooltip_snippet_disclosure:
      tipAdvLong.indexOf("extrait limité à 200 caractères sur " + advLongTotal) !== -1,
    tooltip_snippet_short_not_cut:
      tipAdvShort.indexOf(ADV_SHORT_SNIPPET) !== -1 &&
      tipAdvShort.indexOf("extrait limité à 200 caractères sur") === -1,

    tooltip_label_ellipsis:
      tipCounterLong.indexOf(longLabelPrefix + "…") !== -1 &&
      tipCounterLong.indexOf("ENDLABEL") === -1,
    cluster_list_full_label: clusterHtml.indexOf(LONG_LABEL) !== -1,

    detail_surface_markup_free: noLiteralMark(detailSurfaceLong),
    detail_surface_disclosure:
      detailSurfaceLong.indexOf(
        "extrait limité à 300 caractères sur " + surfaceLongTotal
      ) !== -1,
    detail_surface_tail_hidden: detailSurfaceLong.indexOf("SURF-TAIL-END") === -1,
    detail_surface_short_not_cut:
      detailSurfaceShort.indexOf(SURFACE_SHORT_EVIDENCE) !== -1 &&
      detailSurfaceShort.indexOf("extrait limité à 300 caractères sur") === -1,
    detail_counter_evidence_full:
      detailCounterLong.indexOf("SAUF-PROVISO-END") !== -1 &&
      noLiteralMark(detailCounterLong),
    detail_counter_full_no_bound_note:
      detailCounterLong.indexOf("extrait limité à 260 caractères sur") === -1,

    bundle_rows_identical: JSON.stringify(decisions) === beforeRows,
    bundle_clusters_identical: JSON.stringify(bundle.clusters) === beforeClusters,
    bundle_relations_identical: JSON.stringify(bundle.relations) === beforeRelations,
    geometry_identical:
      JSON.stringify(
        decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
      ) === geometryBefore,
  };

  const invariants = {
    counter_list_markup_cleaned: states.counter_list_markup_free,
    counter_evidence_truncation_disclosed:
      states.counter_long_disclosure && states.counter_long_disclosure_count === 1,
    counter_evidence_short_not_falsely_cut:
      states.counter_short_not_cut && states.counter_long_prefix_shown &&
      states.counter_long_tail_hidden_in_list,
    adversarial_list_markup_cleaned: states.adversarial_list_markup_free,
    adversarial_snippet_truncation_disclosed:
      states.adversarial_long_disclosure &&
      states.adversarial_long_disclosure_count === 1,
    adversarial_snippet_short_not_falsely_cut:
      states.adversarial_short_not_cut &&
      states.adversarial_long_tail_hidden_in_list,
    tooltip_counter_truncation_disclosed:
      states.tooltip_counter_markup_free &&
      states.tooltip_counter_disclosure &&
      states.tooltip_counter_short_not_cut,
    tooltip_snippet_truncation_disclosed:
      states.tooltip_snippet_markup_free &&
      states.tooltip_snippet_disclosure &&
      states.tooltip_snippet_short_not_cut,
    tooltip_cluster_label_ellipsis: states.tooltip_label_ellipsis,
    cluster_list_keeps_full_label: states.cluster_list_full_label,
    detail_surface_truncation_disclosed:
      states.detail_surface_markup_free &&
      states.detail_surface_disclosure &&
      states.detail_surface_tail_hidden &&
      states.detail_surface_short_not_cut,
    detail_counter_evidence_not_bounded:
      states.detail_counter_evidence_full &&
      states.detail_counter_full_no_bound_note,
    no_bundle_mutation:
      states.bundle_rows_identical &&
      states.bundle_clusters_identical &&
      states.bundle_relations_identical &&
      states.geometry_identical,
  };

  const report = {
    probe: "quote_truncation_probe/1",
    invariants: invariants,
    states: { synthetic: states },
    n_decisions: decisions.length,
    n_clusters: bundle.clusters.length,
  };

  if (options.bundle) {
    const real = realChecks(options.bundle, html);
    Object.assign(report.invariants, real.invariants);
    report.states.real = real.states;
    report.bundle = options.bundle_path || null;
    report.n_decisions = (options.bundle.decisions || []).length;
    report.n_clusters = (options.bundle.clusters || []).length;
  }

  report.failed_invariants = Object.keys(report.invariants).filter(
    (k) => report.invariants[k] !== true
  );
  return report;
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const registry = page.registry;
  const counterEl = registry.get("counterList");
  const advEl = registry.get("adversarialList");
  const clusterEl = registry.get("clusterList");
  const detail = registry.get("detail");

  const decisions = bundle.decisions || [];
  const beforeRows = JSON.stringify(decisions);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const isCounter = (d) =>
    d.counter_status &&
    !["none", "cited", "supporting-candidate", "context", "unclassified"].includes(
      d.counter_status
    );
  const counterShown = decisions.filter(isCounter).slice(0, 20);
  const advShown = decisions
    .filter((d) => (d.channels || []).some((c) => String(c).startsWith("adversarial.")))
    .slice(0, 200);

  const counterHtml = (counterEl && counterEl.innerHTML) || "";
  const advHtml = (advEl && advEl.innerHTML) || "";
  const clusterHtml = (clusterEl && clusterEl.innerHTML) || "";

  const states = {
    n_counters_shown: counterShown.length,
    n_adversarial_shown: advShown.length,
    counter_list_markup_free: noLiteralMark(counterHtml),
    adversarial_list_markup_free: noLiteralMark(advHtml),
    counters_over_bound_disclosed: 0,
    counters_over_bound_total: 0,
    adversarial_over_bound_disclosed: 0,
    adversarial_over_bound_total: 0,
    surface_over_bound_disclosed: 0,
    surface_over_bound_total: 0,
    surface_short_not_cut: 0,
    cluster_labels_complete: 0,
    long_cluster_labels: 0,
    failures: [],
  };

  for (const d of counterShown) {
    /* Mirror the page exactly: counterEvidenceDisplay() = displayText(raw).trim()
     * where displayText strips ONLY <mark> tags. */
    const cleaned = stripMark(d.counter_evidence || "").trim();
    if (!cleaned) continue;
    if (cleaned.length > 260) {
      states.counters_over_bound_total += 1;
      const note = "extrait limité à 260 caractères sur " + cleaned.length;
      if (counterHtml.indexOf(note) !== -1) states.counters_over_bound_disclosed += 1;
      else states.failures.push({ leg: "counter_bound", id: d.decision_id });
    } else if (counterHtml.indexOf(esc(cleaned)) === -1) {
      states.failures.push({ leg: "counter_short_missing", id: d.decision_id });
    }
  }

  for (const d of advShown) {
    /* Page: clipQuote(displayText(d.snippet || ""), 240) — no trim. */
    const cleaned = stripMark(d.snippet || "");
    if (cleaned.length > 240) {
      states.adversarial_over_bound_total += 1;
      const note = "extrait limité à 240 caractères sur " + cleaned.length;
      if (advHtml.indexOf(note) !== -1) states.adversarial_over_bound_disclosed += 1;
      else states.failures.push({ leg: "adversarial_bound", id: d.decision_id });
    }
  }

  const surfaceRows = decisions.filter(
    (d) => (d.counter_surface_signal || {}).heuristic_status && !isCounter(d)
  );
  for (const d of surfaceRows) {
    /* Page: clipQuote(String((d.counter_surface_signal||{}).evidence||""), 300)
     * — raw string, no trim, no markup strip. */
    const ev = String((d.counter_surface_signal || {}).evidence || "");
    if (!ev) continue;
    page.evaluate("showDetail(" + JSON.stringify(d.decision_id) + ");");
    const h = (detail && detail.innerHTML) || "";
    if (ev.length > 300) {
      states.surface_over_bound_total += 1;
      const note = "extrait limité à 300 caractères sur " + ev.length;
      if (h.indexOf(note) !== -1) states.surface_over_bound_disclosed += 1;
      else states.failures.push({ leg: "surface_bound", id: d.decision_id });
      if (h.indexOf(esc(ev.slice(0, 120))) === -1) {
        states.failures.push({ leg: "surface_prefix", id: d.decision_id });
      }
    } else {
      states.surface_short_not_cut += 1;
      if (h.indexOf(esc(ev)) === -1) {
        states.failures.push({ leg: "surface_short", id: d.decision_id });
      }
    }
  }

  for (const c of bundle.clusters || []) {
    const lbl = String(c.label || "");
    if (!lbl) continue;
    if (lbl.length > 60) states.long_cluster_labels += 1;
    if (clusterHtml.indexOf(esc(lbl)) !== -1) states.cluster_labels_complete += 1;
    else states.failures.push({ leg: "cluster_label", cluster_id: c.cluster_id });
  }

  const geometryIdentical =
    JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === geometryBefore;

  const invariants = {
    real_counter_list_markup_free: states.counter_list_markup_free,
    real_adversarial_list_markup_free: states.adversarial_list_markup_free,
    real_counter_bounds_disclosed:
      states.counters_over_bound_disclosed === states.counters_over_bound_total,
    real_adversarial_bounds_disclosed:
      states.adversarial_over_bound_disclosed ===
      states.adversarial_over_bound_total,
    real_surface_bounds_disclosed:
      states.surface_over_bound_disclosed === states.surface_over_bound_total,
    real_surface_short_not_cut: states.failures.every((f) => f.leg !== "surface_short"),
    real_cluster_labels_complete:
      states.cluster_labels_complete === (bundle.clusters || []).filter((c) =>
        String(c.label || "")
      ).length,
    real_no_bundle_mutation: JSON.stringify(decisions) === beforeRows && geometryIdentical,
    real_no_failures: states.failures.length === 0,
  };
  return { invariants, states };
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
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(path.resolve(outPath), text + "\n", "utf8");
  }
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure, syntheticBundle };
