#!/usr/bin/env node
/* DOM-level probe for the answer ↔ counter-authority audit linkage and the
 * one-click reset (FAST-MVP, QUERY_MAP_MVP §8/§9).
 *
 *   node product/answer_audit_linkage_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * §8 requires the sourced answer to "mention material counter-authorities /
 * exceptions surfaced by the adversarial pass" and to "provide links /
 * identifiers".  The prose is model-written and often never spells out a
 * decision id, so before this leg the answer panel showed only the SUPPORTING
 * sources: the half of the product that searches for contrary authority was
 * one sidebar scroll away from the answer it audits, and nothing on the answer
 * itself said whether the prose had engaged with a counter row at all.
 *
 * §9 requires "reset / fit view".  The shipped toolbar had fit but no reset:
 * a jurist who narrowed the map to "0 / 150 décisions visibles" had to unwind
 * each filter, the cluster focus and the selection by hand, and a map stuck
 * narrow reads as a broken result set.
 *
 * The shipped page now:
 *   - lists every qualified counter row in the ANSWER panel, one click from the
 *     decision panel, each marked "mentionnée / non mentionnée dans la réponse"
 *     against THIS answer's prose (a fact about the answer, never a quality
 *     claim about the authority), with the unevidenced state and the v68
 *     downgrade reason carried through;
 *   - discloses counter rows beyond ANSWER_COUNTER_MAX instead of dropping
 *     them, and counts adversarial-only discoveries beside the qualified rows;
 *   - claims no counter section at all when the bundle has no counter row;
 *   - ships a wired #resetView control that returns every filter, the cluster
 *     focus, the selection and the view to the full bundle.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.  It
 * always runs a deterministic synthetic bundle (12 counters > the cap, one
 * named in the prose, one unevidenced with a v68 reason, one adversarial-only
 * row, a no-counter bundle) and, when given a real bundle, checks that
 * bundle's own rows.  It makes no legal-usefulness, retrieval, frozen-bar or
 * serve claim, and it never mutates the bundle it is given.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const NON_COUNTER = new Set(["none", "cited", "supporting-candidate", "context", "unclassified"]);
function isCounterRow(d) {
  return !!d && !!d.counter_status && !NON_COUNTER.has(d.counter_status);
}
function hasAdversarial(d) {
  return Array.isArray(d && d.channels)
    && d.channels.some((c) => typeof c === "string" && c.indexOf("adversarial.") === 0);
}

function syntheticBundle() {
  const rows = [];
  for (let i = 1; i <= 12; i++) {
    const row = {
      decision_id: "acl-" + i, court: "BGER", language: "de",
      docket_number: "4A_" + i + "/2026", rank: i, score: 1 - i / 100,
      provenance: {}, cluster_id: 0, x: (i % 5) / 10, y: ((i * 3) % 7) / 10,
      counter_status: i === 2 ? "candidate-contrary" : "candidate-limiting",
      counter_evidence: i === 2 ? "" : "Beleg " + i,
      counter_evidence_verified: i !== 2,
      counter_uncertainty: i === 2 ? 0.95 : 0.2,
      canonical_url: "https://example.com/acl-" + i, citation: "",
      snippet: "Snippet " + i,
    };
    if (i === 2) {
      row.counter_evidence_unevidenced = true;
      row.counter_evidence_unevidenced_reason = "pivot_absent";
    }
    rows.push(row);
  }
  rows.push({
    decision_id: "acl-plain", court: "BGER", language: "fr",
    docket_number: "5A_1/2026", rank: 20, score: 0.5,
    provenance: {}, cluster_id: 0, x: -0.4, y: -0.4,
    counter_status: "none", snippet: "plain",
    canonical_url: "https://example.com/acl-plain", citation: "",
  });
  rows.push({
    decision_id: "acl-adv", court: "BGER", language: "it",
    docket_number: "6B_1/2026", rank: 21, score: 0.4,
    provenance: {}, cluster_id: 0, x: -0.5, y: -0.5,
    counter_status: "none", channels: ["adversarial.minority"],
    snippet: "minoranza",
    canonical_url: "https://example.com/acl-adv", citation: "",
  });
  return {
    query: "answer audit linkage", query_variants: [],
    answer: {
      status: "ready", method: "synthetic", model: "none",
      prose: "La réponse s'appuie sur acl-1; aucune autre décision n'est nommée.",
      cited_decision_ids: ["acl-1"],
    },
    decisions: rows,
    clusters: [{ cluster_id: 0, size: rows.length, label: "linkage", member_ids: [] }],
    relations: [],
    provenance: {},
  };
}

function noCounterBundle() {
  return {
    query: "no counter", query_variants: [],
    answer: { status: "ready", prose: "Réponse sans contre-autorité.", cited_decision_ids: [] },
    decisions: [{
      decision_id: "nc-1", court: "BGER", language: "de", rank: 1, score: 1,
      provenance: {}, cluster_id: 0, x: 0, y: 0, counter_status: "none",
      snippet: "s", canonical_url: "https://example.com/nc-1", citation: "",
    }],
    clusters: [{ cluster_id: 0, size: 1, label: "nc", member_ids: [] }],
    relations: [],
    provenance: {},
  };
}

/* The answer-counter row for one id, sliced up to the next row: the mention
 * pills are checked INSIDE that slice so "non mentionnée dans la réponse" can
 * never satisfy an assertion written for "mentionnée dans la réponse". */
function rowSlice(html, id) {
  const at = String(html).indexOf('data-answer-counter="' + id + '"');
  if (at === -1) return "";
  const nxt = String(html).indexOf('data-answer-counter="', at + 10);
  return String(html).slice(at, nxt === -1 ? String(html).length : nxt);
}

function geometrySnapshot(bundle) {
  return JSON.stringify([
    bundle.decisions,
    bundle.clusters,
    bundle.relations || [],
  ]);
}

/* Narrow the map to nothing, focus a cluster, open a decision, then drive the
 * SHIPPED reset through its own wired onclick — never a copy of the logic. */
function exerciseReset(page, expectedCount) {
  const out = { failures: [] };
  page.registry.get("filter").value = "zzz-no-match";
  page.registry.get("counterFilter").value = "counter";
  page.registry.get("langFilter").value = "fr";
  page.evaluate("focusCluster(0); showDetail(" +
    JSON.stringify(page.evaluate("BUNDLE.decisions[0].decision_id")) + "); draw();");
  out.narrowed_pts = page.evaluate("(function(){ draw(); return PTS.length; })()");
  if (out.narrowed_pts !== 0) out.failures.push({ leg: "narrowed", got: out.narrowed_pts });

  out.wired = page.evaluate(
    "typeof document.getElementById('resetView').onclick === 'function'");
  if (!out.wired) {
    /* The control is not wired: nothing to drive, and the missing behaviour is
     * already a failure.  Never call an undefined handler (it would throw
     * inside the page context and lose the whole report). */
    out.failures.push({ leg: "reset_not_wired" });
    return out;
  }
  page.evaluate("document.getElementById('resetView').onclick();");

  out.filter_values = page.evaluate("JSON.stringify(["
    + "document.getElementById('filter').value,"
    + "document.getElementById('counterFilter').value,"
    + "document.getElementById('langFilter').value])");
  if (out.filter_values !== '["","all","all"]') {
    out.failures.push({ leg: "filters_not_neutral", got: out.filter_values });
  }
  const after = JSON.parse(page.evaluate("JSON.stringify({"
    + "focus:FOCUS_CLUSTER,sel:SELECTED_ID,pts:PTS.length,"
    + "detail:document.getElementById('detail').style.display||'',"
    + "count:String(document.getElementById('resultCount').textContent||'')})"));
  out.after = after;
  if (after.focus !== null) out.failures.push({ leg: "focus_not_cleared" });
  if (after.sel !== null) out.failures.push({ leg: "selection_not_cleared" });
  if (after.pts !== expectedCount) {
    out.failures.push({ leg: "points_not_restored", got: after.pts, want: expectedCount });
  }
  if (after.count !== expectedCount + " / " + expectedCount + " décisions visibles") {
    out.failures.push({ leg: "count_not_full", got: after.count });
  }
  if (after.detail !== "none") out.failures.push({ leg: "panel_not_closed" });
  return out;
}

function syntheticChecks(html) {
  const bundle = syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  const before = geometrySnapshot(bundle);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const meta = () => page.registry.get("answerMeta").innerHTML || "";
  const states = {
    failures: [],
    n_counters: bundle.decisions.filter(isCounterRow).length,
    n_adversarial_only: bundle.decisions.filter(
      (d) => hasAdversarial(d) && !isCounterRow(d)).length,
  };
  const invariants = {};

  const m = meta();
  states.row_present = m.indexOf('id="answerCounters"') !== -1;
  invariants.answer_counter_row_present = states.row_present;
  if (!states.row_present) states.failures.push({ leg: "row_absent" });

  states.listed = (m.match(/data-answer-counter="/g) || []).length;
  states.handlers = (m.match(/openCounterFromAnswer\(this\.dataset\.answerCounter\)/g) || []).length;
  invariants.answer_counter_links_clickable =
    states.listed === 10 && states.handlers === states.listed;
  if (!invariants.answer_counter_links_clickable) {
    states.failures.push({ leg: "links", listed: states.listed, handlers: states.handlers });
  }

  states.hidden_disclosed = m.indexOf("2 autres contre-autorités non listées ici") !== -1;
  invariants.answer_counter_truncation_disclosed = states.hidden_disclosed;
  if (!states.hidden_disclosed) states.failures.push({ leg: "truncation_silent" });

  const c1 = rowSlice(m, "acl-1");
  const c2 = rowSlice(m, "acl-2");
  states.mentioned_marked = c1.indexOf('pill gold">mentionnée dans la réponse') !== -1;
  states.unmentioned_marked = c2.indexOf('pill disc">non mentionnée dans la réponse') !== -1;
  invariants.mention_markers_honest = states.mentioned_marked && states.unmentioned_marked;
  if (!invariants.mention_markers_honest) states.failures.push({ leg: "mention_markers" });

  states.unevidenced_published =
    c2.indexOf("non étayée") !== -1 && c2.indexOf("raison pivot_absent") !== -1;
  invariants.unevidenced_state_and_reason_published = states.unevidenced_published;
  if (!states.unevidenced_published) states.failures.push({ leg: "unevidenced" });

  states.adv_only_counted = m.indexOf("1 découverte de la passe non qualifiée") !== -1;
  invariants.adversarial_only_count_disclosed = states.adv_only_counted;
  if (!states.adv_only_counted) states.failures.push({ leg: "adv_only" });

  page.evaluate("renderBundle(" + JSON.stringify(noCounterBundle()) + ");");
  states.no_counter_claims_nothing =
    meta().indexOf('id="answerCounters"') === -1;
  invariants.no_counter_bundle_claims_no_section = states.no_counter_claims_nothing;
  if (!states.no_counter_claims_nothing) states.failures.push({ leg: "empty_claim" });

  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("openCounterFromAnswer('acl-1');");
  const detail = page.registry.get("detail").innerHTML || "";
  const statusHtml = page.registry.get("status").innerHTML || "";
  states.link_opens_detail =
    detail.indexOf("acl-1") !== -1 && detail.indexOf("Ouvrir la source") !== -1;
  states.link_status_names_route =
    statusHtml.indexOf("Contre-autorité ouverte depuis la réponse") !== -1;
  invariants.counter_link_opens_decision_panel =
    states.link_opens_detail && states.link_status_names_route;
  if (!invariants.counter_link_opens_decision_panel) states.failures.push({ leg: "link_open" });

  states.reset = exerciseReset(page, bundle.decisions.length);
  invariants.reset_returns_full_unfiltered_bundle = states.reset.failures.length === 0;
  if (states.reset.failures.length) {
    states.failures.push({ leg: "reset", detail: states.reset.failures });
  }

  states.bundle_rows_identical = geometrySnapshot(bundle) === before;
  invariants.no_bundle_mutation = states.bundle_rows_identical;
  if (!states.bundle_rows_identical) states.failures.push({ leg: "mutation" });

  states.listed_ids = bundle.decisions.filter(isCounterRow)
    .slice(0, 10).map((d) => String(d.decision_id));
  return { invariants, states };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  const before = geometrySnapshot(bundle);
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const counters = (bundle.decisions || []).filter(isCounterRow);
  const cap = Number(page.evaluate("ANSWER_COUNTER_MAX")) || 10;
  const prose = String((bundle.answer && bundle.answer.prose) || "");
  const meta = page.registry.get("answerMeta").innerHTML || "";
  const states = {
    failures: [],
    n_counters: counters.length,
    cap,
    prose_chars: prose.length,
    skipped: null,
  };
  const invariants = {};

  const present = meta.indexOf('id="answerCounters"') !== -1;
  states.row_present = present;
  invariants.real_row_present_iff_counters =
    present === (counters.length > 0);
  if (!invariants.real_row_present_iff_counters) {
    states.failures.push({ leg: "row_presence", counters: counters.length, present });
  }

  const listed = (meta.match(/data-answer-counter="/g) || []).length;
  const wantListed = Math.min(counters.length, cap);
  states.listed = listed;
  states.hidden = Math.max(0, counters.length - cap);
  invariants.real_every_listed_row_reachable =
    !counters.length || listed === wantListed;
  if (!invariants.real_every_listed_row_reachable) {
    states.failures.push({ leg: "listed", got: listed, want: wantListed });
  }
  const missing = counters.slice(0, cap).filter(
    (d) => meta.indexOf('data-answer-counter="' + d.decision_id + '"') === -1)
    .map((d) => d.decision_id);
  states.missing_ids = missing;
  invariants.real_no_silent_omission =
    missing.length === 0 &&
    (states.hidden === 0 ||
      meta.indexOf(states.hidden + " autres contre-autorités non listées ici") !== -1);
  if (!invariants.real_no_silent_omission) {
    states.failures.push({ leg: "omission", missing, hidden: states.hidden });
  }

  /* Mention markers must follow THIS answer's prose, row by row. */
  let markerOk = true;
  const markerStates = [];
  for (const d of counters.slice(0, cap)) {
    const row = rowSlice(meta, String(d.decision_id));
    const inProse = prose.indexOf(String(d.decision_id)) !== -1;
    const gold = row.indexOf('pill gold">mentionnée dans la réponse') !== -1;
    const disc = row.indexOf('pill disc">non mentionnée dans la réponse') !== -1;
    markerStates.push({ id: d.decision_id, in_prose: inProse, gold, disc });
    if (prose.trim()) {
      if (inProse ? !gold : !disc) markerOk = false;
    } else if (gold || disc) {
      markerOk = false; /* no prose yet: no mention claim at all */
    }
  }
  states.markers = markerStates;
  invariants.real_mention_markers_match_prose = markerOk;
  if (!markerOk) states.failures.push({ leg: "markers" });

  states.reset = exerciseReset(page, (bundle.decisions || []).length);
  invariants.real_reset_returns_full_bundle = states.reset.failures.length === 0;
  if (states.reset.failures.length) {
    states.failures.push({ leg: "reset", detail: states.reset.failures });
  }

  states.bundle_rows_identical = geometrySnapshot(bundle) === before;
  invariants.real_no_bundle_mutation = states.bundle_rows_identical;
  if (!states.bundle_rows_identical) states.failures.push({ leg: "mutation" });

  if (!counters.length) states.skipped = "bundle carries no counter-authority row";
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "answer_audit_linkage_probe/1",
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
module.exports = { measure, syntheticBundle, noCounterBundle, rowSlice };
