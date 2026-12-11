#!/usr/bin/env node
/* Hover evidence preview + per-cluster evidence tally probe for the query map.
 *
 *   node product/hover_preview_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The map is an inspection interface (QUERY_MAP_MVP §7/§9), but before this
 * probe the only way to read a point's evidence was to open the side panel,
 * which covers the map and loses the branch context the jurist is comparing.
 * The shipped page now previews a point on hover (same already-loaded bundle;
 * display state only) and annotates each cluster card with how many qualified,
 * unevidenced, discovered and surface-only rows it contains — so a contrary
 * line inside a branch is visible before clicking every point.
 *
 * This probe boots the unmodified page in product/dom_shim.js, replaces only the
 * 2D context with canvas_probe.js's recording context, and drives the page's own
 * handlers.  It measures, and never claims legal usefulness, retrieval quality,
 * a frozen bar or a serve verdict.
 *
 * Invariants reported:
 *   - hovering a rendered point shows a card naming that exact decision and its
 *     own evidence, and paints exactly one hover ring at its screen position;
 *   - moving the pointer off the points hides the card, clears HOVER_ID and
 *     removes the ring;
 *   - clicking the same point still opens the detail panel for that decision
 *     (the preview never swallows the click);
 *   - cluster card tallies equal the rows actually rendered in each cluster;
 *   - bundle geometry is byte-identical throughout.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const HOVER_RING = "#3f4753";

/* Mirror query.html's esc(): the preview HTML is escaped, so the evidence
   substring is compared in its escaped form (the synthetic fixture's evidence
   intentionally contains <mark> markup residue). */
function escHtml(value) {
  return String(value == null ? "" : value).replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

function hoverStrokes(ctx) {
  return ctx.ops.filter((op) => op.kind === "stroke" && op.strokeStyle === HOVER_RING);
}
function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}
function plural(n, word) {
  return n + " " + word + (n > 1 ? "s" : "");
}

/** The exact text the page's clusterTallyHTML should render for one tally. */
function expectedTags(t) {
  const out = [];
  if (t.counters) out.push(plural(t.counters, "contre-autorité") + " étayée" + (t.counters > 1 ? "s" : ""));
  if (t.unevidenced) out.push(plural(t.unevidenced, "non étayée"));
  if (t.discovered) out.push(plural(t.discovered, "découverte"));
  if (t.surface) out.push(plural(t.surface, "surface contraire"));
  return out;
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("hover_preview_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const geometryBefore = geometry(page);
  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");

  /* Prefer a row whose counter evidence is actually verified, so the preview
     invariant is measured on the strongest claim the map can make; fall back
     to any rendered row for bundles without one. */
  const pick = JSON.parse(page.evaluate(`(function(){
    const ds=BUNDLE.decisions||[];
    const d=ds.find(counterEvidenced)||ds[0];
    if(!d)return "null";
    const s=screenPos(d);
    return JSON.stringify({id:d.decision_id,x:s.x,y:s.y,
      evidence:String(counterEvidenced(d)?(d.counter_evidence||""):(d.snippet||d.regeste||"")),
      verified:!!counterEvidenced(d)});
  })()`));
  if (!pick) throw new Error("bundle exposes no rendered decision");

  /* Hover.  Guard the handler so a page missing it is measured as a failure
     (the Python test mutates it out as a discrimination control). */
  if (typeof cv.onmousemove === "function") {
    cv.onmousemove({ clientX: pick.x, clientY: pick.y });
  }
  const hoverEl = page.registry.get("hover");
  const hoverHtml = hoverEl ? String(hoverEl.innerHTML || "") : "";
  const hoverShown = !!hoverEl && hoverEl.style.display !== "none" && hoverHtml.length > 0;
  const hoverId = page.evaluate("HOVER_ID");
  const hoverShowsId = hoverShown && hoverHtml.indexOf(pick.id) !== -1;
  const shortEvidence = String(pick.evidence || "").slice(0, 40);
  const hoverShowsEvidence =
    hoverShowsId && (shortEvidence.length === 0 || hoverHtml.indexOf(escHtml(shortEvidence)) !== -1);

  ctx.reset();
  page.evaluate("draw();");
  const hoverRings = hoverStrokes(ctx).length;

  /* Move far outside the map: the preview must disappear and the ring clear. */
  if (typeof cv.onmousemove === "function") {
    cv.onmousemove({ clientX: -5000, clientY: -5000 });
  }
  const leaveShown = !!hoverEl && hoverEl.style.display !== "none";
  const leaveHoverId = page.evaluate("HOVER_ID");
  ctx.reset();
  page.evaluate("draw();");
  const leaveRings = hoverStrokes(ctx).length;

  /* Clicking the same point must still open the detail panel. */
  if (typeof cv.onclick === "function") {
    cv.onclick({ clientX: pick.x, clientY: pick.y });
  }
  const detail = page.registry.get("detail");
  const selectedId = page.evaluate("SELECTED_ID");
  const clickOpensDetail =
    !!detail && detail.style.display === "block"
    && String(detail.innerHTML || "").indexOf(pick.id) !== -1
    && selectedId === pick.id;

  /* Cluster tallies, read from the shipped page's own helper, then compared
     with the text actually injected into the cluster list. */
  const tallies = JSON.parse(page.evaluate(
    "JSON.stringify((BUNDLE.clusters||[]).map(c=>Object.assign({cid:c.cluster_id},clusterTally(c.cluster_id))))"
  ));
  const raw = JSON.parse(page.evaluate(`JSON.stringify({
    counters:(BUNDLE.decisions||[]).filter(counterEvidenced).length,
    discovered:(BUNDLE.decisions||[]).filter(isAdversarial).length,
    surface:(BUNDLE.decisions||[]).filter(surfaceOnly).length
  })`));
  const listHtml = page.evaluate("document.getElementById('clusterList').innerHTML");
  const cards = String(listHtml || "")
    .split('<button type="button" class="card cluster"')
    .slice(1);
  const cardMatches = tallies.every((t, i) => {
    const card = cards[i] || "";
    return expectedTags(t).every((tag) => card.indexOf(tag) !== -1);
  });
  const tallyTotals = tallies.reduce(
    (acc, t) => ({
      counters: acc.counters + t.counters,
      discovered: acc.discovered + t.discovered,
      surface: acc.surface + t.surface,
    }),
    { counters: 0, discovered: 0, surface: 0 }
  );

  const after = geometry(page);
  const invariants = {
    hover_shows_id: hoverShowsId,
    hover_shows_evidence: hoverShowsEvidence,
    hover_ring_painted: hoverRings === 1,
    leave_hides_hover: leaveShown === false && leaveHoverId === null,
    leave_clears_ring: leaveRings === 0,
    click_opens_detail: clickOpensDetail,
    cluster_tally_totals_match:
      tallyTotals.counters === raw.counters
      && tallyTotals.discovered === raw.discovered
      && tallyTotals.surface === raw.surface,
    cluster_tally_cards_match: cardMatches,
    geometry_identical: geometryBefore === after,
  };

  return {
    schema: "product-hover-preview-probe/1",
    n_decisions: nDecisions,
    picked: { id: pick.id, x: pick.x, y: pick.y, verified: pick.verified },
    hover: {
      shown: hoverShown,
      hover_id: hoverId,
      html_len: hoverHtml.length,
      rings: hoverRings,
    },
    leave: { shown: leaveShown, hover_id: leaveHoverId, rings: leaveRings },
    click: { selected_id: selectedId, detail_open: clickOpensDetail },
    clusters: {
      n_clusters: tallies.length,
      tallies,
      raw,
      tally_totals: tallyTotals,
      cards: cards.length,
      card_matches: cardMatches,
    },
    geometry_identical: geometryBefore === after,
    invariants,
  };
}

function main(argv) {
  const positional = [];
  let runId = null;
  let out = null;
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === "--run-id") runId = argv[++i];
    else if (argv[i] === "--out") out = argv[++i];
    else positional.push(argv[i]);
  }
  const bundlePath = positional[0];
  if (!bundlePath) {
    console.error("usage: node product/hover_preview_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(require("path").dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("hover preview probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure };
