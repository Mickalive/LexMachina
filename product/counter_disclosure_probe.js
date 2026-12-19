#!/usr/bin/env node
/* DOM-level probe: the answer's revealed counter-authorities are clickable.
 *
 *   node product/counter_disclosure_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §8: the sourced answer must "mention material counter-
 * authorities / exceptions surfaced by the adversarial pass" AND "provide
 * links / identifiers so the user can inspect the underlying decision".
 * The product now appends a deterministic counter-authority section to
 * answer.prose and lists the named decision ids in
 * answer.counter_authority_disclosure.decision_ids.  The page's answer panel
 * only linked answer.cited_decision_ids, so a disclosed counter-authority id
 * printed in that section was plain text.
 *
 * The probe drives the REAL page in product/dom_shim.js (which does not parse
 * the DOM, so anchors are read from the rendered #prose innerHTML exactly as
 * the page wrote them):
 *
 *   - the rendered #prose contains the disclosure section's ids verbatim;
 *   - every disclosed id that is a decision in the bundle is rendered as an
 *     anchor.cited-ref with data-id equal to that id;
 *   - cited ids remain linked (no regression);
 *   - opening a disclosed id (the anchor's own openCited handler) renders that
 *     decision into the detail panel, so the disclosure links into the same
 *     inspection surface as a cited source;
 *   - the bundle geometry is byte-identical throughout (display state only).
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve
 * claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

const ANCHOR_RE = /class="cited-ref"\s+data-id="([^"]+)"/g;

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: counter_disclosure_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier]))"
  );
}

function proseState(page) {
  const raw = page.evaluate(`(function(){
    const el=document.getElementById('prose');
    return JSON.stringify({
      prose_present: !!el,
      html: el ? String(el.innerHTML||'') : '',
    });
  })()`);
  const state = JSON.parse(raw);
  const ids = [];
  let m;
  ANCHOR_RE.lastIndex = 0;
  while ((m = ANCHOR_RE.exec(state.html)) !== null) ids.push(m[1]);
  return {
    prose_present: state.prose_present,
    html: state.html,
    anchor_ids: ids,
    n_anchors: ids.length,
  };
}

function detailState(page) {
  return JSON.parse(page.evaluate(`(function(){
    const el=document.getElementById('detail');
    return JSON.stringify({
      present: !!el,
      visible: el ? (String(el.style.display||'') !== 'none' && !!String(el.innerHTML||'').trim()) : false,
      html: el ? String(el.innerHTML||'') : '',
    });
  })()`));
}

function measure(options) {
  if (!options.bundle) throw new Error("counter_disclosure_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const answer = bundle.answer || {};
  const disclosure = answer.counter_authority_disclosure || {};
  const decisionIds = new Set((bundle.decisions || []).map(d => String(d.decision_id)));
  const disclosed = (disclosure.decision_ids || []).map(String)
    .filter(id => decisionIds.has(id));
  const cited = (answer.cited_decision_ids || []).map(String)
    .filter(id => decisionIds.has(id));

  const before = proseState(page);
  const geomBefore = geometry(page);

  const anchors = new Set(before.anchor_ids);
  const disclosedLinked = disclosed.filter(id => anchors.has(id));
  const citedLinked = cited.filter(id => anchors.has(id));
  // The disclosure ids are printed in the rendered prose (as anchor text or plain).
  const textMentions = disclosed.filter(id => before.html.includes(id));

  // Open the detail panel through the page's own handler.
  let opened = { present: false, visible: false, html: "" };
  if (disclosed.length) {
    page.evaluate(`openCited(${JSON.stringify(disclosed[0])});`);
    opened = detailState(page);
  }
  const geomAfter = geometry(page);

  const inequalities = {
    disclosure_present: !!disclosure.schema && Array.isArray(disclosure.decision_ids),
    has_disclosed_decision_ids: disclosed.length > 0,
    prose_mentions_disclosed_ids: disclosed.length > 0 && textMentions.length === disclosed.length,
    every_disclosed_id_is_linked: disclosed.length > 0 && disclosedLinked.length === disclosed.length,
    cited_ids_stay_linked: cited.every(id => anchors.has(id)),
    open_cited_opens_the_decision: !disclosed.length
      || (opened.visible && opened.html.includes(disclosed[0])),
    geometry_identical: geomBefore === geomAfter,
  };
  const allInvariants = Object.values(inequalities).every(Boolean);

  return {
    schema: "product-counter-disclosure-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    expected: { disclosed, cited },
    observed: {
      anchor_ids: before.anchor_ids,
      disclosed_linked: disclosedLinked,
      cited_linked: citedLinked,
      text_mentions_disclosed: textMentions.length,
      prose_head: before.html.slice(0, 260),
      detail_opened: opened.visible,
    },
    invariants: inequalities,
    all_invariants: allInvariants,
    geometry_identical: geomBefore === geomAfter,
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
module.exports = { measure, proseState, geometry };
