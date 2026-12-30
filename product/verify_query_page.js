#!/usr/bin/env node
/* Offline DOM verification for product/static/query.html.
 *
 /*   node product/verify_query_page.js BUNDLE.json [DEEP_LINK_SEARCH] [HTML_PATH]
 *
 * Why this exists
 * ---------------
 * The accepted human-gate switch is adopted byte-identically and wired into the
 * product page.  Hook-string assertions prove the wiring text exists; this
 * script executes the real page scripts in a minimal DOM and proves the
 * behaviour that the owner gate depends on:
 *
 *   1. the page boots and mounts the toggle into the existing #toolbar;
 *   2. rendering a real query_result_bundle fills the baseline list with one row
 *      per decision (same bundle, no second retrieval);
 *   3. no network call is made by the page boot or by a view switch;
 *   4. toggling to the list hides the map, shows the list, and the product's own
 *      status (phase pill / counts) survives the harness writing #status.
 *   5. a deep link (?run_id=… / ?q=&n=) selects which run or question the page
 *      opens - the multi-question gate packet hands the owner one link per
 *      question, so the page has to honour it.
 *   6. the sourced answer is inspectable: every decision the answer cites is
 *      one click from the decision panel (inline id link, or the source chip
 *      when the model numbers its citations), and prose is escaped, never
 *      executed as markup.
 *   7. the independent adversarial pass is DISCOVERABLE and honestly labelled:
 *      every row its probes found is named in the sidebar with the channel that
 *      found it, one click opens it, the map filter isolates it, and the page
 *      states on every card that this is retrieval provenance and not a legal
 *      qualification.
 *   8. the retrieval provenance of the RESULT SET is visible and exact: the
 *      query variants that ran, how many searches each produced, the dedupe
 *      funnel and the candidate language/channel mix are rendered from
 *      bundle.provenance with no invented and no dropped number, and a bundle
 *      that publishes no provenance renders no provenance claim at all.
 *
 * It is a smoke test of the clickable slice, not a claim about legal usefulness.
 *
 * The DOM/script runtime itself lives in product/dom_shim.js (shared with the
 * session-export driver); the assertions and this output are unchanged.
 */
"use strict";

const fs = require("fs");
const { createPage, HTML_PATH } = require("./dom_shim");

const bundlePath = process.argv[2];
if (!bundlePath) {
  console.error("usage: node product/verify_query_page.js BUNDLE.json");
  process.exit(2);
}

const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
/* Optional page override, used ONLY by the product's own discrimination
 * controls (product/tests/test_adversarial_discovery_ui.py) to run this same
 * behavioural contract against a mutated page.  A real check reads the shipped
 * page. */
const html = fs.readFileSync(process.argv[4] || HTML_PATH, "utf8");
/* Optional deep link (?q=&n=&run_id=), the per-question link the gate packet
 * hands the owner.  With one, the page is EXPECTED to ask the server for that
 * run: "no network call" only holds for the plain, deep-link-free boot. */
const search = process.argv[3] || "";
const deepLinkRun = /[?&]run_id=([^&]+)/.exec(search);

const assertions = [];
function check(condition, label) { assertions.push({ ok: !!condition, label }); }
/* Same escaping the page applies to relation targets, so the assertion cannot
 * pass by accident on a differently-escaped substring.  Byte-for-byte the
 * page's own esc() (product/static/query.html): `& < > " '`, with the
 * apostrophe as `&#39;` — a mismatch here silently fails every assertion over
 * French text containing "d'habitation". */
function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

let page;
try {
  page = createPage({ html, bundle, search });
  const inlineCount = page.runScripts();
  check(inlineCount >= 1, "query.html exposes an inline page script");
} catch (err) {
  console.error("page failed to boot: " + err.message);
  process.exit(1);
}

const documentShim = page.documentShim;
const fetchCalls = page.fetchCalls;

const toggle = documentShim.getElementById("lexViewToggle");
const toolbar = documentShim.getElementById("toolbar");
check(!!toggle, "boot mounts #lexViewToggle");
check(!!toggle && toolbar.childNodes[0] === toggle, "toggle is the first child of #toolbar");
check(!!documentShim.getElementById("lexSessionExport"), "boot mounts the session export button");

/* Render the real bundle the way a completed query does. */
page.evaluate("renderBundle(__TEST_BUNDLE__);");

/* Cluster cards are the map's navigation controls, not static captions: the
 * MVP §7 label must be actionable.  Rendered as native <button>s with
 * aria-pressed; focusing dims (never deletes) the other points; a clear
 * control and the toggle restore the full map.  Guards on clusters.length so a
 * minimal bundle without clusters is not failed by an absent feature. */
const clusterDefs = bundle.clusters || [];
if (clusterDefs.length) {
  const clusterList = documentShim.getElementById("clusterList");
  const initialClusters = clusterList.innerHTML || "";
  check(initialClusters.indexOf('class="card cluster"') !== -1,
        "cluster list renders actionable cluster cards");
  check(initialClusters.indexOf('aria-pressed="false"') !== -1,
        "cluster cards publish their unpressed state");
  const focusId = Number(clusterDefs[0].cluster_id);
  page.evaluate("focusCluster(" + focusId + ");");
  const focusedClusters = clusterList.innerHTML || "";
  check(focusedClusters.indexOf('aria-pressed="true"') !== -1,
        "clicking a cluster focuses that branch on the map");
  check(focusedClusters.indexOf('class="clear-focus"') !== -1,
        "a focused map offers a clear-focus control");
  check(focusedClusters.indexOf('data-cluster-members="') !== -1,
        "focused cluster lists its member decisions");
  const firstMemberIds = Array.isArray(clusterDefs[0].member_ids) ? clusterDefs[0].member_ids : [];
  if (firstMemberIds.length) {
    check(/data-member-id="/.test(focusedClusters),
          "cluster member rows are clickable decision links");
  }
  check(page.evaluate("focusActive()") === true,
        "cluster focus state is active after selection");
  page.evaluate("resetClusterFocus();");
  check(page.evaluate("focusActive()") === false,
        "clear-focus returns the map to all clusters");
  check((clusterList.innerHTML || "").indexOf('aria-pressed="true"') === -1,
        "no cluster stays pressed after the clear control");
  check((clusterList.innerHTML || "").indexOf('data-cluster-members="') === -1,
        "clearing focus removes the member list");
}

const listEl = documentShim.getElementById("lexListView");
const mapEl = documentShim.getElementById("mapWrap");
const statusEl = documentShim.getElementById("status");

check(listEl.hidden === true, "list starts hidden (map is the first paint)");
check(mapEl.hidden === false, "map is visible on boot");
check((documentShim.getElementById("contentCoverage").innerHTML || "").indexOf("Couverture locale") !== -1,
      "map discloses how many points are locally inspectable");
if (!deepLinkRun) {
  check(fetchCalls.length === 0, "rendering a bundle made no network call");
}

/* Switch to the conventional list, the way the owner will. */
toggle.click();

setTimeout(async () => {
  const html = listEl.innerHTML;
  const rows = (html.match(/class="lex-row"/g) || []).length;
  const controller = page.evaluate("__LEX_GATE_SWITCH__.controller");
  const statusAfter = statusEl.innerHTML;

  check(controller.viewMode === "list", "controller reports the list view");
  check(rows === bundle.decisions.length,
        "baseline renders one row per decision (" + rows + "/" + bundle.decisions.length + ")");
  check(html.indexOf("cluster") === -1, "baseline shows no cluster information");
  check(html.indexOf('class="lex-source"') !== -1, "baseline links every row to its source");
  check(listEl.hidden === false, "list is shown after the toggle");
  check(mapEl.hidden === true, "map is hidden after the toggle");
  if (!deepLinkRun) {
    check(fetchCalls.length === 0, "boot and view switch made no network call");
  }
  check(statusAfter.indexOf("Prêt.") !== -1,
        "product status survives the switch writing #status (" + JSON.stringify(statusAfter) + ")");
  check(statusAfter.indexOf("vue liste") !== -1,
        "view indicator survives the product status re-render");

  /* 5. clicking a decision that carries typed citation edges shows them.
   *    Audit F3 of cycle 38779139471 recorded that the map's relation
   *    affordance was empty for every unhydrated query; this asserts the
   *    recovered edges actually reach the researcher, with their direction. */
  const related = (bundle.relations || [])[0];
  if (related) {
    const endpoint = related.source;
    page.evaluate("showDetail(__TEST_BUNDLE__.relations[0].source);");
    const detailHtml = documentShim.getElementById("detail").innerHTML;
    const other = related.source === endpoint ? related.target : related.source;
    check(detailHtml.indexOf("Relations") !== -1,
          "detail panel lists relations for a clicked decision");
    check(detailHtml.indexOf(esc(other)) !== -1,
          "detail panel names the related decision (" + other + ")");
    check(detailHtml.indexOf("cite") !== -1 || detailHtml.indexOf("cité par") !== -1,
          "detail panel states the citation direction");
  } else {
    check(true, "bundle carries no relation row (nothing to exercise)");
  }

  /* 6. The canvas map itself.  Advisory A2 of cycle 38785927063: the shim
   *    stubbed every <select>'s value as "", so filtered() saw langFilter !==
   *    "all", returned [], and draw() drew nothing — the harness certified a
   *    clickable map it could not reach.  These assertions exercise draw() and
   *    the canvas click handler for real. */
  const drawn = page.evaluate("(function(){ draw(); return PTS.length; })()");
  check(drawn === bundle.decisions.length,
        "map draws one canvas point per decision (" + drawn + "/" + bundle.decisions.length + ")");

  const clicked = page.evaluate(
    "(function(){" +
    "  const p = PTS[0]; if (!p) return null;" +
    "  const r = cv.getBoundingClientRect();" +
    "  cv.onclick({ clientX: r.left + p._px, clientY: r.top + p._py });" +
    "  return { id: p.decision_id, cx: p._px, cy: p._py };" +
    "})()");
  const detailHtml = documentShim.getElementById("detail").innerHTML;
  check(!!clicked && detailHtml.indexOf(esc(clicked.id)) !== -1,
        "clicking a drawn point opens its decision (" + (clicked && clicked.id) + ")");
  check(!!clicked && detailHtml.indexOf("Ouvrir la source") !== -1,
        "the clicked point's panel carries the source link");

  /* 6c. The keyboard path gives a jurist without a mouse the SAME affordances
   *    hover and click give (FAST-MVP map accessibility): the canvas is a
   *    keyboard stop, ArrowRight focuses the first drawn point and previews it
   *    with the same card, Enter opens the same decision panel a click opens,
   *    and Escape unwinds one layer at a time.  Driven through the shim's
   *    dispatchEvent against the page's OWN keydown wiring — behaviour, not
   *    markup presence. */
  /* `html` inside this callback is the LIST view's innerHTML (shadowed above);
   * the shipped page markup is page.html. */
  check(/<canvas id="cv" tabindex="0"/.test(page.html),
        "the map canvas is a keyboard stop (tabindex)");
  const kbCard = documentShim.getElementById("tooltip");
  documentShim.getElementById("cv").dispatchEvent("keydown", { key: "ArrowRight" });
  const kbFirst = {
    kb: page.evaluate("KB_ID"),
    first: page.evaluate("PTS[0] && PTS[0].decision_id"),
    visible: (kbCard.style.display || "none") === "block",
    html: kbCard.innerHTML || "",
  };
  check(kbFirst.kb != null && kbFirst.kb === kbFirst.first && kbFirst.visible === true
        && kbFirst.html.indexOf(String(kbFirst.first)) !== -1,
        "ArrowRight focuses the first drawn point and previews it (" + kbFirst.kb + ")");
  documentShim.getElementById("cv").dispatchEvent("keydown", { key: "Enter" });
  const kbDetail = documentShim.getElementById("detail").innerHTML;
  check(page.evaluate("SELECTED_ID") === kbFirst.kb
        && kbDetail.indexOf(esc(kbFirst.kb)) !== -1
        && kbDetail.indexOf("Ouvrir la source") !== -1,
        "Enter opens the same decision panel a click opens (" + kbFirst.kb + ")");
  documentShim.getElementById("cv").dispatchEvent("keydown", { key: "Escape" });
  documentShim.getElementById("cv").dispatchEvent("keydown", { key: "Escape" });
  check(page.evaluate("KB_ID") === null
        && (documentShim.getElementById("detail").style.display || "none") === "none"
        && (kbCard.style.display || "none") === "none",
        "Escape unwinds the keyboard layers (open panel first, then the focus card)");

  /* 6b. A reference-only point (citation / leading-case shell) must say so.
   *     The committed business-judgment-rule bundle of run 40227581597 put 13
   *     such rows on the map with no excerpt; a silent empty panel made them
   *     look like unreadable decisions.  Exercise the real page predicate. */
  const pointerRow = (bundle.decisions || []).find((d) =>
    !String(d.full_text || "").trim() && !String(d.regeste || "").trim() &&
    !String(d.snippet || "").trim() && !String(d.title || "").trim());
  if (pointerRow) {
    page.evaluate("showDetail(" + JSON.stringify(pointerRow.decision_id) + ");");
    const ptrDetail = documentShim.getElementById("detail").innerHTML;
    check(ptrDetail.indexOf("Référence seule") !== -1,
          "reference-only row is labelled in the detail panel (" + pointerRow.decision_id + ")");
    check(ptrDetail.indexOf("Ouvrir la source") !== -1,
          "reference-only row still opens its public source");
  } else {
    check(true, "bundle carries no reference-only row (nothing to exercise)");
  }

  /* 7. Deep links.  The gate packet hands the owner one link per question
   *    (?q=&n= runs it, ?run_id= opens the bundle that was verified at run time).
   *    A page that ignores them makes a three-question ceremony three retypings,
   *    and makes the verified bundle unreachable, so the parse itself is
   *    asserted against the real page code, not against a reconstruction. */
  const deepLink = page.evaluate(
    "(function(){ try {" +
    "  var p = new URLSearchParams('?q=R%C3%A9siliation%20test&n=250&run_id=abc123');" +
    "  return { q: p.get('q'), n: p.get('n'), run_id: p.get('run_id'), missing: p.get('nope') };" +
    "} catch (e) { return { error: String(e) }; } })()");
  check(deepLink.q === "Résiliation test" && deepLink.n === "250" && deepLink.run_id === "abc123"
        && deepLink.missing === null,
        "the page's deep-link parameters parse (q, n, run_id)");
  check(page.evaluate("typeof boot") === "function",
        "the page boots through a deep-link aware entry point");
  check(page.evaluate("(function(){ return __LEX_GATE_SWITCH__ && "
        + "typeof __LEX_GATE_SWITCH__.controller.exportDraft === 'function'; })()"),
        "the export seam still exists after the deep-link boot path");
  if (deepLinkRun) {
    /* The packet link must ask the server for THAT run - a deep link that
     * silently re-retrieves would show the jurist a bundle nobody verified. */
    await page.evaluate("__LEX_BOOT_PROMISE__");
    const asked = fetchCalls.map(String);
    check(asked.some((u) => u.indexOf("/api/query/status?run_id=" + decodeURIComponent(deepLinkRun[1])) !== -1),
          "a ?run_id= link resumes exactly that run (" + decodeURIComponent(deepLinkRun[1]) + ")");
    check(asked.every((u) => u.indexOf("/api/query/start") === -1),
          "a ?run_id= link does not re-retrieve a new run");
  }

  /* 8. v55 render-truth: the ring/pill state the EVIDENCE, not the status
   *    alone.  The served packet carries counter rows whose counter_evidence
   *    is empty and whose counter_evidence_verified is ABSENT (never false);
   *    the page must render those as an explicitly marked unevidenced state,
   *    never as a confident counter ring/pill, and the owner card must state
   *    how many of the session's counter rows are unevidenced.  The two
   *    synthetic rows below reproduce the served packet's exact shape. */
  const synth = {
    query: "synthetic", query_variants: [],
    answer: {status: "ready", prose: "", cited_decision_ids: []},
    decisions: [
      {decision_id: "evidenced-1", court: "BGER", language: "de", rank: 1, score: 1.0,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0,
       counter_status: "candidate-limiting", counter_evidence: "Die Ausnahme greift nur eng.",
       counter_evidence_verified: true, canonical_url: "https://example.com/1", citation: ""},
      {decision_id: "unevidenced-1", court: "BGER", language: "de", rank: 2, score: 0.9,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0.1, y: 0.1,
       counter_status: "candidate-contrary", counter_evidence: "", counter_uncertainty: 0.95,
       canonical_url: "https://example.com/2", citation: ""}
    ],
    clusters: [{cluster_id: 0, size: 2, label: "synthetic"}],
    relations: [],
    provenance: {}
  };
  page.evaluate("renderBundle(" + JSON.stringify(synth) + ");");
  const pred = page.evaluate("(function(){"
    + "var ev = " + JSON.stringify(synth) + ".decisions[0],"
    + " un = " + JSON.stringify(synth) + ".decisions[1];"
    + "return {evIsCounter: isCounter(ev), evEvidenced: counterEvidenced(ev),"
    + "        unIsCounter: isCounter(un), unEvidenced: counterEvidenced(un)};"
    + "})()");
  check(pred.evIsCounter === true && pred.evEvidenced === true,
        "an evidenced counter row predicates as a confident counter");
  check(pred.unIsCounter === true,
        "an unevidenced row stays a counter row (visibility preserved)");
  check(pred.unEvidenced === false,
        "an unevidenced row is never an evidenced counter");

  page.evaluate("showDetail('unevidenced-1');");
  let synthDetailHtml = documentShim.getElementById("detail").innerHTML;
  check(synthDetailHtml.indexOf("non étayée · conservée pour visibilité") !== -1,
        "unevidenced detail panel carries the explicit unevidenced pill");
  check(synthDetailHtml.indexOf("Contre-autorité non étayée") !== -1,
        "unevidenced detail panel states the missing evidence, not silence");
  check(synthDetailHtml.indexOf("0.95") !== -1,
        "unevidenced detail panel discloses its uncertainty");
  check(synthDetailHtml.indexOf('pill red') === -1,
        "unevidenced detail panel never carries the confident red pill");

  page.evaluate("showDetail('evidenced-1');");
  synthDetailHtml = documentShim.getElementById("detail").innerHTML;
  check(synthDetailHtml.indexOf('pill red') !== -1 && synthDetailHtml.indexOf("candidate-limiting") !== -1,
        "evidenced detail panel keeps the red status pill");
  check(synthDetailHtml.indexOf("Élément contraire") !== -1
        && synthDetailHtml.indexOf("Die Ausnahme greift nur eng.") !== -1,
        "evidenced detail panel shows the verbatim evidence");

  const counterHtml = documentShim.getElementById("counterList").innerHTML;
  check(counterHtml.indexOf("2 contre-autorités · 1 non étayée (conservée pour visibilité)") !== -1,
        "owner card states the unevidenced count of the session");
  check(counterHtml.indexOf("non étayée · conservée pour visibilité") !== -1,
        "unevidenced sidebar card is explicitly marked");

  const filterEl = documentShim.getElementById("counterFilter");
  filterEl.value = "counter";
  const visibleToCounterFilter = page.evaluate("(function(){ draw(); return PTS.length; })()");
  check(visibleToCounterFilter === 2,
        "the counter filter keeps unevidenced rows visible (" + visibleToCounterFilter + "/2)");
  filterEl.value = "all";

  /* The bundle actually handed to the owner must disclose its unevidenced
   * counter rows: count them from the data IN THE PAGE (the predicates are
   * the page's own), then require the card to state the same number.  A
   * bundle with none simply has nothing to disclose. */
  const realUnevid = page.evaluate("(function(){"
    + "return (__TEST_BUNDLE__.decisions || []).filter(function (d) {"
    + "  return isCounter(d) && !counterEvidenced(d); }).length; })()");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const realCounterHtml = documentShim.getElementById("counterList").innerHTML;
  if (realUnevid) {
    check(realCounterHtml.indexOf(realUnevid + " non étayée") !== -1,
          "owner card states the unevidenced count of the served bundle ("
          + realUnevid + " non étayées)");
    check(realCounterHtml.indexOf("conservée pour visibilité") !== -1,
          "served bundle's unevidenced rows are explicitly marked");
  } else {
    check(true, "served bundle carries no unevidenced counter row (nothing to disclose)");
  }

  /* 9. The sourced answer is INSPECTABLE, not a wall of text (QUERY_MAP_MVP
   *    §8: "provide links / identifiers so the user can inspect the underlying
   *    decision").  Two independent routes are checked against the real page
   *    code: an id the prose spells out becomes an inline link, and an id it
   *    never spells out (a model that numbers its citations) still appears as
   *    a clickable source chip.  Then the link target is executed, so the
   *    assertion is behaviour, not markup presence. */
  const citedIds = (bundle.answer && bundle.answer.cited_decision_ids) || [];
  if (citedIds.length) {
    const realProse = documentShim.getElementById("prose").innerHTML;
    const realMeta = documentShim.getElementById("answerMeta").innerHTML;
    const unreachable = citedIds.filter(
      (id) => realProse.indexOf('data-id="' + esc(id) + '"') === -1 &&
              realMeta.indexOf('data-id="' + esc(id) + '"') === -1);
    check(unreachable.length === 0,
          "every decision the answer cites is reachable from the answer panel ("
          + citedIds.length + " cited, " + unreachable.length + " unreachable)");
    page.evaluate("openCited(" + JSON.stringify(citedIds[0]) + ")");
    const citedDetail = documentShim.getElementById("detail").innerHTML;
    check(citedDetail.indexOf(esc(citedIds[0])) !== -1,
          "opening a cited source opens that decision (" + citedIds[0] + ")");
    check(citedDetail.indexOf("Ouvrir la source") !== -1,
          "the cited decision's panel carries its source link");
  } else {
    check(true, "bundle answer cites no decision (nothing to link)");
  }

  /* Hostile prose must never become markup: the linker escapes the text it
   * does not recognise, links only the exact cited ids, and cannot nest an
   * anchor inside an anchor. */
  const ansSynth = {
    query: "answer-link", query_variants: [],
    answer: {
      status: "ready", method: "synthetic", model: "none",
      prose: "Zu bge_ANS_1 siehe <script>alert(1)</script>; bge_ANS_1 nochmals.",
      cited_decision_ids: ["bge_ANS_1", "bge_ANS_2_NOT_IN_PROSE"],
    },
    decisions: [
      {decision_id: "bge_ANS_1", court: "BGER", language: "de", rank: 1, score: 1.0,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0, counter_status: "none",
       canonical_url: "https://mcp.opencaselaw.ch/d/1", citation: ""},
      {decision_id: "bge_ANS_2_NOT_IN_PROSE", court: "BGER", language: "de", rank: 2,
       score: 0.9, provenance: {}, snippet: "s", cluster_id: 0, x: 0.1, y: 0.1,
       counter_status: "none", canonical_url: "https://mcp.opencaselaw.ch/d/2", citation: ""},
    ],
    clusters: [{cluster_id: 0, size: 2, label: "synthetic"}],
    relations: [],
    provenance: {},
  };
  page.evaluate("renderBundle(" + JSON.stringify(ansSynth) + ");");
  const hostileProse = documentShim.getElementById("prose").innerHTML;
  const hostileMeta = documentShim.getElementById("answerMeta").innerHTML;
  check(hostileProse.indexOf("<script>") === -1,
        "answer prose is escaped: injected markup never reaches the DOM");
  check(hostileProse.indexOf("&lt;script&gt;") !== -1,
        "the hostile markup survives as visible, readable text");
  const inlineLinks = (hostileProse.match(/class="cited-ref"/g) || []).length;
  check(inlineLinks === 2,
        "each occurrence of a cited id in the prose becomes its own link (" + inlineLinks + "/2)");
  check(hostileProse.indexOf("<a class=\"cited-ref\" data-id=\"bge_ANS_1\"") !== -1,
        "the inline link carries the decision id as its data-id");
  check(hostileMeta.indexOf('data-id="bge_ANS_2_NOT_IN_PROSE"') !== -1,
        "a cited id the prose never spells out is still a clickable source chip");
  page.evaluate("openCited('bge_ANS_2_NOT_IN_PROSE');");
  const chipDetail = documentShim.getElementById("detail").innerHTML;
  check(chipDetail.indexOf("bge_ANS_2_NOT_IN_PROSE") !== -1,
        "clicking a source chip opens its decision");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  /* 10. The independent adversarial pass is the half of the product a ranked
   *    list cannot show, and before cycle 39063665073 it was invisible: the
   *    frozen reviewer legitimately abstains without verbatim evidence, so a
   *    live session reported "aucune contre-autorité qualifiée" right after
   *    the pass had ADMITTED new authorities through its contrary / exception /
   *    minority / older-line probes.  These assertions run the page's own
   *    predicates over the bundle it is actually given, so the panel cannot
   *    quietly under-report what the pass found.
   *
   *    The label ceiling is asserted as hard as the discovery: discovery is
   *    provenance, never a counter qualification. */
  const discovered = page.evaluate("(function(){"
    + "return (__TEST_BUNDLE__.decisions || []).filter(isAdversarial)"
    + "  .map(function (d) { return { id: d.decision_id, channels: advChannels(d),"
    + "    isCounter: isCounter(d), evidenced: counterEvidenced(d) }; });})()");
  const advHtml = documentShim.getElementById("adversarialList").innerHTML;
  if (discovered.length) {
    const missing = discovered.filter(
      (r) => advHtml.indexOf('data-id="' + esc(r.id) + '"') === -1);
    check(missing.length === 0,
          "every authority the adversarial pass found is named in the sidebar ("
          + discovered.length + " found, " + missing.length + " unnamed)");
    const unnamedChannels = discovered.filter(
      (r) => r.channels.every((c) => advHtml.indexOf(esc(c)) === -1));
    check(unnamedChannels.length === 0,
          "each discovered authority names the probe channel that found it");
    check(advHtml.indexOf("marqueur de provenance de recherche, pas une qualification juridique") !== -1,
          "the discovery panel states that the marker is provenance, not a legal qualification");
    /* The label "découverte seule" belongs to a discovered row that is NOT a
     * counter (``isCounter`` false): such a row carries only discovery
     * provenance and must never be presented as a counter qualification. A
     * discovered row that IS a counter is labelled by its evidence state
     * instead - an unevidenced counter renders "non étayée · conservée pour
     * visibilité", an evidenced one "qualifiée et étayée" - so the
     * "découverte seule" string is correctly absent for it. The previous form
     * ("the string is present OR every discovered row is evidenced") therefore
     * failed a bundle whose discovered rows are all unevidenced COUNTERS: the
     * page was right and the assertion was wrong. Scope the requirement to the
     * rows it actually describes, so a bundle with no unqualified discovery is
     * not failed for a label it never owed. */
    const unqualified = discovered.filter((r) => !r.isCounter);
    check(unqualified.length === 0 || advHtml.indexOf("découverte seule") !== -1,
          "an unqualified discovery is labelled as a discovery only");

    /* Clicking it opens the decision, and the panel says how it was found. */
    page.evaluate("openDiscovered(" + JSON.stringify(discovered[0].id) + ");");
    const discDetail = documentShim.getElementById("detail").innerHTML;
    check(discDetail.indexOf(esc(discovered[0].id)) !== -1,
          "opening a discovered authority shows its decision (" + discovered[0].id + ")");
    check(discDetail.indexOf("Passe contradictoire indépendante") !== -1
          && discDetail.indexOf("marqueur indique comment la décision a été retrouvée") !== -1,
          "the discovered decision's panel discloses its discovery provenance");
    if (!discovered[0].isCounter) {
      check(discDetail.indexOf('pill red') === -1 && discDetail.indexOf('pill amber') === -1,
            "a discovery is never rendered as a counter qualification");
    }

    /* The map filter isolates exactly the discovered rows, no more, no less. */
    const cfEl = documentShim.getElementById("counterFilter");
    cfEl.value = "adversarial";
    const shown = page.evaluate("(function(){ draw(); return PTS.length; })()");
    const allDiscovered = page.evaluate(
      "(function(){ return PTS.every(isAdversarial); })()");
    check(shown === discovered.length && allDiscovered === true,
          "the 'passe contradictoire' filter isolates exactly the discovered rows ("
          + shown + "/" + discovered.length + ")");
    cfEl.value = "all";
    page.evaluate("draw();");
  } else {
    check(advHtml.indexOf("n’a trouvé aucune autorité nouvelle") !== -1,
          "a bundle with no adversarial finding says so instead of inventing one");
    check(true, "bundle carries no adversarially discovered authority (nothing to list)");
  }

  /* Discovery must never manufacture a counter claim: a row the probes found
   * and nobody qualified stays out of the counter filter and out of the
   * counter sidebar, while remaining on the map and listed as a discovery. */
  const discSynth = {
    query: "discovery", query_variants: [],
    answer: {status: "ready", prose: "", cited_decision_ids: []},
    decisions: [
      {decision_id: "disc-only", court: "BGER", language: "de", rank: 1, score: 0.9,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0, counter_status: "none",
       channels: ["adversarial.minority"], canonical_url: "https://example.com/d1", citation: ""},
      {decision_id: "disc-qualified", court: "BGER", language: "fr", rank: 2, score: 0.8,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0.1, y: 0.1,
       counter_status: "candidate-limiting", counter_evidence: "La réserve est expresse.",
       counter_evidence_verified: true, channels: ["adversarial.contrary"],
       canonical_url: "https://example.com/d2", citation: ""},
      {decision_id: "plain-row", court: "BGE", language: "it", rank: 3, score: 0.7,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0.2, y: 0.2, counter_status: "none",
       channels: ["search"], canonical_url: "https://example.com/p", citation: ""},
    ],
    clusters: [{cluster_id: 0, size: 3, label: "synthetic"}],
    relations: [],
    provenance: {},
  };
  page.evaluate("renderBundle(" + JSON.stringify(discSynth) + ");");
  const discPred = page.evaluate("(function(){ var b = " + JSON.stringify(discSynth) + ";"
    + "var only = b.decisions[0], qual = b.decisions[1], plain = b.decisions[2];"
    + "return { onlyDiscovered: isAdversarial(only), onlyCounter: isCounter(only),"
    + "  onlyChannels: advChannels(only), qualBoth: isAdversarial(qual) && counterEvidenced(qual),"
    + "  plainDiscovered: isAdversarial(plain), plainCounter: isCounter(plain) }; })()");
  check(discPred.onlyDiscovered === true && discPred.onlyChannels[0] === "minority",
        "an adversarial channel row predicates as discovered (channel: minority)");
  check(discPred.onlyCounter === false && discPred.qualBoth === true,
        "discovery never manufactures a counter claim, and never hides a qualified one");
  check(discPred.plainDiscovered === false && discPred.plainCounter === false,
        "an ordinary ranked retrieval row is not presented as a discovery");

  const discHtml = documentShim.getElementById("adversarialList").innerHTML;
  const counterHtmlDisc = documentShim.getElementById("counterList").innerHTML;
  check(discHtml.indexOf('data-id="disc-only"') !== -1
        && discHtml.indexOf('data-id="disc-qualified"') !== -1,
        "the discovery panel lists both discovered rows");
  check(discHtml.indexOf('data-id="plain-row"') === -1
        && counterHtmlDisc.indexOf('data-id="plain-row"') === -1,
        "an ordinary retrieval row appears in neither the discovery nor the counter panel");
  check(counterHtmlDisc.indexOf('data-id="disc-only"') === -1,
        "an unqualified discovery is NOT listed as a counter-authority");
  check(discHtml.indexOf("qualifiée et étayée") !== -1,
        "a discovered AND qualified row states both facts");

  /* --- relation-channel disclosure -----------------------------------------
   * MVP section 7 asks for citation/relation edges "available on selection". A
   * bundle with zero edges used to render no Relations line at all, which a
   * jurist cannot distinguish from a broken feature. The page must therefore
   * state the channel state WITH its measured counts, and must stay silent when
   * the bundle carries no channel field rather than guessing. */
  const chanHtml = documentShim.getElementById("relationChannel").innerHTML;
  check(chanHtml === "",
        "a bundle without a published channel state renders no relation claim");

  const chanSynth = JSON.parse(JSON.stringify(discSynth));
  chanSynth.provenance = {relations_provenance: {
    channel_state: "EMPTY_NO_SHARED_AUTHORITY",
    channel: {state: "EMPTY_NO_SHARED_AUTHORITY", n_relations: 0, measured: {
      n_decisions: 3, n_rows_with_citation: 2, n_distinct_references: 2,
      n_pairs_sharing_citation: 0, n_rows_in_a_shared_pair: 0, shared_reference_sample: []}},
    channel_after_hydration: {state: "EMPTY_NO_SHARED_AUTHORITY", n_relations: 0, measured: {
      n_decisions: 3, n_rows_with_citation: 3, phase: "after_hydration"}},
    relations_added_by_hydration: 0}};
  page.evaluate("renderBundle(" + JSON.stringify(chanSynth) + ");");
  const chanText = documentShim.getElementById("relationChannel").innerHTML;
  check(chanText.indexOf("Aucune arête de relation") !== -1
        && chanText.indexOf("3 des 3") !== -1,
        "an empty relation channel is stated on the map with its measured counts");
  check(chanText.indexOf("après hydratation") !== -1,
        "the post-hydration measurement is labelled as such, not as the map-build one");
  const detailChan = page.evaluate("(function(){ showDetail('plain-row');"
    + "return document.getElementById('detail').innerHTML; })()");
  check(detailChan.indexOf("Relations") !== -1
        && detailChan.indexOf("Aucune arête de relation") !== -1,
        "the decision detail states the channel state instead of omitting the section");
  /* Non-vacuity: the panel must be driven by the published measurement, not by a
   * hard-coded empty string. A bundle whose channel IS populated must say so. */
  const chanPop = JSON.parse(JSON.stringify(chanSynth));
  chanPop.relations = [{source: "plain-row", target: "disc-only",
                        kind: "shared_citation", shared: ["BGE 1 II 1"]}];
  chanPop.provenance.relations_provenance.channel_after_hydration =
    {state: "POPULATED", n_relations: 1, measured: {n_decisions: 3, n_rows_with_citation: 3}};
  chanPop.provenance.relations_provenance.relations_added_by_hydration = 1;
  page.evaluate("renderBundle(" + JSON.stringify(chanPop) + ");");
  const popText = documentShim.getElementById("relationChannel").innerHTML;
  check(popText.indexOf("arête") !== -1 && popText.indexOf("+1") !== -1,
        "a populated channel reports its edge count and what hydration added");
  /* A shared_citation edge is symmetric: BOTH endpoints cite the named
   * authority. The detail panel must state that in French ("cite en commun")
   * and name the shared authority - never print the raw machine token in a
   * jurist-facing panel. Found by the offline slice 20261018T095123Z: the
   * petty-theft-dismissal and corporate-criminal-liability bundles carry only
   * shared_citation edges and failed "detail panel states the citation
   * direction" because the fallback line was "↔ X · shared_citation". */
  const sharedDetail = page.evaluate("(function(){ showDetail('plain-row');"
    + "return document.getElementById('detail').innerHTML; })()");
  check(sharedDetail.indexOf("cite en commun") !== -1
        && sharedDetail.indexOf("BGE 1 II 1") !== -1,
        "a shared_citation edge states the co-citation in French and names the shared authority");
  check(sharedDetail.indexOf("shared_citation") === -1,
        "the raw relation-kind token never reaches the jurist-facing panel");

  /* --- retrieval rank on counter and discovery cards ----------------------
   * The product thesis is that contrary/minority authority sits BELOW the ranked
   * list's fold. If the rank is not on the card, the jurist cannot see that the
   * row was ever out of view in a conventional list. */
  const rankSynth = JSON.parse(JSON.stringify(discSynth));
  rankSynth.decisions[1].rank = 57;
  page.evaluate("renderBundle(" + JSON.stringify(rankSynth) + ");");
  const rankHtml = documentShim.getElementById("counterList").innerHTML;
  check(rankHtml.indexOf("rang 57") !== -1,
        "a counter-authority below the list fold shows its retrieval rank");
  const noRankHtml = page.evaluate("(function(){ renderBundle("
    + JSON.stringify(discSynth) + ");"
    + "return rankPill({decision_id:'x'}); })()");
  check(noRankHtml.indexOf("hors pool") !== -1,
        "a row outside the ranked pool is labelled as such instead of given a rank");

  const cfDisc = documentShim.getElementById("counterFilter");
  cfDisc.value = "counter";
  const counterView = page.evaluate("(function(){ draw(); return PTS.length; })()");
  check(counterView === 1,
        "the counter filter still isolates only the qualified row (" + counterView + "/1)");
  cfDisc.value = "adversarial";
  const discView = page.evaluate("(function(){ draw(); return PTS.length; })()");
  check(discView === 2,
        "the discovery filter isolates the two discovered rows (" + discView + "/2)");
  cfDisc.value = "all";
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  /* 11. The inspect-decision panel exposes the LOCAL text the bundle carries
   *     (MVP §§7-9): regeste, bounded body excerpt with its exact local length,
   *     and the search snippet without literal <mark> highlight tags; a filter
   *     over the map publishes its visible/total count.  Display-only: the
   *     bundle rows themselves are never mutated. */
  const stripTags = (v) => String(v || "").replace(/<\/?mark\b[^>]*>/gi, "");
  const regRow = (bundle.decisions || []).find((d) => stripTags(d.regeste).trim());
  if (regRow) {
    page.evaluate("showDetail(" + JSON.stringify(regRow.decision_id) + ");");
    const regHtml = documentShim.getElementById("detail").innerHTML;
    const plain = stripTags(regRow.regeste).trim();
    check(regHtml.indexOf("Regeste") !== -1 && regHtml.indexOf(esc(plain.slice(0, 50))) !== -1,
          "detail panel shows the local regeste for the clicked decision ("
          + regRow.decision_id + ")");
  } else {
    check(true, "bundle carries no regeste row (nothing to exercise)");
  }
  const fullRow = (bundle.decisions || []).find(
    (d) => stripTags(d.full_text).trim().length > 1200);
  if (fullRow) {
    page.evaluate("showDetail(" + JSON.stringify(fullRow.decision_id) + ");");
    const fullHtml = documentShim.getElementById("detail").innerHTML;
    const plain = stripTags(fullRow.full_text).trim();
    check(fullHtml.indexOf("Texte local") !== -1
          && fullHtml.indexOf(esc(plain.slice(0, 60))) !== -1
          && fullHtml.indexOf("extrait limité à 1200") !== -1
          && fullHtml.indexOf(String(plain.length)) !== -1,
          "detail panel shows the bounded local text excerpt ("
          + fullRow.decision_id + ", " + plain.length + " chars local)");
  } else {
    check(true, "bundle carries no >1200-char full_text row (nothing to exercise)");
  }
  const markRow = (bundle.decisions || []).find(
    (d) => /<mark\b/i.test(String(d.snippet || "") + String(d.regeste || "")
      + String(d.full_text || "")));
  if (markRow) {
    page.evaluate("showDetail(" + JSON.stringify(markRow.decision_id) + ");");
    const markHtml = documentShim.getElementById("detail").innerHTML;
    check(markHtml.indexOf("&lt;mark") === -1 && markHtml.indexOf("<mark") === -1,
          "search highlight markup is cleaned in the detail panel ("
          + markRow.decision_id + ")");
  } else {
    check(true, "bundle carries no <mark> highlight (nothing to exercise)");
  }
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const filterInp = documentShim.getElementById("filter");
  if (filterInp) filterInp.value = "";
  page.evaluate("draw()");
  const countEl = documentShim.getElementById("resultCount");
  const totalDecisions = (bundle.decisions || []).length;
  const countAll = countEl ? String(countEl.textContent || "") : "";
  check(countAll === totalDecisions + " / " + totalDecisions + " décisions visibles",
        "filtered map publishes its visible/total decision count (" + countAll + ")");

  /* 12. List→map reveal audit (QUERY_MAP_MVP §§7-8): a decision opened from an
   *     answer citation, counter-authority card, adversarial discovery or
   *     cluster member must be reachable on the map even when active filters or
   *     cluster focus hide it.  The probe drives the SAME html passed to this
   *     contract, so a mutated page fails this leg too. */
  const { measure: measureReveal, deriveOptions } = require("./detail_reveal_probe");
  let rev = null;
  try {
    deriveOptions(bundle);
    rev = measureReveal({ bundle, html: page.html });
  } catch (err) {
    /* Degenerate synthetic bundles (one decision, or ids that occur in other
       rows' text) cannot exercise a hidden-vs-visible reveal; do not fail the
       general page contract on a bundle that has no such pair. */
    if (!/isolatable decision_ids/.test(err.message)) throw err;
  }
  if (rev) {
    check(rev.invariants.filter_hidden_row_discloses_notice,
          "a hidden decision opened from a list discloses why it is off the map");
    check(rev.invariants.reveal_restores_point_with_selection,
          "revealOnMap repaints the hidden decision with its selection ring");
    check(rev.invariants.targeted_reveal_preserves_unrelated_filter,
          "revealOnMap resets only the controls excluding the decision");
    check(rev.invariants.focus_dim_discloses_notice && rev.invariants.focus_reveal_clears_focus,
          "a cluster-dimmed decision is disclosed and revealed");
    check(rev.invariants.geometry_identical && rev.invariants.bundle_rows_identical,
          "revealOnMap never mutates bundle rows or geometry");
  }

  /* 13. Map viewport (QUERY_MAP_MVP §9: interactive map, reset / fit view).
   *     Before this delta VIEW was dead state and "Ajuster" reset a view that
   *     could never change: a 100-300 point map could not be zoomed or panned.
   *     Drive the page's own wheel / drag / fit wiring through the DOM shim. */
  page.evaluate("DRAG=null;DRAG_MOVED=false;fit();");
  const zBefore = page.evaluate(
    "(function(){return {s:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy," +
    "zoom:(document.getElementById('zoomLevel')||{}).textContent||''};})()"
  );
  check(zBefore.s === 1 && zBefore.ox === 0 && zBefore.oy === 0 && zBefore.zoom === "×1.00",
        "the map opens at an identity viewport and reports ×1.00");
  const vpAnchor = page.evaluate(
    "(function(){const p=PTS[0];return p?{id:p.decision_id,x:p._px,y:p._py}:null;})()"
  );
  if (vpAnchor) {
    const cvEl = documentShim.getElementById("cv");
    cvEl.dispatchEvent("wheel", { deltaY: -100, clientX: vpAnchor.x, clientY: vpAnchor.y });
    const zAfter = page.evaluate(
      "(function(){const p=PTS.find(q=>q.decision_id===" + JSON.stringify(vpAnchor.id) + ");" +
      "return {s:VIEW.scale,x:p&&p._px,y:p&&p._py," +
      "zoom:(document.getElementById('zoomLevel')||{}).textContent||''};})()"
    );
    check(zAfter.s > 1 && zAfter.zoom === "×" + zAfter.s.toFixed(2),
          "wheel zooms the map and reports the new zoom level (" + zAfter.zoom + ")");
    check(Math.abs(zAfter.x - vpAnchor.x) < 1e-6 && Math.abs(zAfter.y - vpAnchor.y) < 1e-6,
          "wheel zoom stays anchored under the cursor");
    const preDrag = page.evaluate("({ox:VIEW.ox,oy:VIEW.oy})");
    cvEl.dispatchEvent("mousedown", { button: 0, clientX: 200, clientY: 200 });
    cvEl.dispatchEvent("mousemove", { clientX: 237, clientY: 177 });
    cvEl.dispatchEvent("mouseup", { clientX: 237, clientY: 177 });
    const postDrag = page.evaluate("({ox:VIEW.ox,oy:VIEW.oy})");
    check(postDrag.ox - preDrag.ox === 37 && postDrag.oy - preDrag.oy === -23,
          "dragging pans the map by the pointer delta");
    page.evaluate("DRAG=null;DRAG_MOVED=false;fit();");
    const zReset = page.evaluate(
      "(function(){const p=PTS.find(q=>q.decision_id===" + JSON.stringify(vpAnchor.id) + ");" +
      "return {s:VIEW.scale,ox:VIEW.ox,oy:VIEW.oy,x:p&&p._px,y:p&&p._py};})()"
    );
    check(zReset.s === 1 && zReset.ox === 0 && zReset.oy === 0 &&
          zReset.x === vpAnchor.x && zReset.y === vpAnchor.y,
          "fit resets the map viewport to bit-identical identity geometry");
  } else {
    check(true, "bundle draws no points (identity viewport check skipped)");
    check(true, "bundle draws no points (wheel zoom check skipped)");
    check(true, "bundle draws no points (cursor anchor check skipped)");
    check(true, "bundle draws no points (drag pan check skipped)");
    check(true, "bundle draws no points (fit reset check skipped)");
  }

  /* 14. Retrieval provenance of the RESULT SET (QUERY_MAP_MVP §§7-9).  The
   *     bundle already records HOW it was built — the query variants that ran,
   *     the searches each produced, the dedupe funnel from raw hits to the
   *     candidates on this map, and the candidate language/channel mix — but
   *     only the OUTPUT was ever shown.  These assertions read the page's own
   *     #retrievalProvenance render against the bundle's own provenance block,
   *     so the panel can neither invent a number nor silently drop one the
   *     bundle published, and a bundle with NO provenance renders NOTHING (an
   *     absent panel must never read as a measured zero). */
  const pvBlock = bundle.provenance || {};
  const pvVariants = pvBlock.query_variants || [];
  const pvSearches = pvBlock.searches || [];
  const pvDedupe = (pvBlock.retrieval || {}).dedupe || {};
  const pvLangs = Object.entries((pvBlock.retrieval || {}).candidate_languages || {});
  const pvChans = Object.entries((pvBlock.retrieval || {}).candidate_channels || {});
  const pvHas = pvVariants.length > 0 || pvSearches.length > 0
    || pvDedupe.input_records != null || pvLangs.length > 0 || pvChans.length > 0;
  const provEl = documentShim.getElementById("retrievalProvenance");
  const provHtml = provEl ? (provEl.innerHTML || "") : "";
  if (pvHas) {
    check(provHtml.indexOf("marqueur de provenance de recherche, pas une qualification juridique") !== -1,
          "the retrieval provenance panel states it is provenance, not a qualification");
  } else {
    check(provHtml === "",
          "a bundle that publishes no retrieval provenance renders no provenance claim at all");
  }
  if (pvVariants.length) {
    const missingVariant = pvVariants.filter((v) => provHtml.indexOf(esc(v.text)) === -1);
    check(missingVariant.length === 0,
          "every query variant the retrieval ran is named (" + pvVariants.length
          + " variants, " + missingVariant.length + " unnamed)");
    const unnamedKind = pvVariants.filter(
      (v) => provHtml.indexOf('data-variant-kind="' + esc(String(v.kind || "")) + '"') === -1);
    check(unnamedKind.length === 0,
          "each variant publishes the kind of search it is (" + pvVariants.length + ")");
  } else {
    check(true, "bundle publishes no query variants (nothing to name)");
    check(true, "bundle publishes no query variant kinds (nothing to publish)");
  }
  if (pvSearches.length) {
    check(provHtml.indexOf(pvSearches.length + " recherche(s)") !== -1,
          "the panel reports how many searches the retrieval ran (" + pvSearches.length + ")");
  } else {
    check(true, "bundle publishes no search records (nothing to report)");
  }
  if (pvDedupe.input_records != null) {
    check(provHtml.indexOf(pvDedupe.input_records + " enregistrements bruts") !== -1
          && provHtml.indexOf(pvDedupe.unique_candidates + " candidats uniques") !== -1
          && provHtml.indexOf(pvDedupe.merged_away + " fusionné(s)") !== -1,
          "the dedupe funnel publishes the bundle's own raw/unique/merged counts ("
          + pvDedupe.input_records + "/" + pvDedupe.unique_candidates + "/"
          + pvDedupe.merged_away + ")");
  } else {
    check(provHtml.indexOf("enregistrements bruts") === -1,
          "a bundle with no published dedupe funnel shows no funnel line");
  }
  if (pvLangs.length) {
    const missingLang = pvLangs.filter(
      ([k, v]) => provHtml.indexOf(esc(String(k)) + " " + v) === -1);
    check(missingLang.length === 0,
          "the candidate language mix is published with the bundle's own counts ("
          + pvLangs.length + " languages)");
  } else {
    check(true, "bundle publishes no candidate language mix (nothing to disclose)");
  }
  if (pvChans.length) {
    const missingChan = pvChans.filter(
      ([k, v]) => provHtml.indexOf(esc(String(k)) + " " + v) === -1);
    check(missingChan.length === 0,
          "the candidate channel mix is published with the bundle's own counts ("
          + pvChans.length + " channels)");
  } else {
    check(true, "bundle publishes no candidate channel mix (nothing to disclose)");
  }

  /* Honesty + display-only: re-render the served bundle, require the panel to
   * come back with its title exactly when the bundle publishes provenance, and
   * require the bundle bytes to be identical afterwards.  Then a bundle that
   * publishes NO provenance must render an empty panel — never a guessed
   * "0 recherche(s)". */
  const provSnapshot = JSON.stringify(bundle);
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  const provRealEl = documentShim.getElementById("retrievalProvenance");
  const provReal = provRealEl ? (provRealEl.innerHTML || "") : "";
  if (pvHas) {
    check(provReal.indexOf("Provenance de la récupération") !== -1,
          "the served bundle renders its retrieval provenance panel");
  } else {
    check(provReal === "",
          "a served bundle without provenance renders an empty provenance panel");
  }
  check(JSON.stringify(bundle) === provSnapshot,
        "rendering the retrieval provenance panel never mutates the bundle");
  const provSynth = {
    query: "provenance-absent", query_variants: [],
    answer: {status: "ready", prose: "", cited_decision_ids: []},
    decisions: [{decision_id: "prov-none", court: "BGER", language: "de", rank: 1,
                 score: 1.0, provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0,
                 counter_status: "none", canonical_url: "https://example.com/pn",
                 citation: ""}],
    clusters: [{cluster_id: 0, size: 1, label: "synthetic"}],
    relations: [], provenance: {},
  };
  page.evaluate("renderBundle(" + JSON.stringify(provSynth) + ");");
  const provEmptyEl = documentShim.getElementById("retrievalProvenance");
  const provEmpty = provEmptyEl ? (provEmptyEl.innerHTML || "") : "";
  check(provEmpty === "",
        "a synthetic bundle with no provenance renders no provenance claim at all");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  let failed = 0;
  for (const a of assertions) {
    if (!a.ok) failed += 1;
    console.log((a.ok ? "ok" : "FAIL") + " - " + a.label);
  }
  console.log(failed === 0 ? "PASS " + assertions.length + " assertions" : "FAIL " + failed);
  process.exit(failed === 0 ? 0 : 1);
}, 0);
