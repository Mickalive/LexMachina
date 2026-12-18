#!/usr/bin/env node
/* DOM-level probe for the query-conditioned proximity explanation.
 *
 *   node product/proximity_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §7 requires "spatial proximity = query-conditioned similarity
 * / relation strength" as a minimum map semantic, but the shipped detail panel
 * never said WHY a point sat next to another one: the bundle carried x/y and
 * clusters, and the jurist's first question went unanswered.  Cycle
 * 50355469490 added `bundle.proximity` (bounded nearest-neighbour
 * explanations computed from the bundle's own bytes) and a "Proximité sur la
 * carte" section in the detail panel.
 *
 * The probe drives the REAL page against a bundle that carries `proximity`:
 *
 *   - opens the detail panel of a decision that has entries and asserts the
 *     section renders with every neighbour id from the bundle, the shared
 *     terms text and a working hop link (`data-rel-id`);
 *   - RECOMPUTES the k nearest neighbours from the bundle's own x/y and
 *     requires the rendered ids to match that independent computation, so a
 *     bundle whose entries point at the wrong neighbours fails;
 *   - asserts a decision without entries renders no section;
 *   - asserts bundle geometry (x/y/cluster/outlier) is byte-identical across
 *     render and selection: this layer explains, it never moves a point.
 *
 * Display/wiring only: no retrieval, re-ranking, legal-usefulness, frozen-bar
 * or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

const SECTION_TITLE = "Proximité sur la carte";

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: proximity_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const out = { bundle: args[0], html: null, runId: null, out: null };
  for (let i = 1; i < args.length; i += 1) {
    if (args[i] === "--run-id") out.runId = args[++i];
    else if (args[i] === "--out") out.out = args[++i];
    else if (!out.html) out.html = args[i];
  }
  return out;
}

function esc(v) {
  return String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function point(d) {
  const x = Number(d.x);
  const y = Number(d.y);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  return [x, y];
}

/* Independent recomputation of "nearest as drawn": euclidean distance in the
   shipped x/y, ties broken by decision_id — the same rule the bundle claims to
   use, derived here from the geometry instead of from the bundle's entries. */
function nearest(decisions, id, k) {
  const self = decisions.find((d) => d.decision_id === id);
  const a = point(self);
  if (!a) return [];
  return decisions
    .filter((d) => d.decision_id !== id && point(d))
    .map((d) => {
      const b = point(d);
      return { decision_id: d.decision_id, dist: Math.hypot(a[0] - b[0], a[1] - b[1]) };
    })
    .sort((p, q) => (Math.round(p.dist * 1e4) - Math.round(q.dist * 1e4))
      || String(p.decision_id).localeCompare(String(q.decision_id)))
    .slice(0, k)
    .map((p) => p.decision_id);
}

function geometry(page) {
  return page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>[
    d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier
  ]))`);
}

function readState(page, id) {
  page.evaluate(`showDetail(${JSON.stringify(id)});`);
  return JSON.parse(page.evaluate(`(function(){
    const detail=document.getElementById('detail');
    return JSON.stringify({
      detailHtml: detail ? String(detail.innerHTML || '') : '',
      detailDisplay: detail && detail.style ? (detail.style.display || 'none') : 'none'
    });
  })()`));
}

function measure(options) {
  if (!options.bundle) throw new Error("proximity_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const decisions = bundle.decisions || [];
  const proximity = bundle.proximity || {};
  const entries = proximity.entries || {};
  const total = decisions.length;
  if (!total) throw new Error("fixture bundle has no decisions");

  const withEntries = decisions.filter(
    (d) => Array.isArray(entries[d.decision_id]) && entries[d.decision_id].length > 0);
  const withoutEntries = decisions.filter(
    (d) => !Array.isArray(entries[d.decision_id]) || entries[d.decision_id].length === 0);
  if (!withEntries.length) throw new Error("fixture bundle carries no proximity entries");

  const pick = withEntries.find((d) => (entries[d.decision_id] || [])
    .some((e) => Array.isArray(e.shared_terms) && e.shared_terms.length))
    || withEntries[0];
  const pickId = pick.decision_id;
  const expectedIds = (entries[pickId] || []).map((e) => e.neighbor_id);
  const independentIds = nearest(decisions, pickId, proximity.k || 3);
  const geomBefore = geometry(page);

  const picked = readState(page, pickId);
  const sectionRendered = picked.detailHtml.includes(SECTION_TITLE);
  const allNeighborsListed = expectedIds.length > 0 && expectedIds.every(
    (nid) => picked.detailHtml.includes(esc(nid)));
  const hopLinksPresent = expectedIds.length > 0 && expectedIds.every(
    (nid) => picked.detailHtml.includes(`data-rel-id="${esc(nid)}"`));
  const firstTerm = ((entries[pickId] || []).find((e) => (e.shared_terms || []).length) || {})
    .shared_terms || [];
  const sharedTermsShown = firstTerm.length > 0
    && picked.detailHtml.includes(esc(firstTerm[0]))
    && picked.detailHtml.includes("termes partagés");

  let noEntryState = { detailHtml: "", detailDisplay: "none" };
  let noEntryPicked = null;
  if (withoutEntries.length) {
    noEntryPicked = withoutEntries[0].decision_id;
    noEntryState = readState(page, noEntryPicked);
  }

  const geomAfter = geometry(page);
  const geometryIdentical = geomBefore === geomAfter;

  const invariants = {
    bundle_carries_proximity: proximity.applied === true
      && typeof proximity.definition === "string" && proximity.definition.length > 0
      && proximity.geometry_changed === false,
    entries_cover_the_rendered_points: withEntries.length >= 1
      && withEntries.length + withoutEntries.length === total,
    detail_renders_proximity_section: picked.detailDisplay === "block" && sectionRendered,
    detail_lists_bundle_neighbors: allNeighborsListed,
    neighbor_hop_links_present: hopLinksPresent,
    detail_shows_shared_terms: sharedTermsShown,
    /* The independent recomputation is the discriminating half: it fails when
       the bundle's entries name neighbours that are not the nearest as drawn. */
    entries_match_rendered_geometry: independentIds.length > 0
      && JSON.stringify(independentIds) === JSON.stringify(expectedIds),
    row_without_entries_omits_section:
      withoutEntries.length === 0
      || (noEntryState.detailHtml.indexOf(SECTION_TITLE) === -1),
    geometry_identical: geometryIdentical,
  };
  const allInvariants = Object.values(invariants).every(Boolean);

  return {
    schema: "product-proximity-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    picks: {
      decision_id: pickId,
      n_neighbors: expectedIds.length,
      neighbor_ids: expectedIds,
      independently_recomputed_nearest: independentIds,
      first_shared_terms: firstTerm.slice(0, 5),
      row_without_entries: noEntryPicked,
      total,
      n_with_entries: withEntries.length,
      n_without_entries: withoutEntries.length,
      k: proximity.k || null,
      n_entries: proximity.n_entries || null,
    },
    invariants,
    all_invariants: allInvariants,
    geometry_identical: geometryIdentical,
  };
}

function main() {
  const opts = parseArgs(process.argv);
  const report = measure(opts);
  const text = JSON.stringify(report, null, 2) + "\n";
  if (opts.out) {
    fs.mkdirSync(path.dirname(path.resolve(opts.out)), { recursive: true });
    fs.writeFileSync(path.resolve(opts.out), text);
  }
  process.stdout.write(text);
  if (!report.all_invariants) process.exit(1);
}

if (require.main === module) main();
module.exports = { measure, nearest, geometry };
