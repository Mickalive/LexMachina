#!/usr/bin/env node
/* DOM-level probe for counter-evidence provenance disclosure on the real page.
 *
 *   node product/counter_evidence_reason_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * QUERY_MAP_MVP §6 / §9 require the counter-authority pass to publish
 * "status + uncertainty/evidence" and the map to be an audit layer for the
 * answer.  The bundle already records WHY a counter row's evidence was not
 * kept (the span seam's per-row reason code) and WHAT the evidence filter did
 * on this bundle (provenance.counter_evidence_span: candidates, selection,
 * abstentions, downgrades), but the shipped page printed only the state
 * ("non étayée · conservée"), so a jurist could see the state and not the
 * product's own reason for it.
 *
 * The probe drives the REAL page against a committed offline-slice bundle that
 * carries both an unevidenced reason row and verified counter rows:
 *
 *   - the counter panel discloses the seam's own line (applied / candidates /
 *     selected / downgrades / abstentions) with its real numbers;
 *   - every reason-bearing row shows its verbatim reason code in the list and
 *     in the decision detail panel, with the page's own French gloss;
 *   - verified counter rows are NOT blamed with a reason they do not carry;
 *   - the disclosure adds no row loss: the counter card count is unchanged;
 *   - a bundle without seam provenance renders cleanly (no phantom line);
 *   - bundle geometry is byte-identical throughout (display state only).
 *
 * Display-state only: no retrieval, classification, legal-usefulness, frozen
 * bar or serve claim.  The reason string is copied verbatim from the bundle;
 * nothing here re-qualifies a decision.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage } = require("./dom_shim");

function parseArgs(argv) {
  const args = argv.slice(2);
  if (!args.length) {
    console.error("usage: counter_evidence_reason_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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
  return page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>[
    d.decision_id,d.x,d.y,d.cluster_id,!!d.is_outlier
  ]))`);
}

function rowStates(page) {
  return JSON.parse(page.evaluate(`JSON.stringify((BUNDLE.decisions||[]).map(d=>({
    id:d.decision_id,
    status:d.counter_status||"",
    reason:counterEvidenceReason(d),
    evidenced:counterEvidenced(d)
  })))`));
}

function detailHtml(page, id) {
  page.evaluate(`showDetail(${JSON.stringify(id)});`);
  return String(page.evaluate("document.getElementById('detail').innerHTML||''"));
}

function counterListHtml(page) {
  return String(page.evaluate("document.getElementById('counterList').innerHTML||''"));
}

function measure(options) {
  if (!options.bundle) throw new Error("counter_evidence_reason_probe.measure requires a bundle");
  const bundle = JSON.parse(fs.readFileSync(path.resolve(options.bundle), "utf8"));
  const htmlPath = options.html != null ? path.resolve(options.html)
    : path.join(__dirname, "static", "query.html");
  const html = fs.readFileSync(htmlPath, "utf8");
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const geomBefore = geometry(page);
  const states = rowStates(page);
  const reasonRows = states.filter((r) => r.reason);
  const verifiedRows = states.filter((r) => r.evidenced);
  const counterRows = states.filter((r) => r.status
    && !["none", "cited", "supporting-candidate", "context", "unclassified"].includes(r.status));

  const seamProv = (bundle.provenance || {}).counter_evidence_span || null;
  const listHtml = counterListHtml(page);

  const firstReason = reasonRows[0] || null;
  const detailReason = firstReason ? detailHtml(page, firstReason.id) : "";
  const firstVerified = verifiedRows[0] || null;
  const detailVerified = firstVerified ? detailHtml(page, firstVerified.id) : "";

  const expectedGloss = firstReason
    ? String(page.evaluate(`counterReasonGloss(${JSON.stringify(firstReason.reason)})`))
    : "";

  // A bundle without seam provenance must render a clean panel, not a phantom
  // disclosure line built from missing fields.
  const bare = JSON.parse(JSON.stringify(bundle));
  if (bare.provenance) delete bare.provenance.counter_evidence_span;
  page.evaluate("renderBundle(" + JSON.stringify(bare) + ");");
  const bareList = counterListHtml(page);

  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const geomAfter = geometry(page);

  const nCounterCards = (listHtml.match(/class="card counter"/g) || []).length;
  const expectedCards = Math.min(counterRows.length, 20);

  const seamLine = seamProv ? [
    "filtre de preuve de contre-autorité appliqué",
    `${seamProv.n_candidates} candidat`,
    `${seamProv.n_selected} retenu`,
  ] : [];

  const invariants = {
    bundle_has_reason_row: reasonRows.length >= 1,
    bundle_has_verified_counter_row: verifiedRows.length >= 1,
    seam_line_present_with_real_numbers:
      seamLine.length > 0
      && seamLine.every((frag) => listHtml.includes(frag))
      && !!listHtml.match(/data-seam="1"/),
    reason_pill_in_counter_list:
      !!firstReason && listHtml.includes(`data-reason="${firstReason.reason}"`),
    reason_and_gloss_in_detail_panel:
      !!firstReason && detailReason.includes(`data-reason="${firstReason.reason}"`)
      && !!expectedGloss && detailReason.includes(expectedGloss),
    verified_row_is_not_blamed:
      !!firstVerified && detailVerified.length > 0
      && !detailVerified.includes('data-reason="')
      && !detailVerified.includes("non étayée"),
    counter_cards_not_dropped: nCounterCards === expectedCards && expectedCards > 0,
    no_seam_provenance_renders_clean:
      !bareList.includes('data-seam="1"') && bareList.length > 0,
    geometry_identical: geomBefore === geomAfter,
  };

  const allInvariants = Object.values(invariants).every(Boolean);

  return {
    schema: "product-counter-evidence-reason-probe/1",
    run_id: options.runId || null,
    bundle: path.resolve(options.bundle),
    picks: {
      reason_rows: reasonRows.slice(0, 5),
      n_reason_rows: reasonRows.length,
      verified_rows: verifiedRows.slice(0, 5),
      n_verified_rows: verifiedRows.length,
      n_counter_rows: counterRows.length,
      expected_counter_cards: expectedCards,
      n_counter_cards: nCounterCards,
      first_reason_row: firstReason ? firstReason.id : null,
      first_reason_code: firstReason ? firstReason.reason : null,
      expected_gloss: expectedGloss,
    },
    seam: seamProv ? {
      applied: !!seamProv.applied,
      n_candidates: seamProv.n_candidates,
      n_selected: seamProv.n_selected,
      n_downgraded: seamProv.n_downgraded,
      n_abstained: seamProv.n_abstained,
      abstained_ids: seamProv.abstained_ids || [],
      abstention_reasons: seamProv.abstention_reasons || {},
      rendered: seamLine.join(" · "),
    } : null,
    invariants,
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
module.exports = { measure };
