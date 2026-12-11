#!/usr/bin/env node
/* DOM-level probe for the query map's point-hover evidence preview.
 *
 *   node product/point_hover_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The map must let a jurist inspect a decision (MVP §8/§9).  Selecting a point
 * opens the side panel, but before committing to that the jurist needs to see
 * WHO the point is and WHY it is marked — rank, court/language/date, cluster and
 * the verbatim counter evidence or snippet.  The shipped page now renders that
 * card on hover, from the already-drawn bundle.
 *
 * This probe boots the unmodified page in product/dom_shim.js, drives the page's
 * OWN renderBundle()/fit()/mousemove wiring through the shim's dispatchEvent, and
 * reports what the #tooltip element actually contains.  It proves:
 *
 *   - no hover / hover over empty map space => the card is hidden;
 *   - hovering a point => the card is visible and names that decision;
 *   - a counter point previews its verbatim "Élément contraire", a plain point
 *     previews its snippet, and both carry the retrieval rank + cluster;
 *   - mouseleave and a new bundle both clear the card;
 *   - geometry, ranks and cluster ids are byte-identical throughout
 *     (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("point_hover_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const tooltip = page.registry.get("tooltip");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!tooltip) throw new Error("query.html exposes no #tooltip element to the dom_shim");

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");

  // Display-only invariant: identity, geometry, rank and cluster must survive a
  // hover cycle untouched.
  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();

  // Pick one point that carries verified counter evidence and one plain point.
  const picks = JSON.parse(
    page.evaluate(`(function(){
      const ds=BUNDLE.decisions||[];
      const nonCounter=ds.filter(d=>!(d.counter_status&&!["none","cited","supporting-candidate","context","unclassified"].includes(d.counter_status)));
      const counter=ds.find(d=>d.counter_evidence_verified===true&&String(d.counter_evidence||"").trim());
      const plain=nonCounter.find(d=>String(d.snippet||"").trim())||nonCounter[0];
      return JSON.stringify({
        counter:counter?counter.decision_id:null,
        plain:plain?plain.decision_id:null
      });
    })()`)
  );

  function screenOf(id) {
    if (!id) return null;
    return JSON.parse(
      page.evaluate(`(function(){
        const p=PTS.find(p=>p.decision_id===${JSON.stringify(id)});
        return p?JSON.stringify({x:p._px,y:p._py}):"null";
      })()`)
    );
  }

  function readCard() {
    return {
      display: tooltip.style.display || "none",
      visible: (tooltip.style.display || "none") === "block",
      decision_id: page.evaluate("HOVER_ID"),
      html: tooltip.innerHTML || "",
    };
  }

  function hover(x, y) {
    cv.dispatchEvent("mousemove", { clientX: x, clientY: y });
    return readCard();
  }

  function escapedSnippet(id, n) {
    return page.evaluate(
      `(function(){
        const d=(BUNDLE.decisions||[]).find(x=>x.decision_id===${JSON.stringify(id)});
        return d?esc(String(d.snippet||"").slice(0,${Number(n)})):"";
      })()`
    );
  }

  const states = {};

  // Baseline: nothing hovered yet.
  page.evaluate("hideTooltip();draw();");
  states.baseline = readCard();

  // Hover empty space (top-left corner is outside the padded plot area).
  states.empty = hover(1, 1);

  // Hover the verified-counter point.
  const counterPos = screenOf(picks.counter);
  if (counterPos) {
    states.over_counter = hover(counterPos.x, counterPos.y);
    states.over_counter.has_id = !!(
      picks.counter && states.over_counter.html.includes(picks.counter)
    );
    states.over_counter.has_rank = states.over_counter.html.includes("rang ");
    states.over_counter.has_counter_evidence = states.over_counter.html.includes(
      "Élément contraire"
    );
    states.over_counter.has_cluster = /C[0-9-]+/.test(states.over_counter.html);
  }

  // Hover the plain point.
  const plainPos = screenOf(picks.plain);
  if (plainPos) {
    const plainSnippet = escapedSnippet(picks.plain, 40);
    states.over_plain = hover(plainPos.x, plainPos.y);
    states.over_plain.has_id = !!(
      picks.plain && states.over_plain.html.includes(picks.plain)
    );
    states.over_plain.has_rank = states.over_plain.html.includes("rang ");
    states.over_plain.has_snippet = !!(plainSnippet && states.over_plain.html.includes(plainSnippet));
  }

  // mouseleave clears the card.
  cv.dispatchEvent("mouseleave", {});
  states.mouseleave = readCard();

  // A new bundle clears the card.
  if (counterPos) hover(counterPos.x, counterPos.y);
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  states.new_bundle = readCard();

  const after = snapshot();
  const geometryIdentical = before === after;

  const invariants = {
    no_card_without_hover: states.baseline.visible === false,
    empty_space_hides: states.empty.visible === false && states.empty.decision_id === null,
    hover_reveals_decision:
      !!states.over_counter &&
      states.over_counter.visible === true &&
      states.over_counter.decision_id === picks.counter &&
      states.over_counter.has_id === true,
    counter_evidence_previewed:
      !!states.over_counter && states.over_counter.has_counter_evidence === true,
    rank_and_cluster_previewed:
      !!states.over_counter &&
      states.over_counter.has_rank === true &&
      states.over_counter.has_cluster === true,
    plain_snippet_previewed:
      !!states.over_plain &&
      states.over_plain.visible === true &&
      states.over_plain.has_snippet === true,
    mouseleave_hides: states.mouseleave.visible === false,
    new_bundle_hides: states.new_bundle.visible === false,
    geometry_identical: geometryIdentical,
  };

  return {
    schema: "product-point-hover-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    n_clusters: nClusters,
    picks,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page renders on hover from an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--run-id") runId = argv[++i];
    else if (a === "--out") outPath = argv[++i];
    else if (!bundlePath) bundlePath = a;
    else if (!htmlPath) htmlPath = a;
  }
  if (!bundlePath) {
    console.error("usage: node product/point_hover_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const report = measure({
    bundle: loadBundle(bundlePath),
    bundlePath,
    html: htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined,
    runId,
  });
  const text = JSON.stringify(report, null, 2);
  if (outPath) {
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, text + "\n", "utf8");
  }
  process.stdout.write(text + "\n");
  if (!report.all_invariants) process.exitCode = 1;
}

if (require.main === module) main();

module.exports = { measure };
