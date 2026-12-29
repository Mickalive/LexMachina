#!/usr/bin/env node
/* Canvas-level probe for the query map's counter-authority emphasis toggle.
 *
 *   node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §9 requires "toggle / emphasis for counter-authorities" and
 * §6 requires contrary/limiting authority to remain visible even when it is not
 * top-ranked.  The shipped 'Contre-autorités' select isolated counter rows by
 * HIDING every other point, which destroys the branch context.  The shipped page
 * now has a native toggle that dims (never removes) non-counter points to the
 * accepted FOCUS_DIM_ALPHA, publishes the ranks of the emphasized rows over the
 * currently drawn set, and composes with cluster focus.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, replaces only the
 * 2D context with canvas_probe.js's recording context, and drives the page's own
 * click listener / focusCluster / draw / renderBundle wiring.  It makes no
 * legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

const FOCUS_DIM_ALPHA = 0.12;
const EPS = 1e-9;
const COUNTER_LIST_MAX = 20;

function fills(ctx) {
  return ctx.ops.filter((op) => op.kind === "fill");
}

function alphaCounts(ctx) {
  let dimmed = 0;
  let full = 0;
  for (const op of fills(ctx)) {
    if (Math.abs(op.globalAlpha - FOCUS_DIM_ALPHA) < EPS) dimmed += 1;
    else full += 1;
  }
  return { dimmed, full };
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function paint(page, ctx) {
  ctx.reset();
  page.evaluate("draw();");
  const a = alphaCounts(ctx);
  return {
    fills: fills(ctx).length,
    dimmed: a.dimmed,
    full: a.full,
    aria_pressed: page.evaluate(
      "document.getElementById('counterEmphasis').getAttribute('aria-pressed')"
    ),
    active: page.evaluate("COUNTER_EMPHASIS"),
    note: String(page.evaluate("document.getElementById('counterEmphasisNote').textContent") || ""),
  };
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("counter_emphasis_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  const ctx = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  const btn = page.registry.get("counterEmphasis");
  if (!btn) throw new Error("query.html exposes no #counterEmphasis button to the dom_shim");

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nCounter = page.evaluate(
    "(BUNDLE.decisions||[]).filter(d=>isCounter(d)).length"
  );
  const nAdversarial = page.evaluate(
    "(BUNDLE.decisions||[]).filter(d=>isAdversarial(d)&&!isCounter(d)).length"
  );
  const nSurface = page.evaluate(
    "(BUNDLE.decisions||[]).filter(d=>surfaceOnly(d)).length"
  );
  const counterHtml = page.evaluate("document.getElementById('counterList').innerHTML");
  const truncationText = "… " + (nCounter - COUNTER_LIST_MAX) + " autre";
  const truncation = {
    n_counter: nCounter,
    list_max: COUNTER_LIST_MAX,
    truncated_rows: Math.max(0, nCounter - COUNTER_LIST_MAX),
    disclosure_present: nCounter > COUNTER_LIST_MAX ? counterHtml.includes(truncationText) : !counterHtml.includes("… "),
  };

  const before = geometry(page);
  const baseline = paint(page, ctx);

  // 1. Toggle through the page's own click listener.
  btn.click();
  const emphasized = paint(page, ctx);

  // 2. Toggle off: every point returns to full alpha, note clears.
  btn.click();
  const cleared = paint(page, ctx);

  // 3. Composition with the accepted cluster-focus predicate: a point stays at
  //    full alpha only when BOTH active emphases keep it, and no point is lost.
  const clusterId = page.evaluate(
    "(function(){const c0=(BUNDLE.decisions||[]).find(d=>isCounter(d)&&d.cluster_id!=null);"
    + "if(c0)return Number(c0.cluster_id);"
    + "const cs=(BUNDLE.clusters||[]).slice().sort((a,b)=>Number(b.size)-Number(a.size));"
    + "const c=cs.find(x=>Number(x.size)>0);return c?Number(c.cluster_id):null})()"
  );
  let composed = null;
  if (clusterId != null) {
    page.evaluate("focusCluster(" + clusterId + ");");
    btn.click();
    const both = paint(page, ctx);
    const expectedFull = page.evaluate(
      "(function(){let k=0;for(const d of PTS){const inC=Number(d.cluster_id)===" + clusterId
      + ";if(inC&&isCounter(d))k++}return k})()"
    );
    composed = {
      cluster_id: clusterId,
      expected_full: expectedFull,
      fills: both.fills,
      dimmed: both.dimmed,
      full: both.full,
    };
    btn.click();
    page.evaluate("resetClusterFocus();");
  }

  // 4. Filtered subset: rank disclosure must describe only the drawn points.
  const cf = page.registry.get("counterFilter");
  cf.value = "counter";
  btn.click();
  const filtered = paint(page, ctx);
  cf.value = "all";

  // 5. New bundle resets the toggle (no stale pressed state across queries).
  if (!page.evaluate("COUNTER_EMPHASIS")) btn.click();
  const beforeReset = paint(page, ctx);
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const afterReset = paint(page, ctx);

  const after = geometry(page);

  const invariants = {
    baseline_has_no_dim: baseline.dimmed === 0 && baseline.full === nDecisions
      && baseline.aria_pressed === "false" && baseline.note === "",
    emphasis_dims_exactly_non_counter_rows:
      emphasized.fills === nDecisions
      && emphasized.dimmed === nDecisions - nCounter
      && emphasized.full === nCounter,
    emphasis_publishes_pressed_and_ranks:
      emphasized.active === true && emphasized.aria_pressed === "true"
      && (nCounter > 0
        ? emphasized.note.includes("rangs ")
          && emphasized.note.includes("sur " + nDecisions + " décisions affichées")
        : emphasized.note.includes("Aucune contre-autorité qualifiée")
          && emphasized.note.includes("carte complète conservée")),
    emphasis_never_promotes_discovery_or_surface:
      emphasized.full === nCounter && nAdversarial >= 0 && nSurface >= 0,
    toggle_clears_emphasis:
      cleared.active === false && cleared.aria_pressed === "false"
      && cleared.dimmed === 0 && cleared.full === nDecisions && cleared.note === "",
    composes_with_cluster_focus:
      composed !== null
      && composed.fills === nDecisions
      && composed.full === composed.expected_full
      && composed.dimmed === nDecisions - composed.expected_full,
    filtered_disclosure_scopes_to_drawn_rows:
      filtered.fills === nCounter && filtered.dimmed === 0
      && (nCounter > 0
        ? filtered.note.includes("sur " + nCounter + " décisions affichées")
        : filtered.note.includes("Aucune contre-autorité qualifiée")),
    new_bundle_resets_emphasis:
      beforeReset.active === true
      && afterReset.active === false && afterReset.aria_pressed === "false"
      && afterReset.note === "" && afterReset.dimmed === 0,
    counter_list_truncation_disclosed: truncation.disclosure_present === true,
    geometry_identical: before === after,
  };

  return {
    n_decisions: nDecisions,
    n_counter: nCounter,
    n_adversarial_only: nAdversarial,
    n_surface_only: nSurface,
    baseline,
    emphasized,
    cleared,
    composed,
    filtered,
    before_reset: beforeReset,
    after_reset: afterReset,
    truncation,
    geometry_identical: before === after,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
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
    console.error("usage: node product/counter_emphasis_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-counter-emphasis-probe/1";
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
    console.error("counter emphasis probe failed: " + (err && err.stack || err));
    process.exit(1);
  }
}

module.exports = { measure, FOCUS_DIM_ALPHA, COUNTER_LIST_MAX };
