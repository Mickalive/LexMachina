#!/usr/bin/env node
/* DOM-level probe for the independent adversarial pass STATE disclosure
 * (FAST-MVP audit leg).
 *
 *   node product/adversarial_pass_state_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The independent adversarial pass runs after the provisional answer and its
 * outcome is published in ``provenance.adversarial_retrieval``.  The shipped
 * sidebar used to render a single static sentence for an empty panel ("La passe
 * contradictoire n’a trouvé aucune autorité nouvelle à ce stade.") regardless
 * of whether the pass was skipped (vacuous answer vocabulary), degraded (the
 * generative writer aborted / the independent route failed), partially failed,
 * run off-line (a fixture/cache pass with zero network requests), or genuinely
 * measured live.  An off-line or degraded pass rendered as "found nothing"
 * misstates a measurement gap as the absence of contrary authority (the v62
 * doctrine: an empty counter set can mean "not measured").
 *
 * The shipped page now publishes a state card (``#adversarialPassState``) above
 * the discovery list, read from the bundle's own published provenance:
 *   - unknown        : no provenance published (never claims "found nothing");
 *   - offline        : mode offline / 0 network, labelled not a live pass;
 *   - degraded       : degraded / writer abort, with code + "non mesuré";
 *   - skipped        : non-executed pass with its skip_reason;
 *   - partial_failure: failure count + first stage/error;
 *   - measured       : mode / requests / probes / candidates / new rows /
 *                      counter rows / never-seen rate from provenance.
 * Every state says an empty list does not prove no contrary authority exists,
 * and the state read never mutates rows, provenance, answer or geometry.
 *
 * This probe boots the UNMODIFIED shipped page through product/dom_shim.js.
 * It always runs deterministic synthetic states and, when given a real bundle,
 * also checks that bundle's own published state.  No legal-usefulness,
 * retrieval, frozen-bar or serve claim is made.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

const TAIL = "ne prouve pas l’absence d’autorité contraire";
const OLD_PHRASE = "n’a trouvé aucune autorité nouvelle";

function baseDecisions(withAdvRow) {
  const rows = [{
    decision_id: "row-plain", court: "BGER", language: "de", rank: 1, score: 0.9,
    provenance: {}, cluster_id: 0, x: 0, y: 0, counter_status: "none",
    channels: ["search"], snippet: "plain retrieval row",
    canonical_url: "https://example.com/row-plain", citation: "",
  }];
  if (withAdvRow) {
    rows.push({
      decision_id: "adv-1", court: "BGER", language: "fr", rank: 2, score: 0.5,
      provenance: {}, cluster_id: 0, x: 0.2, y: 0.1, counter_status: "none",
      channels: ["adversarial.exception"],
      snippet: "Extrait découvert par la passe contradictoire.",
      canonical_url: "https://example.com/adv-1", citation: "",
    });
  }
  return rows;
}

function synthBundle(prov, withAdvRow) {
  const provenance = {};
  if (prov !== null) provenance.adversarial_retrieval = prov;
  return {
    query: "adversarial pass state audit",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: [] },
    decisions: baseDecisions(withAdvRow),
    clusters: [{ cluster_id: 0, size: withAdvRow ? 2 : 1, label: "synthetic" }],
    relations: [],
    provenance,
  };
}

const CASES = [
  {
    key: "unknown",
    prov: null,
    expectState: "unknown",
    expect: ["état non publié", TAIL],
    forbid: ["MESURÉE", OLD_PHRASE],
  },
  {
    key: "offline",
    prov: {
      adversarial_status: "MEASURED", attempted: false, degraded: false,
      mode: "offline", probes: [], failures: [],
      request_summary: { network_calls: 0 }, n_candidates: 0, n_new_rows: 0,
    },
    expectState: "offline",
    expect: ["HORS LIGNE", "mode offline", "0 requête(s) réseau",
      "pas une passe contradictoire en direct", TAIL],
    forbid: ["data-state=\"measured\"", OLD_PHRASE],
  },
  {
    key: "degraded_writer_abort",
    prov: {
      adversarial_status: "DEGRADED_WRITER_ABORT",
      degradation_code: "e_EMISSION_WRITER_ABORT", degraded: true,
      attempted: true, failures: [], probes: [],
    },
    expectState: "degraded",
    expect: ["DÉGRADÉE", "écrivain génératif interrompu",
      "e_EMISSION_WRITER_ABORT", "« non mesuré »", TAIL],
    forbid: ["data-state=\"measured\"", OLD_PHRASE],
  },
  {
    key: "skipped",
    prov: {
      attempted: true, skipped: true,
      skip_reason: "vacuous_pass: the provisional answer carries no usable legal vocabulary",
      failures: [], probes: [],
    },
    expectState: "skipped",
    expect: ["NON EXÉCUTÉE", "vacuous_pass", "n’a pas exécuté de passe", TAIL],
    forbid: ["MESURÉE", OLD_PHRASE],
  },
  {
    key: "partial_failure",
    prov: {
      attempted: true, mode: "live", probes: [{ intent: "exception" }],
      failures: [{ stage: "adversarial", intent: "exception",
        error: "URLError: timed out" }],
      request_summary: { network_calls: 1 }, n_new_rows: 0,
    },
    expectState: "partial_failure",
    expect: ["ÉCHECS PARTIELS", "1 échec(s) enregistré(s)",
      "URLError: timed out", TAIL],
    forbid: ["MESURÉE", OLD_PHRASE],
  },
  {
    key: "measured_live",
    prov: {
      adversarial_status: "MEASURED", attempted: true, degraded: false,
      mode: "live", failures: [],
      probes: [{ intent: "exception" }, { intent: "minority" }],
      request_summary: { network_calls: 2 },
      n_candidates: 5, n_new_rows: 3, n_counter_rows: 1,
      pool_never_seen_rate: 0.4,
    },
    withAdvRow: true,
    expectState: "measured",
    expect: ["MESURÉE", "mode live", "2 requête(s) réseau", "2 sonde(s)",
      "5 candidat(s)", "3 nouvelle(s) ligne(s)", "1 ligne(s) contre",
      "taux jamais vu 0.4", TAIL],
    forbid: [OLD_PHRASE],
  },
  {
    key: "measured_live_zero",
    prov: {
      adversarial_status: "MEASURED", attempted: false, degraded: false,
      mode: "live", failures: [],
      probes: [{ intent: "exception" }],
      request_summary: { network_calls: 1 },
      n_candidates: 0, n_new_rows: 0,
    },
    expectState: "measured",
    expect: ["MESURÉE", "0 nouvelle(s) ligne(s)", "passe mesurée", TAIL],
    forbid: [OLD_PHRASE],
  },
];

function stateOfProv(prov) {
  if (!prov || typeof prov !== "object" || Array.isArray(prov)) return "unknown";
  const status = String(prov.adversarial_status || "");
  const failures = Array.isArray(prov.failures) ? prov.failures : [];
  const writerAbort = /ABORT/i.test(status)
    || /WRITER_ABORT/.test(String(prov.degradation_code || ""));
  const degraded = prov.degraded === true || /DEGRADED/i.test(status)
    || writerAbort
    || (typeof prov.error === "string" && prov.error.trim().length > 0);
  const skipped = prov.skipped === true;
  const mode = String(prov.mode || "");
  const nProbes = Array.isArray(prov.probes) ? prov.probes.length : null;
  const rawNet = prov.request_summary && prov.request_summary.network_calls;
  const net = (rawNet != null && rawNet !== "" && Number.isFinite(Number(rawNet)))
    ? Number(rawNet) : null;
  if (degraded) return "degraded";
  if (skipped) return "skipped";
  if (failures.length) return "partial_failure";
  if (mode === "offline" && (nProbes === 0 || net === 0)) return "offline";
  if (prov.attempted === true || status === "MEASURED"
    || (nProbes !== null && nProbes > 0)) return "measured";
  if (prov.attempted === false) return "measured_empty";
  return "measured";
}

function syntheticChecks(html) {
  const states = {};
  const invariants = {};
  for (const c of CASES) {
    const bundle = synthBundle(c.prov, !!c.withAdvRow);
    const beforeProv = JSON.stringify(bundle.provenance);
    const beforeRows = JSON.stringify(bundle.decisions);
    const beforeGeo = JSON.stringify(
      bundle.decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    );
    const page = createPage({ html, bundle, search: "" });
    page.runScripts();
    page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
    const advHtml = (page.registry.get("adversarialList").innerHTML) || "";
    const reported = page.evaluate("(function(){return adversarialPassState();})()");
    const okState = advHtml.indexOf('id="adversarialPassState"') !== -1
      && advHtml.indexOf('data-state="' + c.expectState + '"') !== -1
      && reported && reported.state === c.expectState;
    const okTokens = c.expect.every((t) => advHtml.indexOf(t) !== -1);
    const okForbid = (c.forbid || []).every((t) => advHtml.indexOf(t) === -1);
    const rowDisclosed = c.withAdvRow
      ? advHtml.indexOf('data-id="adv-1"') !== -1
      : advHtml.indexOf('data-id="adv-') === -1;
    const mutationFree = JSON.stringify(bundle.provenance) === beforeProv
      && JSON.stringify(bundle.decisions) === beforeRows
      && JSON.stringify(
        bundle.decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
      ) === beforeGeo;
    states[c.key] = {
      state: c.expectState,
      state_card_present: advHtml.indexOf('id="adversarialPassState"') !== -1,
      expected_state_matched: !!(reported && reported.state === c.expectState),
      expected_tokens_present: okTokens,
      forbidden_tokens_absent: okForbid,
      discovered_row_disclosure: rowDisclosed,
      bundle_unmutated: mutationFree,
    };
    invariants["state_" + c.key + "_disclosed"] = okState && okTokens && okForbid;
    invariants["state_" + c.key + "_rows_honest"] = rowDisclosed;
    invariants["state_" + c.key + "_mutation_free"] = mutationFree;
  }
  /* The degraded state that still carries a discovered row must show BOTH the
   * degradation warning and the discovered authority. */
  const both = synthBundle({
    adversarial_status: "DEGRADED_WRITER_ABORT", degraded: true,
    degradation_code: "e_EMISSION_WRITER_ABORT", attempted: true,
    failures: [], probes: [],
  }, true);
  const p2 = createPage({ html, bundle: both, search: "" });
  p2.runScripts();
  p2.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const bothHtml = (p2.registry.get("adversarialList").innerHTML) || "";
  invariants.degraded_state_keeps_discovered_rows =
    bothHtml.indexOf("DÉGRADÉE") !== -1
    && bothHtml.indexOf('data-id="adv-1"') !== -1;
  return { invariants, states };
}

function realChecks(bundle, html) {
  const page = createPage({ html, bundle, search: "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const advHtml = (page.registry.get("adversarialList").innerHTML) || "";
  const prov = bundle.provenance && bundle.provenance.adversarial_retrieval;
  const want = stateOfProv(prov);
  const reported = page.evaluate("(function(){return adversarialPassState();})()");
  const decisions = bundle.decisions || [];
  const discovered = decisions.filter((d) => Array.isArray(d.channels)
    && d.channels.some((c) => typeof c === "string" && c.startsWith("adversarial.")));
  const beforeRows = JSON.stringify(decisions);
  const beforeProv = JSON.stringify(bundle.provenance);
  const beforeGeo = JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const states = {
    expected_state: want,
    reported_state: reported && reported.state,
    state_card_present: advHtml.indexOf('id="adversarialPassState"') !== -1,
    state_matches_provenance: !!(reported && reported.state === want),
    tail_present: advHtml.indexOf(TAIL) !== -1,
    old_unqualified_claim_absent: advHtml.indexOf(OLD_PHRASE) === -1,
    n_discovered: discovered.length,
    discovered_named: discovered.every(
      (d) => advHtml.indexOf('data-id="' + d.decision_id + '"') !== -1),
    empty_state_named: discovered.length
      ? true : advHtml.indexOf("Aucune autorité découverte") !== -1,
    bundle_rows_identical: JSON.stringify(decisions) === beforeRows,
    bundle_provenance_identical: JSON.stringify(bundle.provenance) === beforeProv,
    geometry_identical: JSON.stringify(
      decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
    ) === beforeGeo,
  };
  const invariants = {
    real_state_matches_provenance:
      states.state_card_present && states.state_matches_provenance,
    real_state_does_not_overclaim:
      states.tail_present && states.old_unqualified_claim_absent,
    real_discovered_rows_named: states.discovered_named,
    real_empty_state_named: states.empty_state_named,
    real_no_bundle_mutation: states.bundle_rows_identical
      && states.bundle_provenance_identical && states.geometry_identical,
  };
  return { invariants, states };
}

function measure(opts) {
  const options = opts || {};
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const synthetic = syntheticChecks(html);
  const report = {
    probe: "adversarial_pass_state_probe/1",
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
    report.n_decisions = synthBundle(null, false).decisions.length;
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
module.exports = { measure, synthBundle, CASES };
