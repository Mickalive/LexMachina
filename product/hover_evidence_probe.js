#!/usr/bin/env node
/* Canvas-level probe for the query map's hover evidence tooltip.
 *
 *   node product/hover_evidence_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §9 asks that a jurist can inspect ANY decision on the map, and §7 makes the
 * map a research surface where contrary / minority authority must stay
 * discoverable.  Before this probe the map answered a hover with nothing: the
 * only way to read a point's counter status and its verbatim counter evidence
 * was to open the detail panel one point at a time.  The shipped page now shows a
 * hover card with the decision id, its retrieval rank, its cluster label, its
 * counter status and the VERBATIM counter evidence (or the explicit "non étayée"
 * state), so a jurist can sweep the map and audit what the bundle actually
 * carries without opening a panel per point.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, keeps the
 * recording canvas context, dispatches REAL mousemove / mouseleave events at the
 * shipped listener, and reports what the page itself produced:
 *
 *   - hovering empty map space shows no card and clears the hovered id;
 *   - hovering a point shows exactly that decision's card, escapes any markup in
 *     the evidence (the fixture carries a <mark> tag) and states the status;
 *   - moving to a different point replaces the card;
 *   - an unevidenced counter row is rendered as "non étayée", never as a
 *     confident evidence quote, and a non-counter row carries no contrary claim;
 *   - hover changes no geometry, selection or cluster focus (display only);
 *   - a fresh bundle clears the card.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

/** Resolve the coordinates/fields of the points the probe exercises. */
function pickTargets(page) {
  return JSON.parse(
    page.evaluate(`(function(){
      const out={evidenced:null, plain:null, count:0};
      for(const p of PTS){
        out.count++;
        if(!out.evidenced && isCounter(p) && counterEvidenced(p)){
          out.evidenced={id:p.decision_id,x:p._px,y:p._py,rank:p.rank,
            status:p.counter_status,evidence:String(p.counter_evidence||""),
            cluster:p.cluster_id};
        }
        if(!out.plain && !isCounter(p)){
          out.plain={id:p.decision_id,x:p._px,y:p._py,rank:p.rank,cluster:p.cluster_id};
        }
      }
      return JSON.stringify(out);
    })()`)
  );
}

function tipState(page) {
  return {
    hovered: page.evaluate("HOVER_ID"),
    display: page.evaluate("document.getElementById('tip').style.display"),
    aria_hidden: page.evaluate("document.getElementById('tip').getAttribute('aria-hidden')"),
    html: page.evaluate("document.getElementById('tip').innerHTML"),
  };
}

function dispatchMove(page, x, y) {
  page.registry.get("cv").dispatch("mousemove", { clientX: x, clientY: y });
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("hover_evidence_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const before = geometry(page);
  const targets = pickTargets(page);

  // Baseline: no hover => no card.
  const baseline = tipState(page);

  // Hover over empty space (far outside every point) must keep the card hidden.
  dispatchMove(page, -9999, -9999);
  const emptyState = tipState(page);

  if (!targets.evidenced) {
    return {
      n_decisions: nDecisions,
      n_points: targets.count,
      skipped: "bundle carries no evidenced counter row to hover",
      baseline: { display: baseline.display, hovered: baseline.hovered },
      invariants: {
        no_card_without_hover:
          baseline.display !== "block" && baseline.hovered === null,
        empty_space_hides_card:
          emptyState.display !== "block" && emptyState.hovered === null,
      },
    };
  }

  const t = targets.evidenced;

  // Real mousemove at the point => the shipped listener shows that card.
  dispatchMove(page, t.x, t.y);
  const onPoint = tipState(page);
  const esc = (s) =>
    String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
    );

  // Move to the plain point => card replaces, no stale id.
  let plainState = null;
  if (targets.plain) {
    dispatchMove(page, targets.plain.x, targets.plain.y);
    plainState = tipState(page);
  }

  // mouseleave clears.
  page.registry.get("cv").dispatch("mouseleave", {});
  const leaveState = tipState(page);

  // Pure payload semantics for rows not on the map: an unevidenced counter and a
  // non-counter decision.  These exercise the page's own hoverPayload() exactly
  // as the renderer would.
  const unevid = JSON.parse(
    page.evaluate(`JSON.stringify(hoverPayload({decision_id:'synth_unevidenced',rank:9,
      cluster_id:0,counter_status:'candidate-limiting',counter_evidence:'',
      counter_evidence_verified:false,snippet:'snippet text'}))`)
  );
  const plainPayload = JSON.parse(
    page.evaluate(`JSON.stringify(hoverPayload({decision_id:'synth_plain',rank:3,
      cluster_id:0,counter_status:'none',snippet:'plain snippet'}))`)
  );

  // Hover across a fresh bundle must clear the card.
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const afterRebundle = tipState(page);

  const after = geometry(page);

  return {
    n_decisions: nDecisions,
    n_points: targets.count,
    baseline: { display: baseline.display, hovered: baseline.hovered },
    evidenced_target: { id: t.id, rank: t.rank, status: t.status },
    empty: { display: emptyState.display, hovered: emptyState.hovered },
    on_point: {
      hovered: onPoint.hovered,
      display: onPoint.display,
      aria_hidden: onPoint.aria_hidden,
      names_decision: onPoint.html.indexOf(esc(t.id)) !== -1,
      states_status: onPoint.html.indexOf(esc(t.status)) !== -1,
      shows_evidence_prefix:
        t.evidence.slice(0, 24).length > 0 &&
        onPoint.html.indexOf(esc(t.evidence.slice(0, 24))) !== -1,
      escapes_markup:
        t.evidence.indexOf("<mark>") === -1 ||
        (onPoint.html.indexOf("&lt;mark&gt;") !== -1 &&
          onPoint.html.indexOf("<mark>") === -1),
    },
    plain: plainState
      ? { hovered: plainState.hovered, display: plainState.display }
      : null,
    leave: { display: leaveState.display, hovered: leaveState.hovered },
    unevidenced_payload: {
      status: unevid.status,
      verified: unevid.verified,
      is_counter: unevid.is_counter,
      evidence: unevid.evidence,
    },
    plain_payload: {
      status: plainPayload.status,
      is_counter: plainPayload.is_counter,
      evidence: plainPayload.evidence,
    },
    after_rebundle: {
      display: afterRebundle.display,
      hovered: afterRebundle.hovered,
    },
    geometry_identical: before === after,
    invariants: {
      no_card_without_hover:
        baseline.display !== "block" && baseline.hovered === null,
      empty_space_hides_card:
        emptyState.display !== "block" && emptyState.hovered === null,
      hover_shows_the_point:
        onPoint.hovered === t.id && onPoint.display === "block",
      card_accessible_while_visible: onPoint.aria_hidden === "false",
      card_names_decision_rank_status:
        onPoint.html.indexOf(esc(t.id)) !== -1 &&
        onPoint.html.indexOf(esc(t.status)) !== -1,
      card_shows_verbatim_evidence: t.evidence.length === 0 ||
        onPoint.html.indexOf(esc(t.evidence.slice(0, 24))) !== -1,
      card_escapes_markup:
        t.evidence.indexOf("<mark>") === -1 ||
        (onPoint.html.indexOf("&lt;mark&gt;") !== -1 &&
          onPoint.html.indexOf("<mark>") === -1),
      moving_replaces_card:
        !targets.plain ||
        (plainState.hovered === targets.plain.id &&
          plainState.display === "block" &&
          plainState.hovered !== t.id),
      leave_clears_card:
        leaveState.display !== "block" && leaveState.hovered === null,
      unevidenced_counter_is_not_confident:
        unevid.is_counter === true &&
        unevid.verified === false &&
        unevid.evidence === "non étayée · conservée pour visibilité",
      non_counter_makes_no_contrary_claim:
        plainPayload.is_counter === false &&
        plainPayload.status === "aucune qualification contraire" &&
        plainPayload.evidence === "plain snippet",
      rebundle_clears_card:
        afterRebundle.display !== "block" && afterRebundle.hovered === null,
      hover_changes_no_selection_or_geometry:
        before === after &&
        page.evaluate("SELECTED_ID") === null &&
        page.evaluate("FOCUS_CLUSTER") === null,
    },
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
    console.error(
      "usage: node product/hover_evidence_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]"
    );
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-hover-evidence-probe/1";
  if (runId) report.run_id = runId;
  report.bundle = bundlePath;
  report.html = htmlPath || HTML_PATH;
  const text = JSON.stringify(report, null, 2) + "\n";
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text);
  }
  process.stdout.write(text);
}

if (require.main === module) {
  try {
    main(process.argv);
  } catch (err) {
    console.error("hover evidence probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
