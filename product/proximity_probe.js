#!/usr/bin/env node
/* DOM-level probe for the query map's PROXIMITY EXPLANATION box
 * (QUERY_MAP_MVP §7: "spatial proximity = query-conditioned similarity").
 *
 *   node product/proximity_probe.js BUNDLE.json [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * --------------
 * The detail panel always said WHERE a decision sits (cluster pill, rank) but
 * never WHY: which decisions are its nearest neighbours in this result set and
 * which local terms they share.  The legacy 174k page answered that with a
 * server-side /api/neighbors + /api/proximity box; that server needs the 174k
 * representation, which is forbidden on the query hot path, so the same UX was
 * adapted against the bundle itself (bundle x/y + bundle text, cached local
 * term index, zero network).
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js and
 * drives its own showDetail()/proximityBlock()/nearestNeighbors()/sharedTerms()
 * wiring.  It proves:
 *
 *   - opening a decision renders #proximityBox with PROX_NEIGHBORS rows,
 *     each a data-prox-id hop link carrying a projected distance;
 *   - neighbours are sorted by distance and never include the row itself;
 *   - shared terms are computed from LOCAL bundle text (or the panel says so
 *     explicitly when a row has no local text — no invented terms);
 *   - hopping to a neighbour re-opens that neighbour's own detail;
 *   - nothing is fetched (the sandbox fetch is a trap) and the bundle,
 *     coordinates, ranks and cluster ids are byte-identical afterwards;
 *   - the first open (index build) and the cached re-open are recorded.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim: the
 * distance is a projected distance in one query-specific map, nothing more.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const PROX_NEIGHBORS = 6;

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("proximity_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle;
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const detail = page.registry.get("detail");
  const decisions = bundle.decisions || [];
  const invariants = {};
  const states = {};

  const beforeJson = JSON.stringify(decisions);
  const geometryOf = () => JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const beforeGeometry = geometryOf();

  const openHtml = (id) => {
    page.evaluate("showDetail(" + JSON.stringify(id) + ");");
    return detail.innerHTML || "";
  };

  /* --- a row that actually has local text and coordinates --------------- */
  const hydrated = decisions.find((d) =>
    Number.isFinite(Number(d.x)) && Number.isFinite(Number(d.y))
    && String(d.full_text || "").trim().length > 200);
  if (!hydrated) {
    return {
      probe: "proximity_probe/1",
      invariants: { bundle_has_a_hydrated_row: false },
      failed_invariants: ["bundle_has_a_hydrated_row"],
      states: {},
    };
  }

  /* --- first open: index build + box render ---------------------------- */
  const t0 = Date.now();
  const firstHtml = openHtml(hydrated.decision_id);
  const firstMs = Date.now() - t0;
  states.first_open_ms = firstMs;
  states.first_open_row = hydrated.decision_id;
  invariants.proximity_box_present = firstHtml.indexOf('id="proximityBox"') !== -1;
  invariants.box_titles_the_question = firstHtml.indexOf("Pourquoi ici") !== -1;
  invariants.proximity_disclosure_present =
    firstHtml.indexOf("qualification juridique") !== -1
    && firstHtml.indexOf("aucune requête réseau") !== -1;

  /* --- neighbour rows, sorted, no self ---------------------------------- */
  const rows = [];
  const rowRe = /data-prox-id="([^"]*)"/g;
  let m;
  while ((m = rowRe.exec(firstHtml)) !== null) rows.push(m[1]);
  states.neighbor_ids = rows;
  invariants.neighbor_count = rows.length === Math.min(PROX_NEIGHBORS, decisions.length - 1);
  invariants.self_excluded = rows.indexOf(hydrated.decision_id) === -1;
  invariants.unique_neighbors = new Set(rows).size === rows.length;

  const distRe = /distance ([0-9]+\.[0-9]+)/g;
  const dists = [];
  while ((m = distRe.exec(firstHtml)) !== null) dists.push(Number(m[1]));
  states.distances = dists;
  invariants.distance_per_neighbor = dists.length === rows.length;
  invariants.neighbors_sorted_by_distance =
    dists.every((v, i) => i === 0 || dists[i - 1] <= v);
  invariants.distances_match_bundle_coordinates = (() => {
    if (dists.length !== rows.length) return false;
    const byId = new Map(decisions.map((d) => [d.decision_id, d]));
    const src = byId.get(hydrated.decision_id);
    return rows.every((id, i) => {
      const d = byId.get(id);
      if (!d) return false;
      const want = Math.hypot(Number(d.x) - Number(src.x), Number(d.y) - Number(src.y));
      /* the panel prints toFixed(4): compare at half of that quantum */
      return Math.abs(want - dists[i]) < 5e-5;
    });
  })();

  /* --- shared terms: real local text, or an honest empty state ---------- */
  const termRows = (firstHtml.match(/termes partagés : [^<]*/g) || []);
  const emptyRows = (firstHtml.match(/aucun terme saillant partagé/g) || []);
  states.shared_term_rows = termRows.length;
  states.shared_term_examples = termRows.slice(0, 3);
  states.honest_empty_rows = emptyRows.length;
  invariants.every_neighbor_has_terms_or_honest_empty =
    termRows.length + emptyRows.length === rows.length
    && rows.length > 0;
  invariants.shared_terms_found = termRows.length > 0;
  /* Terms must come from the pair's own local text, not from a global list:
     every displayed term must occur in BOTH rows' bundle text. */
  const byId = new Map(decisions.map((d) => [d.decision_id, d]));
  const srcText = String(hydrated.full_text || "").toLowerCase()
    + " " + String(hydrated.regeste || "").toLowerCase()
    + " " + String(hydrated.snippet || "").toLowerCase();
  invariants.shared_terms_genuinely_shared = (() => {
    const shown = [];
    const re = /termes partagés : ([^<]*)/g;
    let t;
    while ((t = re.exec(firstHtml)) !== null) {
      shown.push(...t[1].split(",").map((s) => s.trim()).filter(Boolean));
    }
    if (!shown.length) return false;   /* guarded by shared_terms_found too */
    return shown.every((term) => {
      const inSrc = srcText.indexOf(term) !== -1;
      const inSomeNeighbor = rows.some((id) => {
        const d = byId.get(id);
        if (!d) return false;
        const txt = (String(d.full_text || "") + " " + String(d.regeste || "") + " " + String(d.snippet || "")).toLowerCase();
        return txt.indexOf(term) !== -1;
      });
      return inSrc && inSomeNeighbor;
    });
  })();

  /* --- hop to the first neighbour --------------------------------------- */
  if (rows.length) {
    const hopId = rows[0];
    const hopHtml = openHtml(hopId);
    states.hop_target = hopId;
    invariants.hop_opens_neighbour_detail =
      hopHtml.indexOf("<b>" + hopId.replace(/[&<>"]/g, (c) =>
        ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])) + "</b>") !== -1;
    invariants.hop_box_renders_for_neighbour =
      hopHtml.indexOf('id="proximityBox"') !== -1;
    invariants.hop_neighbour_does_not_list_itself =
      hopHtml.indexOf('data-prox-id="' + hopId + '"') === -1;
    const t1 = Date.now();
    openHtml(hydrated.decision_id);
    states.cached_reopen_ms = Date.now() - t1;
    invariants.cached_reopen_not_slower_than_5x =
      states.cached_reopen_ms <= Math.max(50, firstMs * 5);
  } else {
    invariants.hop_opens_neighbour_detail = false;
  }

  /* --- a reference-only row must not invent terms ----------------------- */
  const ptrRow = decisions.find((d) =>
    Number.isFinite(Number(d.x)) && Number.isFinite(Number(d.y))
    && !String(d.full_text || "").trim() && !String(d.regeste || "").trim()
    && !String(d.snippet || "").trim());
  if (ptrRow) {
    const h = openHtml(ptrRow.decision_id);
    states.pointer_row = {
      id: ptrRow.decision_id,
      box_present: h.indexOf('id="proximityBox"') !== -1,
      no_invented_terms: h.indexOf("termes partagés :") === -1,
      honest_empty_or_neighbours:
        h.indexOf("aucun terme saillant partagé") !== -1
        || h.indexOf("data-prox-id=") !== -1,
    };
    invariants.pointer_row_invents_no_terms =
      states.pointer_row.box_present && states.pointer_row.no_invented_terms
      && states.pointer_row.honest_empty_or_neighbours;
  } else {
    states.pointer_row = { skipped: "bundle carries no reference-only row with coordinates" };
    invariants.pointer_row_invents_no_terms = true;
  }

  /* --- counter-authority cue in the neighbour list ---------------------- */
  /* The proximity box is a geometric/lexical explanation, never a legal
     qualification.  It may, however, surface the bundle's OWN existing
     counter-authority status on a neighbour so a jurist can see that a close
     decision is a contrary authority.  This check verifies the badge derives
     strictly from that row's frozen status/evidence fields. */
  const isCounter = (d) => !!d.counter_status
    && !["none", "cited", "supporting-candidate", "context", "unclassified"]
      .includes(d.counter_status);
  const counterEvidenced = (d) => isCounter(d)
    && !!(d.counter_evidence || "").trim()
    && d.counter_evidence_verified === true;
  const coordRows = decisions.filter((d) =>
    d && d.decision_id != null
    && Number.isFinite(Number(d.x)) && Number.isFinite(Number(d.y)));
  const badgeTargets = coordRows.filter((d) => {
    const near = coordRows
      .filter((o) => o.decision_id !== d.decision_id)
      .map((o) => ({ id: o.decision_id, dist: Math.hypot(Number(o.x) - Number(d.x), Number(o.y) - Number(d.y)) }))
      .sort((a, b) => a.dist - b.dist || String(a.id).localeCompare(String(b.id)))
      .slice(0, 6);
    return near.some((n) => isCounter(byId.get(n.id) || {}));
  });
  let checkedBadgeRows = 0;
  let badgeErrors = 0;
  for (const target of badgeTargets.slice(0, 3)) {
    const h = openHtml(target.decision_id);
    const rowRe2 = /<div class="prox-row">([\s\S]*?)<\/div>/g;
    let rm;
    while ((rm = rowRe2.exec(h)) !== null) {
      const mid = /data-prox-id="([^"]*)"/.exec(rm[1]);
      if (!mid) continue;
      const nr = byId.get(mid[1]);
      if (!nr) continue;
      checkedBadgeRows += 1;
      const want = isCounter(nr)
        ? (counterEvidenced(nr) ? "contre-autorité étayée" : "contre-autorité non étayée")
        : null;
      const hasEvidenced = rm[1].indexOf("contre-autorité étayée") !== -1;
      const hasUnevidenced = rm[1].indexOf("contre-autorité non étayée") !== -1;
      const got = hasEvidenced ? "contre-autorité étayée"
        : (hasUnevidenced ? "contre-autorité non étayée" : null);
      if (got !== want) badgeErrors += 1;
    }
  }
  states.counter_badge_check = {
    targets: badgeTargets.length,
    checked_rows: checkedBadgeRows,
    errors: badgeErrors,
  };
  invariants.counter_neighbour_badge_accurate =
    badgeErrors === 0 && checkedBadgeRows > 0;
  invariants.counter_neighbour_badge_observed = badgeTargets.length > 0;

  /* --- nothing fetched, nothing mutated --------------------------------- */
  states.fetch_calls = (page.fetchCalls || []).length;
  invariants.no_network = states.fetch_calls === 0;
  states.mutation = {
    decisions_unchanged: JSON.stringify(decisions) === beforeJson,
    geometry_unchanged: geometryOf() === beforeGeometry,
  };
  invariants.no_bundle_mutation =
    states.mutation.decisions_unchanged && states.mutation.geometry_unchanged;

  const failed = Object.keys(invariants).filter((k) => invariants[k] !== true);
  return {
    probe: "proximity_probe/1",
    n_decisions: decisions.length,
    n_clusters: (bundle.clusters || []).length,
    invariants,
    failed_invariants: failed,
    states,
  };
}

function main() {
  const args = process.argv.slice(2);
  const bundlePath = args[0];
  if (!bundlePath) {
    console.error("usage: node product/proximity_probe.js BUNDLE.json [HTML_PATH] [--out PATH]");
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
  if (outPath) {
    fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });
    fs.writeFileSync(outPath, text + "\n", "utf8");
  }
  console.log(text);
  process.exit(report.failed_invariants.length === 0 ? 0 : 1);
}

if (require.main === module) main();
module.exports = { measure };
