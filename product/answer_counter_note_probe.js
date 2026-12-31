#!/usr/bin/env node
/* DOM-level probe for the answer-panel counter-authority mention (FAST-MVP).
 *
 *   node product/answer_counter_note_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §8 requires the sourced AI answer to "mention material
 * counter-authorities / exceptions surfaced by the adversarial pass".  The
 * sidebar carries the counter and discovery panels, but the ANSWER panel
 * itself never mentioned them: a jurist reading the answer could not tell
 * whether the independent pass had found anything against it without leaving
 * the answer.
 *
 * The shipped page now appends an answer note derived ONLY from rows the
 * bundle already carries, reusing the sidebar's own predicates:
 *   - an evidenced counter is stated "qualifiée et étayée";
 *   - a downgraded/unevidenced counter is stated "non étayée · conservée pour
 *     visibilité" (never as a confident counter);
 *   - an independent-pass discovery is stated "aucune qualification établie ·
 *     découverte seule" (never as a counter-authority);
 *   - the heuristic counter-surface is reported as a COUNT ONLY;
 *   - a bundle with none of the three says so explicitly.
 * Each listed row is one click into the same decision panel a map click
 * opens.  Display-only: bundle rows and geometry are never mutated.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs a deterministic synthetic bundle (evidenced, unevidenced,
 * two discoveries, one surface-only, one cited, three plain rows) and a
 * zero-state bundle, and, when given a real bundle, checks that bundle's own
 * counter/discovery/surface rows.  It makes no legal-usefulness, retrieval,
 * frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const NON_COUNTER = new Set(["none", "cited", "supporting-candidate", "context", "unclassified"]);
function isCounterRow(d) {
  return !!d && !!d.counter_status && !NON_COUNTER.has(d.counter_status);
}
function isEvidenced(d) {
  return isCounterRow(d) && !!String(d.counter_evidence || "").trim()
    && d.counter_evidence_verified === true;
}
function isDiscovery(d) {
  return Array.isArray(d.channels) && d.channels.some(
    (c) => typeof c === "string" && c.indexOf("adversarial.") === 0);
}
function isSurfaceOnly(d) {
  return !!(d.counter_surface_signal && d.counter_surface_signal.heuristic_status)
    && !isCounterRow(d);
}
function noLiteralMark(html) {
  return html.indexOf("&lt;mark") === -1 && html.indexOf("<mark") === -1;
}
/* The row segment for one note row: from its data-note-id to the next one. */
function noteRowSegment(html, id) {
  const open = html.indexOf('data-note-id="' + id + '"');
  if (open === -1) return null;
  const next = html.indexOf('data-note-id="', open + 1);
  return html.slice(open, next === -1 ? html.length : next);
}

function syntheticBundle() {
  const rows = [
    { decision_id: "ce-ev", court: "BGER", language: "de", docket_number: "4A_1/2026",
      rank: 1, score: 1.0, provenance: {}, cluster_id: 0, x: 0, y: 0,
      counter_status: "candidate-limiting",
      counter_evidence: "<mark>Verjährung</mark> Unterbrechung der Forderung",
      counter_evidence_verified: true, counter_uncertainty: 0.2,
      counter_confidence: 0.9, counter_reason: "limiting",
      canonical_url: "https://example.com/ce-ev", citation: "", snippet: "s" },
    { decision_id: "ce-un", court: "BGER", language: "de", docket_number: "4A_2/2026",
      rank: 2, score: 0.9, provenance: {}, cluster_id: 0, x: 0.1, y: 0.1,
      counter_status: "candidate-limiting",
      counter_evidence: "<mark>pivot</mark> absent header", counter_evidence_verified: false,
      counter_evidence_unevidenced: true,
      counter_evidence_unevidenced_reason: "pivot_absent",
      counter_uncertainty: 0.85, canonical_url: "https://example.com/ce-un",
      citation: "", snippet: "s" },
    { decision_id: "adv-1", court: "BGER", language: "fr", docket_number: "5A_1/2026",
      rank: 3, score: 0.8, provenance: {}, cluster_id: 0, x: 0.2, y: 0.2,
      counter_status: "none", channels: ["adversarial.contrary"],
      canonical_url: "https://example.com/adv-1", citation: "",
      snippet: "Extrait <mark>contraire</mark> à auditer" },
    { decision_id: "adv-2", court: "BGER", language: "it", docket_number: "6B_1/2026",
      rank: 4, score: 0.7, provenance: {}, cluster_id: 0, x: 0.3, y: 0.3,
      counter_status: "none", channels: ["adversarial.minority"],
      canonical_url: "https://example.com/adv-2", citation: "", snippet: "s" },
    { decision_id: "surf-1", court: "BGER", language: "de", docket_number: "4A_3/2026",
      rank: 5, score: 0.6, provenance: {}, cluster_id: 0, x: 0.4, y: 0.4,
      counter_status: "none",
      counter_surface_signal: { heuristic_status: "limitation_marker" },
      canonical_url: "https://example.com/surf-1", citation: "", snippet: "s" },
    { decision_id: "cited-1", court: "BGER", language: "de", docket_number: "4A_4/2026",
      rank: 6, score: 0.5, provenance: {}, cluster_id: 0, x: 0.5, y: 0.5,
      counter_status: "cited", canonical_url: "https://example.com/cited-1",
      citation: "", snippet: "s" },
    { decision_id: "plain-1", court: "BGER", language: "de", docket_number: "4A_5/2026",
      rank: 7, score: 0.4, provenance: {}, cluster_id: 0, x: 0.6, y: 0.6,
      counter_status: "none", canonical_url: "https://example.com/plain-1",
      citation: "", snippet: "s" },
    { decision_id: "plain-2", court: "BGE", language: "fr", docket_number: "5A_2/2026",
      rank: 8, score: 0.3, provenance: {}, cluster_id: 0, x: 0.7, y: 0.7,
      counter_status: "none", canonical_url: "https://example.com/plain-2",
      citation: "", snippet: "s" },
    { decision_id: "plain-3", court: "BGE", language: "it", docket_number: "6B_2/2026",
      rank: 9, score: 0.2, provenance: {}, cluster_id: 0, x: 0.8, y: 0.8,
      counter_status: "none", canonical_url: "https://example.com/plain-3",
      citation: "", snippet: "s" },
  ];
  return {
    query: "answer counter note", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: ["plain-1"] },
    decisions: rows,
    clusters: [{ cluster_id: 0, size: rows.length, label: "synthetic", member_ids: [] }],
    relations: [],
    provenance: {},
  };
}

function zeroBundle() {
  const rows = [];
  for (let i = 1; i <= 3; i++) {
    rows.push({
      decision_id: "z-" + i, court: "BGER", language: "de",
      docket_number: "4A_z" + i + "/2026", rank: i, score: 0.5,
      provenance: {}, cluster_id: 0, x: i / 10, y: -i / 10,
      counter_status: "none", canonical_url: "https://example.com/z-" + i,
      citation: "", snippet: "s",
    });
  }
  return {
    query: "zero state", query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: rows,
    clusters: [{ cluster_id: 0, size: rows.length, label: "zero", member_ids: [] }],
    relations: [],
    provenance: {},
  };
}

function syntheticChecks(html) {
  const bundle = syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const answerMeta = page.registry.get("answerMeta");
  const detail = page.registry.get("detail");
  const decisions = bundle.decisions;
  const before = JSON.stringify(decisions);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const note = answerMeta.innerHTML || "";
  const segEv = noteRowSegment(note, "ce-ev");
  const segUn = noteRowSegment(note, "ce-un");
  const segAdv1 = noteRowSegment(note, "adv-1");
  const segAdv2 = noteRowSegment(note, "adv-2");
  const segSurf = noteRowSegment(note, "surf-1");

  /* Click path: the shim cannot execute inline onclick attributes, so the
   * probe drives the SAME named handler the markup wires up. */
  page.evaluate("openAnswerNote('ce-un');");
  const openedDetail = detail.innerHTML || "";

  const states = {
    n_counters: decisions.filter(isCounterRow).length,
    n_evidenced: decisions.filter(isEvidenced).length,
    n_unevidenced: decisions.filter(isCounterRow).length - decisions.filter(isEvidenced).length,
    n_discoveries: decisions.filter(isDiscovery).length,
    n_surfaces: decisions.filter(isSurfaceOnly).length,
    note_present: note.indexOf('id="answerCounterNote"') !== -1,
    header_has_counter_count: note.indexOf("2 contre-autorités (1 étayée, 1 non étayée)") !== -1,
    header_has_discovery_count: note.indexOf("2 découvertes sans qualification") !== -1,
    header_has_surface_count: note.indexOf("1 surface contraire (heuristique, jamais une qualification)") !== -1,
    header_states_independence: note.indexOf("Qualification portée par la passe indépendante seule") !== -1,
    row_evidenced_state: !!segEv && segEv.indexOf("qualifiée et étayée") !== -1,
    row_unevidenced_state: !!segUn && segUn.indexOf("non étayée · conservée pour visibilité") !== -1,
    row_unevidenced_reason: !!segUn && segUn.indexOf("ce-un") !== -1,
    row_discovery_state: !!segAdv1 && segAdv1.indexOf("découverte seule") !== -1
      && !!segAdv2 && segAdv2.indexOf("découverte seule") !== -1,
    /* Honesty: a discovery or a heuristic surface is NEVER called qualified. */
    discovery_never_qualified: !!segAdv1 && segAdv1.indexOf("qualifiée et étayée") === -1
      && !!segAdv2 && segAdv2.indexOf("qualifiée et étayée") === -1,
    surface_never_qualified: !!segSurf && segSurf.indexOf("qualifiée et étayée") === -1
      && segSurf.indexOf("surface contraire heuristique") !== -1,
    cited_row_not_listed: note.indexOf('data-note-id="cited-1"') === -1,
    plain_rows_not_listed: note.indexOf('data-note-id="plain-1"') === -1
      && note.indexOf('data-note-id="plain-3"') === -1,
    link_wiring: note.indexOf('onclick="return openAnswerNote(this.dataset.id)"') !== -1
      && note.indexOf('data-id="ce-ev"') !== -1,
    handler_opens_detail: openedDetail.indexOf("ce-un") !== -1
      && openedDetail.indexOf("Ouvrir la source") !== -1,
    markup_free: noLiteralMark(note),
    bundle_rows_identical: JSON.stringify(decisions) === before,
    geometry_identical: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === geometryBefore,
  };

  const invariants = {
    answer_note_present: states.note_present,
    answer_note_counts_match_bundle: states.header_has_counter_count
      && states.header_has_discovery_count && states.header_has_surface_count,
    answer_note_states_honest: states.row_evidenced_state && states.row_unevidenced_state
      && states.row_discovery_state && states.discovery_never_qualified
      && states.surface_never_qualified,
    answer_note_lists_only_material_rows: states.cited_row_not_listed && states.plain_rows_not_listed,
    answer_note_links_open_detail: states.link_wiring && states.handler_opens_detail,
    answer_note_markup_free: states.markup_free,
    answer_note_independence_disclosed: states.header_states_independence,
    no_bundle_mutation: states.bundle_rows_identical && states.geometry_identical,
  };
  return { invariants, states };
}

function zeroChecks(html) {
  const bundle = zeroBundle();
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const note = (page.registry.get("answerMeta").innerHTML || "");
  const noBundle = createPage({ html, bundle: null, search: "" });
  noBundle.runScripts();
  const empty = noBundle.evaluate("answerCounterNote()");
  const states = {
    note_present: note.indexOf('id="answerCounterNote"') !== -1,
    zero_state_wording: note.indexOf(
      "aucune contre-autorité, exception ni découverte dans ce bundle") !== -1,
    no_zero_state_without_bundle: empty === "",
    no_material_rows_listed: note.indexOf("data-note-id=") === -1,
  };
  return {
    invariants: {
      answer_note_zero_state_honest: states.note_present && states.zero_state_wording
        && states.no_material_rows_listed,
      answer_note_absent_without_bundle: states.no_zero_state_without_bundle,
    },
    states,
  };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const answerMeta = page.registry.get("answerMeta");
  const detail = page.registry.get("detail");
  const decisions = bundle.decisions || [];
  const counters = decisions.filter(isCounterRow);
  const evidenced = decisions.filter(isEvidenced);
  const discoveries = decisions.filter(isDiscovery);
  const surfaces = decisions.filter(isSurfaceOnly);
  const before = JSON.stringify(decisions);
  const geometryBefore = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const note = answerMeta.innerHTML || "";
  const states = {
    n_counters: counters.length,
    n_evidenced: evidenced.length,
    n_unevidenced: counters.length - evidenced.length,
    n_discoveries: discoveries.length,
    n_surfaces: surfaces.length,
    note_present: note.indexOf('id="answerCounterNote"') !== -1,
    counts_disclosed: counters.length
      ? note.indexOf(counters.length + " contre-autorité") !== -1
      : note.indexOf("0 contre-autorité") !== -1,
    listed_ids: (note.match(/data-note-id="([^"]+)"/g) || []).map((s) =>
      s.slice('data-note-id="'.length, -1)),
    failures: [],
    skipped: null,
  };
  /* Every listed row must be a row the bundle itself marks as counter,
   * discovery or surface-only — the note never invents a member. */
  const material = new Set(decisions.filter(
    (d) => isCounterRow(d) || isDiscovery(d) || isSurfaceOnly(d)
  ).map((d) => String(d.decision_id)));
  for (const id of states.listed_ids) {
    if (!material.has(id)) states.failures.push({ id, leg: "non_material_row_listed" });
  }
  /* Per-row wording, scoped to the rows the note actually lists (the list is
   * capped; the remainder is disclosed, not dropped).  Every listed row must
   * exist in the bundle and carry the state its own bundle fields justify. */
  const byId = new Map(decisions.map((d) => [String(d.decision_id), d]));
  for (const id of states.listed_ids) {
    const d = byId.get(id);
    const seg = noteRowSegment(note, id);
    if (!d) {
      states.failures.push({ id, leg: "listed_id_not_in_bundle" });
      continue;
    }
    if (!seg) {
      states.failures.push({ id, leg: "segment_missing" });
      continue;
    }
    if (isCounterRow(d)) {
      if (isEvidenced(d) && seg.indexOf("qualifiée et étayée") === -1) {
        states.failures.push({ id, leg: "evidenced_not_stated_qualified" });
      }
      if (!isEvidenced(d) && seg.indexOf("non étayée") === -1) {
        states.failures.push({ id, leg: "unevidenced_not_stated" });
      }
      if (!isEvidenced(d) && seg.indexOf("qualifiée et étayée") !== -1) {
        states.failures.push({ id, leg: "unevidenced_stated_qualified" });
      }
    } else if (isDiscovery(d)) {
      if (seg.indexOf("découverte seule") === -1) {
        states.failures.push({ id, leg: "discovery_not_stated" });
      }
      if (seg.indexOf("qualifiée et étayée") !== -1) {
        states.failures.push({ id, leg: "discovery_stated_qualified" });
      }
    } else if (isSurfaceOnly(d)) {
      if (seg.indexOf("surface contraire heuristique") === -1) {
        states.failures.push({ id, leg: "surface_not_stated" });
      }
      if (seg.indexOf("qualifiée et étayée") !== -1) {
        states.failures.push({ id, leg: "surface_stated_qualified" });
      }
    } else {
      states.failures.push({ id, leg: "non_material_row_listed" });
    }
  }
  /* The capped remainder must be DISCLOSED, never silently dropped, and the
   * header must count every counter the bundle carries (listed or not). */
  const materialCount = decisions.filter(
    (d) => isCounterRow(d) || isDiscovery(d) || isSurfaceOnly(d)).length;
  if (materialCount > states.listed_ids.length) {
    const hiddenN = materialCount - states.listed_ids.length;
    if (note.indexOf("… " + hiddenN + " autre") === -1) {
      states.failures.push({ id: null, leg: "hidden_count_not_disclosed", hiddenN });
    }
  }
  states.evidenced_count_disclosed = evidenced.length
    ? note.indexOf(evidenced.length + " étayée") !== -1 : true;
  if (!states.evidenced_count_disclosed) {
    states.failures.push({ id: null, leg: "evidenced_count_not_disclosed" });
  }
  if (states.listed_ids.length) {
    page.evaluate("openAnswerNote(" + JSON.stringify(states.listed_ids[0]) + ");");
    const h = detail.innerHTML || "";
    if (h.indexOf(states.listed_ids[0]) === -1) {
      states.failures.push({ id: states.listed_ids[0], leg: "handler_opens_detail" });
    }
  }
  states.markup_free = noLiteralMark(note);
  if (!states.markup_free) states.failures.push({ id: null, leg: "markup" });
  states.bundle_rows_identical = JSON.stringify(decisions) === before;
  states.geometry_identical = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  ) === geometryBefore;

  const honestyLegs = new Set([
    "evidenced_not_stated_qualified", "unevidenced_not_stated",
    "unevidenced_stated_qualified", "discovery_not_stated",
    "discovery_stated_qualified", "surface_not_stated", "surface_stated_qualified"]);
  const materialLegs = new Set([
    "non_material_row_listed", "listed_id_not_in_bundle", "segment_missing"]);
  const hasLeg = (legs) => states.failures.some((f) => legs.has(f.leg));
  const invariants = {
    real_answer_note_present: states.note_present,
    real_answer_note_counts_match_bundle: states.counts_disclosed
      && states.evidenced_count_disclosed,
    real_answer_note_states_honest: !hasLeg(honestyLegs),
    real_answer_note_lists_only_material_rows: !hasLeg(materialLegs),
    real_answer_note_discloses_capped_remainder: !states.failures.some(
      (f) => f.leg === "hidden_count_not_disclosed"),
    real_answer_note_links_open_detail: states.failures.filter(
      (f) => f.leg === "handler_opens_detail").length === 0,
    real_answer_note_markup_free: states.markup_free,
    real_no_bundle_mutation: states.bundle_rows_identical && states.geometry_identical,
  };
  if (!counters.length && !discoveries.length && !surfaces.length) {
    states.skipped = "bundle carries no counter, discovery or surface row";
  }
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const zero = zeroChecks(html);
  const report = {
    probe: "answer_counter_note_probe/1",
    invariants: { ...synthetic.invariants, ...zero.invariants },
    states: { synthetic: synthetic.states, zero: zero.states },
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
module.exports = { measure, syntheticBundle, zeroBundle };
