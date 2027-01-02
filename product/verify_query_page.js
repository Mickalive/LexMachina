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
 *   8. the map view is controllable (MVP §9 "reset / fit view"): the wheel zooms
 *      about the cursor, a drag pans, the transform reaches selection (a click at
 *      a zoomed point's screen position opens that decision), and "Ajuster"
 *      restores the exact identity view the map shipped with.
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
/* Unshadowed copy of the page source: the list-switch block below redeclares
   `html` as the rendered list markup inside its own scope. */
const shippedHtml = html;
/* Optional deep link (?q=&n=&run_id=), the per-question link the gate packet
 * hands the owner.  With one, the page is EXPECTED to ask the server for that
 * run: "no network call" only holds for the plain, deep-link-free boot. */
const search = process.argv[3] || "";
const deepLinkRun = /[?&]run_id=([^&]+)/.exec(search);

const assertions = [];
function check(condition, label) { assertions.push({ ok: !!condition, label }); }
/* Same escaping the page applies to relation targets, so the assertion cannot
 * pass by accident on a differently-escaped substring. */
function esc(v) {
  return String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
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

  /* 13. Counter-authority display/audit leg (FAST-MVP): the verbatim
   *     counter_evidence can carry upstream <mark> tags; the v68 rejection leg
   *     writes counter_evidence_unevidenced_reason; counter_uncertainty is
   *     numeric.  The card/tooltip/detail must strip ONLY <mark> for display,
   *     publish uncertainty and the downgrade reason, and disclose counter/
   *     relation list truncation instead of silently dropping rows. */
  const ceTargets = [];
  for (let i = 1; i <= 10; i++) {
    ceTargets.push({decision_id: "ce-target-" + i, court: "BGER", language: "de",
      rank: 10 + i, score: 0.2, provenance: {}, snippet: "cible",
      cluster_id: 0, x: i / 20, y: -i / 20, counter_status: "none",
      canonical_url: "https://example.com/t" + i, citation: ""});
  }
  const counterSynth = {
    query: "counter display", query_variants: [],
    answer: {status: "ready", prose: "", cited_decision_ids: []},
    decisions: [
      {decision_id: "ce-verified", court: "BGER", language: "de", rank: 1, score: 1.0,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0, y: 0,
       counter_status: "candidate-limiting",
       counter_evidence: "<mark>Verjährung</mark> Unterbrechung der Forderung",
       counter_evidence_verified: true, counter_uncertainty: 0.2,
       canonical_url: "https://example.com/ce1", citation: ""},
      {decision_id: "ce-reason", court: "BGER", language: "de", rank: 2, score: 0.9,
       provenance: {}, snippet: "s", cluster_id: 0, x: 0.2, y: 0.1,
       counter_status: "candidate-limiting",
       counter_evidence: "<mark>pivot</mark> absent header", counter_evidence_verified: false,
       counter_evidence_unevidenced: true,
       counter_evidence_unevidenced_reason: "pivot_absent",
       counter_uncertainty: 0.9, canonical_url: "https://example.com/ce2", citation: ""},
      {decision_id: "ce-adv", court: "BGER", language: "it", rank: 3, score: 0.8,
       provenance: {}, snippet: "Extrait <mark>minoritaire</mark> à auditer", cluster_id: 0,
       x: 0.3, y: 0.2, counter_status: "none", channels: ["adversarial.minority"],
       canonical_url: "https://example.com/ce3", citation: ""},
    ].concat(ceTargets),
    clusters: [{cluster_id: 0, size: 13, label: "synthetic"}],
    relations: ceTargets.map((t) => ({source: "ce-verified", target: t.decision_id,
      kind: "shared_citation", shared: ["BGE 1 II 1"]})),
    provenance: {},
  };
  page.evaluate("renderBundle(" + JSON.stringify(counterSynth) + ");");
  const ceCardHtml = documentShim.getElementById("counterList").innerHTML || "";
  const ceAdvHtml = documentShim.getElementById("adversarialList").innerHTML || "";
  check(ceCardHtml.indexOf("&lt;mark") === -1 && ceCardHtml.indexOf("<mark") === -1
        && ceCardHtml.indexOf("Verjährung") !== -1,
        "counter-authority card cleans <mark> markup for display");
  check(ceCardHtml.indexOf("pivot_absent") !== -1
        && ceCardHtml.indexOf("incertitude 0.2") !== -1
        && ceCardHtml.indexOf("incertitude 0.9") !== -1,
        "counter card publishes its uncertainty and the v68 downgrade reason");
  check(ceAdvHtml.indexOf("&lt;mark") === -1 && ceAdvHtml.indexOf("<mark") === -1
        && ceAdvHtml.indexOf("minoritaire") !== -1,
        "adversarial sidebar cleans <mark> markup for display");
  page.evaluate("showDetail('ce-verified');");
  const ceDetailHtml = documentShim.getElementById("detail").innerHTML || "";
  check(ceDetailHtml.indexOf("&lt;mark") === -1 && ceDetailHtml.indexOf("<mark") === -1
        && ceDetailHtml.indexOf("Verjährung") !== -1
        && ceDetailHtml.indexOf("incertitude 0.2") !== -1,
        "counter detail panel cleans evidence and publishes uncertainty");
  check(ceDetailHtml.indexOf("2 autres relations non affichées") !== -1
        && (ceDetailHtml.match(/data-rel-id="/g) || []).length === 8,
        "detail panel discloses truncated relations instead of hiding them");
  page.evaluate("showTooltipAt(PTS.find(p=>p.decision_id==='ce-verified'),10,10);");
  const ceTipHtml = documentShim.getElementById("tooltip").innerHTML || "";
  check(ceTipHtml.indexOf("&lt;mark") === -1 && ceTipHtml.indexOf("<mark") === -1
        && ceTipHtml.indexOf("Verjährung") !== -1,
        "counter tooltip cleans <mark> markup for display");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  /* 14. Sourced-answer evidence leg (FAST-MVP auditability): the bundle's
   *     answer.statements are the verbatim excerpts supporting the answer,
   *     each bound to a retrieved decision_id.  The sidebar must render them,
   *     clean <mark> tags for display, link known decision ids, never link an
   *     id absent from the map, disclose list/text truncation and disclose
   *     cited decisions that carry no excerpt; the detail panel must show the
   *     same excerpt(s) for a cited decision. */
  const aeDecisions = [1, 2, 3, 4].map((i) => ({
    decision_id: "ae-" + i, court: "BGER", language: "de", rank: i,
    score: 1 - i / 10, provenance: {}, snippet: "s", cluster_id: 0,
    x: (i - 1) / 10, y: -(i - 1) / 10, counter_status: "none",
    canonical_url: "https://example.com/ae" + i, citation: "",
  }));
  const aeLong = "LongExtrait " + "verjaehrung mehrheit ".repeat(40) + "FIN";
  const aeStatements = [
    {decision_id: "ae-1", concept: "concept A", relevance: 0.91,
     text: "<mark>Verjährung</mark> prévient l'extinction du droit invoqué."},
    {decision_id: "ae-1", text: aeLong},
    {decision_id: "ae-2", text: "Extrait pour la deuxième décision sans balise."},
    {decision_id: "ae-unknown", text: "Extrait rattaché à une décision absente."},
  ];
  for (let i = 1; i <= 11; i++) {
    aeStatements.push({
      decision_id: i % 2 ? "ae-2" : "ae-1",
      text: "Extrait additionnel numéro " + i + " à l'appui de la réponse.",
    });
  }
  const answerSynth = {
    query: "answer evidence", query_variants: [],
    answer: {
      status: "ready", method: "synthetic", model: "none",
      prose: "Réponse synthétique citant ae-1, ae-2 et ae-3.",
      cited_decision_ids: ["ae-1", "ae-2", "ae-3"],
      statements: aeStatements,
    },
    decisions: aeDecisions,
    clusters: [{cluster_id: 0, size: 4, label: "synthetic"}],
    relations: [],
    provenance: {},
  };
  page.evaluate("renderBundle(" + JSON.stringify(answerSynth) + ");");
  const aeHtml = documentShim.getElementById("answerEvidence").innerHTML || "";
  check(aeHtml.indexOf("Extraits à l’appui de la réponse") !== -1,
        "answer panel renders the supporting excerpts from answer.statements");
  check(aeHtml.indexOf("&lt;mark") === -1 && aeHtml.indexOf("<mark") === -1
        && aeHtml.indexOf("Verjährung") !== -1,
        "answer evidence strips <mark> highlight tags for display");
  check(aeHtml.indexOf('class="cited-ref" data-id="ae-1"') !== -1,
        "a statement's on-map decision id is a clickable source link");
  check(aeHtml.indexOf("ae-unknown") !== -1
        && aeHtml.indexOf('data-id="ae-unknown"') === -1
        && aeHtml.indexOf("décision absente de la carte") !== -1,
        "a statement id absent from the map is shown but never linked");
  check((aeHtml.match(/class="card ev-stmt"/g) || []).length === 12
        && aeHtml.indexOf("… 3 autres extraits") !== -1
        && aeHtml.indexOf("non affichés ici") !== -1,
        "answer evidence discloses its 12-row list bound rather than truncating silently");
  check(aeHtml.indexOf("extrait limité à 420 caractères sur") !== -1,
        "answer evidence discloses a bounded long excerpt with its local length");
  check(aeHtml.indexOf("1 décision citée sans extrait d’appui") !== -1
        && aeHtml.indexOf("ae-3") !== -1,
        "answer evidence discloses cited decisions that carry no excerpt");
  check(aeHtml.indexOf("concept A") !== -1 && aeHtml.indexOf("pertinence 0.91") !== -1,
        "answer evidence publishes a statement's concept and relevance");
  page.evaluate("showDetail('ae-1');");
  const aeDetailHtml = documentShim.getElementById("detail").innerHTML || "";
  check(aeDetailHtml.indexOf("Extraits à l’appui de la réponse :") !== -1
        && aeDetailHtml.indexOf("Verjährung") !== -1
        && aeDetailHtml.indexOf("LongExtrait") !== -1
        && aeDetailHtml.indexOf("(extrait limité à 420 caractères sur") !== -1
        && aeDetailHtml.indexOf("&lt;mark") === -1,
        "cited decision detail shows its cleaned supporting excerpt(s)");
  page.evaluate("showDetail('ae-4');");
  const aeUncitedHtml = documentShim.getElementById("detail").innerHTML || "";
  check(aeUncitedHtml.indexOf("l’appui de la réponse") === -1,
        "a decision with no answer excerpt shows no fabricated answer evidence");
  page.evaluate("renderBundle(__TEST_BUNDLE__);");

  /* 15. Map view control (FAST-MVP; MVP §9 "reset / fit view").  The map holds
   *     100-300 query-specific decisions, so the page must let the jurist zoom
   *     and pan, and "Ajuster" must restore the exact view the map shipped
   *     with.  The transform has to reach SELECTION, not only the paint: a
   *     click at a zoomed point's screen position opens that decision. */
  const cvEl = documentShim.getElementById("cv");
  const zoomInEl = documentShim.getElementById("zoomIn");
  const zoomOutEl = documentShim.getElementById("zoomOut");
  const viewZoomEl = documentShim.getElementById("viewZoom");
  check(!!zoomInEl && !!zoomOutEl, "toolbar exposes zoom in/out controls");
  check(!!viewZoomEl, "toolbar publishes the current zoom level");
  check(shippedHtml.indexOf("molette") !== -1 && shippedHtml.indexOf("Ajuster") !== -1,
        "the legend documents the view controls");
  page.evaluate("fit();");
  const viewAtStart = JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
  check(viewAtStart.scale === 1 && viewAtStart.ox === 0 && viewAtStart.oy === 0,
        "the shipped map starts in the identity view");
  const viewHasPoints = page.evaluate("(PTS||[]).length>0");
  if (cvEl && viewHasPoints) {
    const first = JSON.parse(page.evaluate(
      "JSON.stringify({id:PTS[0].decision_id,x:PTS[0]._px,y:PTS[0]._py})"));
    cvEl.dispatchEvent("wheel", { clientX: first.x, clientY: first.y, deltaY: -100 });
    const zoomed = JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
    const atAnchor = JSON.parse(page.evaluate("JSON.stringify({x:PTS[0]._px,y:PTS[0]._py})"));
    check(zoomed.scale > 1, "wheel zoom changes the view scale (" + zoomed.scale + ")");
    check(Math.abs(atAnchor.x - first.x) < 1e-6 && Math.abs(atAnchor.y - first.y) < 1e-6,
          "wheel zoom keeps the point under the cursor fixed");
    check((viewZoomEl.textContent || "").indexOf("×" + zoomed.scale.toFixed(2)) === 0,
          "the zoom readout follows the view");
    cvEl.dispatchEvent("mousedown", { clientX: 100, clientY: 100, button: 0 });
    cvEl.dispatchEvent("mousemove", { clientX: 150, clientY: 140, button: 0 });
    cvEl.dispatchEvent("mouseup", { clientX: 150, clientY: 140, button: 0 });
    const panned = JSON.parse(page.evaluate("JSON.stringify({x:PTS[0]._px,y:PTS[0]._py})"));
    check(Math.abs((panned.x - atAnchor.x) - 50) < 1e-6 && Math.abs((panned.y - atAnchor.y) - 40) < 1e-6,
          "dragging pans the map by exactly the drag delta");
    cvEl.onclick({ clientX: 150, clientY: 140 });
    check(page.evaluate("SELECTED_ID") === null,
          "the release of a drag does not select a decision");
    cvEl.onclick({ clientX: panned.x, clientY: panned.y });
    check(page.evaluate("SELECTED_ID") === first.id,
          "a click at a zoomed point's screen position opens that decision");
    page.evaluate("clearSelection();fit();");
    const viewAfterFit = JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
    check(viewAfterFit.scale === 1 && viewAfterFit.ox === 0 && viewAfterFit.oy === 0
          && (viewZoomEl.textContent || "") === "×1.00",
          "\"Ajuster\" restores the identity view and the ×readout");
  }

  /* 16. Search within the current result set (MVP §9): the toolbar filter
   *     must NAME its matches, not only reduce the canvas to them.  The list
   *     is rendered from the very PTS draw() computed, so the enumerated
   *     rows, the published count and the map can never drift apart, and a
   *     neutral filter leaves the sidebar exactly as it shipped. */
  const filterResultsEl = documentShim.getElementById("filterResults");
  check(!!filterResultsEl, "the sidebar exposes a filter-results panel");
  page.evaluate(
    "renderBundle(__TEST_BUNDLE__);fit();" +
    'document.getElementById("filter").value="";' +
    'document.getElementById("counterFilter").value="all";' +
    'document.getElementById("langFilter").value="all";draw();');
  check(((filterResultsEl && filterResultsEl.innerHTML) || "") === "",
        "neutral filters render no result list (sidebar unchanged)");
  const hasFilterHits = page.evaluate("(PTS||[]).length>0");
  if (filterResultsEl && hasFilterHits) {
    const hitId = page.evaluate("PTS[0].decision_id");
    page.evaluate(
      'document.getElementById("filter").value=' + JSON.stringify(String(hitId).toLowerCase()) +
      ";draw();");
    const hitHtml = filterResultsEl.innerHTML || "";
    const hitPts = page.evaluate("PTS.length");
    check(hitPts >= 1 && hitHtml.indexOf('data-hit-id="' + hitId + '"') !== -1,
          "the filter lists the decision the map still shows");
    check(hitHtml.indexOf("Résultats du filtre · " + hitPts) !== -1,
          "the list publishes the same match count the map paints");
    check(hitHtml.indexOf("openFilterHit(this.dataset.hitId)") !== -1,
          "a listed hit is wired into the decision panel");
    page.evaluate("openFilterHit(" + JSON.stringify(hitId) + ");");
    check(page.evaluate("SELECTED_ID") === hitId,
          "a listed hit opens the same decision panel a map click opens");
    page.evaluate(
      'document.getElementById("filter").value="zzz-aucune-decision-ne-correspond";draw();');
    const emptyHtml = filterResultsEl.innerHTML || "";
    check(page.evaluate("PTS.length") === 0
          && emptyHtml.indexOf("Aucune décision ne correspond au filtre actif.") !== -1,
          "a matchless filter discloses zero matches instead of a stale list");
    page.evaluate(
      'document.getElementById("filter").value="";draw();clearSelection();fit();');
    check((filterResultsEl.innerHTML || "") === "",
          "clearing the filter removes the list again");

    /* A list row must show the evidence that matched, not only the id: the
     * excerpt is bounded, strips upstream <mark> tags, and escapes markup. */
    const excerptSynth = {
      query: "loyer", query_variants: [],
      answer: {status: "ready", prose: "", cited_decision_ids: []},
      decisions: [
        {decision_id: "ex-1", court: "BGER", language: "fr", rank: 1, score: 0.9,
         snippet: "remplissage remplissage remplissage <script>alert(1)</script> "
           + "<mark>loyer</mark> abusif " + "suite ".repeat(30),
         regeste: "", full_text: "", title: "", cluster_id: 0, x: 0, y: 0,
         counter_status: "none", provenance: {}, canonical_url: "https://example.com/ex-1", citation: ""},
        {decision_id: "ex-2", court: "BGER", language: "de", rank: 2, score: 0.8,
         snippet: "autre contenu", regeste: "", full_text: "", title: "", cluster_id: 0,
         x: 0.1, y: 0.1, counter_status: "none", provenance: {},
         canonical_url: "https://example.com/ex-2", citation: ""},
      ],
      clusters: [{cluster_id: 0, size: 2, label: "ex"}], relations: [], provenance: {},
    };
    page.evaluate(
      "renderBundle(" + JSON.stringify(excerptSynth) + ");fit();" +
      'document.getElementById("filter").value="loyer";draw();');
    const exHtml = (filterResultsEl && filterResultsEl.innerHTML) || "";
    const exMatch = exHtml.match(/<div class="hit-excerpt">([\s\S]*?)<\/div>/);
    const exText = exMatch ? exMatch[1] : "";
    check(exHtml.indexOf('data-hit-id="ex-1"') !== -1
          && exHtml.indexOf('data-hit-id="ex-2"') === -1
          && exText.toLowerCase().indexOf("loyer") !== -1,
          "a filter match row shows the matched evidence excerpt (" + exText.length + " chars)");
    check(exText.indexOf("<mark") === -1 && exText.indexOf("<script") === -1
          && exText.indexOf("&lt;script&gt;") !== -1,
          "the filter excerpt strips highlight markup and escapes HTML");
    const exPlain = exText.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
    check(exPlain.indexOf("…") !== -1 && exPlain.length <= 165,
          "the filter excerpt is bounded with an ellipsis on long evidence (" + exPlain.length + ")");
    page.evaluate(
      'document.getElementById("filter").value="";renderBundle(__TEST_BUNDLE__);fit();');
  }

  /* 17. Query isolation: a new query result set (or a new search) must not
   *     display any panel, detail card, filter or zoom/pan from the previous
   *     query.  The detail panel used to linger after renderBundle() even
   *     though SELECTED_ID had been reset; run() cleared only prose/meta/
   *     evidence while leaving counter, adversarial, cluster, coverage,
   *     relation and detail panels from the previous question. */
  const isoId = page.evaluate("(PTS&&PTS[0])?PTS[0].decision_id:null");
  const oldClusterLabel = page.evaluate(
    "(BUNDLE&&BUNDLE.clusters&&BUNDLE.clusters[0]&&BUNDLE.clusters[0].label)?String(BUNDLE.clusters[0].label):''"
  );
  if (isoId) {
    page.evaluate("showDetail(" + JSON.stringify(isoId) + ");focusCluster(1);"
      + 'document.getElementById("filter").value="' + String(isoId).toLowerCase().slice(0, 6) + '";draw();');
    const isoNext = {
      query: "question suivante", query_variants: [],
      answer: { status: "ready", prose: "prose-next", cited_decision_ids: ["next-1"],
        statements: [{ decision_id: "next-1", text: "excerpt-next" }] },
      decisions: [
        { decision_id: "next-1", court: "BGER", language: "fr", rank: 1, score: 0.9,
          snippet: "snippet-next", regeste: "", full_text: "", title: "", cluster_id: 0,
          x: 0, y: 0, counter_status: "none", provenance: {},
          canonical_url: "https://example.com/next-1", citation: "" },
      ],
      clusters: [{ cluster_id: 0, size: 1, label: "cluster-next" }],
      relations: [], provenance: {},
    };
    page.evaluate("renderBundle(" + JSON.stringify(isoNext) + ");");
    const isoDetailEl = documentShim.getElementById("detail");
    check(page.evaluate("SELECTED_ID") === null
          && (isoDetailEl.style.display || "") === "none"
          && (isoDetailEl.innerHTML || "") === ""
          && (isoDetailEl.innerHTML || "").indexOf(isoId) === -1,
          "replacing the result bundle closes the previous decision detail panel");
    const isoClusterHtml = (documentShim.getElementById("clusterList").innerHTML || "");
    check(isoClusterHtml.indexOf("cluster-next") !== -1
          && (!oldClusterLabel || isoClusterHtml.indexOf(oldClusterLabel) === -1),
          "replacing the result bundle rebuilds the cluster panel for the new query");
    page.evaluate("showDetail('next-1');focusCluster(0);"
      + 'document.getElementById("q").value="question nouvelle";'
      + 'document.getElementById("filter").value="next";'
      + 'document.getElementById("counterFilter").value="counter";'
      + 'document.getElementById("langFilter").value="fr";zoomAt(400,300,2);');
    page.evaluate("window.__LEX_VERIFY_RUN__ = run(); 1;");
    const isoAfterRun = {
      counter: documentShim.getElementById("counterList").innerHTML || "",
      adversarial: documentShim.getElementById("adversarialList").innerHTML || "",
      clusters: documentShim.getElementById("clusterList").innerHTML || "",
      coverage: documentShim.getElementById("contentCoverage").innerHTML || "",
      relation: documentShim.getElementById("relationChannel").innerHTML || "",
      evidence: documentShim.getElementById("answerEvidence").innerHTML || "",
      prose: documentShim.getElementById("prose").innerHTML || "",
      detailDisplay: documentShim.getElementById("detail").style.display || "",
      detailHtml: documentShim.getElementById("detail").innerHTML || "",
      selected: page.evaluate("SELECTED_ID"),
      view: JSON.parse(page.evaluate("JSON.stringify(VIEW)")),
      zoomReadout: (documentShim.getElementById("viewZoom").textContent || ""),
      filter: documentShim.getElementById("filter").value,
      counterFilter: documentShim.getElementById("counterFilter").value,
      langFilter: documentShim.getElementById("langFilter").value,
    };
    check(isoAfterRun.counter === "—" && isoAfterRun.adversarial === "—"
          && isoAfterRun.clusters === "—" && isoAfterRun.coverage === ""
          && isoAfterRun.relation === "" && isoAfterRun.evidence === ""
          && isoAfterRun.prose === "" && isoAfterRun.selected === null,
          "starting a new query clears the previous query's result panels and prose");
    check(isoAfterRun.detailDisplay === "none" && isoAfterRun.detailHtml === "",
          "starting a new query closes the previous decision detail panel");
    check(isoAfterRun.filter === "" && isoAfterRun.counterFilter === "all"
          && isoAfterRun.langFilter === "all"
          && isoAfterRun.view.scale === 1 && isoAfterRun.view.ox === 0
          && isoAfterRun.view.oy === 0 && isoAfterRun.zoomReadout === "×1.00",
          "starting a new query resets the filter controls and the map view");
  }

  /* 18. Counter-authority emphasis toggle (MVP §9): unlike the counterFilter
   *     select, which removes non-counter rows from the map, the emphasis
   *     toggle keeps every point and dims only rows with no contrary signal
   *     (qualified counter-authority, adversarial discovery or counter-surface
   *     marker).  It publishes its state through aria-pressed and its live
   *     count in the status line, and toggles back to the full-contrast map. */
  const emDecisions = [
    {decision_id: "em-sig-counter", court: "BGER", language: "de", rank: 1, score: 1.0,
     provenance: {}, snippet: "s", cluster_id: 0, x: 0.0, y: 0.0,
     counter_status: "candidate-limiting", counter_evidence: "Die Ausnahme greift.",
     counter_evidence_verified: true, canonical_url: "https://example.com/em1", citation: ""},
    {decision_id: "em-sig-adv", court: "BGER", language: "fr", rank: 2, score: 0.9,
     provenance: {}, snippet: "s", cluster_id: 0, x: 0.1, y: 0.1,
     counter_status: "none", channels: ["adversarial.minority"],
     canonical_url: "https://example.com/em2", citation: ""},
    {decision_id: "em-sig-surface", court: "BGER", language: "it", rank: 3, score: 0.8,
     provenance: {}, snippet: "s", cluster_id: 0, x: 0.2, y: 0.2,
     counter_status: "none", counter_surface_signal: {heuristic_status: "candidate"},
     canonical_url: "https://example.com/em3", citation: ""},
    {decision_id: "em-plain", court: "BGE", language: "de", rank: 4, score: 0.7,
     provenance: {}, snippet: "s", cluster_id: 0, x: 0.3, y: 0.3,
     counter_status: "none", canonical_url: "https://example.com/em4", citation: ""},
  ];
  const emSynth = {
    query: "emphase", query_variants: [],
    answer: {status: "ready", prose: "", cited_decision_ids: []},
    decisions: emDecisions,
    clusters: [{cluster_id: 0, size: 4, label: "emphase"}],
    relations: [], provenance: {},
  };
  const emBtn = documentShim.getElementById("counterEmphasis");
  check(!!emBtn && shippedHtml.indexOf('id="counterEmphasis" aria-pressed="false"') !== -1,
        "toolbar exposes the counter-emphasis toggle (aria-pressed=false)");
  page.evaluate("renderBundle(" + JSON.stringify(emSynth) + ");fit();");
  page.evaluate("draw();");
  const emInitial = page.evaluate(
    "(function(){return {on:COUNTER_EMPHASIS,pts:PTS.length,"
    + "dimmed:PTS.filter(emphasisDimmed).map(function(p){return p.decision_id;})};})()");
  check(emInitial.on === false && emInitial.pts === 4 && emInitial.dimmed.length === 0,
        "emphasis starts off and every point keeps full contrast");
  emBtn.click();
  const emOn = page.evaluate(
    "(function(){return {on:COUNTER_EMPHASIS,pts:PTS.length,"
    + "signals:PTS.filter(contrarySignal).map(function(p){return p.decision_id;}),"
    + "dimmed:PTS.filter(emphasisDimmed).map(function(p){return p.decision_id;})};})()");
  check(emOn.on === true && emBtn.getAttribute("aria-pressed") === "true",
        "clicking the emphasis toggle sets its pressed state");
  check(emOn.pts === 4,
        "emphasis keeps every decision on the map (no row removed)");
  check(emOn.signals.length === 3 && emOn.signals.indexOf("em-plain") === -1
        && emOn.dimmed.length === 1 && emOn.dimmed[0] === "em-plain",
        "emphasis classifies qualified/adversarial/surface rows as signals and dims only the plain row");
  const emStatus = (statusEl.innerHTML || "");
  check(emStatus.indexOf("3 / 4") !== -1 && emStatus.indexOf("aucun retiré") !== -1,
        "emphasis discloses its live signal count and that nothing was removed");
  emBtn.click();
  const emOff = page.evaluate(
    "(function(){return {on:COUNTER_EMPHASIS,dimmed:PTS.filter(emphasisDimmed).length};})()");
  check(emOff.on === false && emBtn.getAttribute("aria-pressed") === "false"
        && emOff.dimmed === 0,
        "clicking again restores the full-contrast map");
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  /* 19. Answer <-> counter-authority coverage (MVP §8): the answer must
   *     "mention material counter-authorities / exceptions surfaced by the
   *     adversarial pass" and hand over "links / identifiers so the user can
   *     inspect the underlying decision".  The page cannot rewrite the model's
   *     prose, so it states the set relation the bundle already carries —
   *     qualified counter-authorities (isCounter) versus the ids the answer
   *     cites — lists exactly the uncited rows one click from the decision
   *     panel, discloses the all-cited case explicitly, and stays silent
   *     before the answer exists.  Display-only. */
  const covEl = documentShim.getElementById("answerCounterCoverage");
  check(!!covEl && shippedHtml.indexOf('id="answerCounterCoverage"') !== -1,
        "answer panel exposes the counter-authority coverage section");
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const covData = page.evaluate(
    "(function(){const c=answerCounterCoverageData();"
    + "return {answered:c.answered,n:c.qualified.length,nc:c.cited.length,"
    + "nu:c.uncited.length,"
    + "uncited:c.uncited.map(function(d){return d.decision_id;}),"
    + "cited:c.cited.map(function(d){return d.decision_id;})};})()");
  const covHtml = documentShim.getElementById("answerCounterCoverage").innerHTML || "";
  const covRegionAt = covHtml.indexOf('id="answerCounterUncited"');
  const covRegion = covRegionAt === -1 ? "" : covHtml.slice(covRegionAt);
  if (!(covData.answered && covData.n > 0)) {
    /* No answered result and no qualified counter row: the section must be
     * empty rather than publish a coverage verdict the bundle cannot
     * support.  A bundle with nothing to report is a passing contract, not a
     * failing one. */
    check(covHtml === "",
          "coverage stays empty when the bundle has no answered result with a qualified counter-authority");
  } else {
    check(covData.n > 0 && covData.nu === covData.n - covData.nc,
          "coverage counts qualified, cited and uncited rows from the bundle itself");
    check(covHtml.indexOf(covData.n + " contre-autorité") !== -1
          && covHtml.indexOf(covData.nc + " citée") !== -1
          && covHtml.indexOf(covData.nu + " non citée") !== -1,
          "coverage discloses the qualified/cited/uncited counts in the answer panel");
    check(covData.nu > 0 && covData.uncited.every(
            (id) => covRegion.indexOf('data-id="' + id + '"') !== -1),
          "every uncited qualified counter-authority is named in the coverage list");
    check(covData.cited.every(
            (id) => covRegion.indexOf('data-id="' + id + '"') === -1),
          "a counter-authority the answer cites is never listed as uncited");
  }
  check(shippedHtml.indexOf("openCoverageDecision(a.dataset.id)") !== -1
        && (function () {
          const wanted = covData.uncited[0] || covData.cited[0] || "";
          page.evaluate("openCoverageDecision(" + JSON.stringify(wanted) + ");");
          const openId = page.evaluate("SELECTED_ID");
          const panel = documentShim.getElementById("detail");
          page.evaluate("clearSelection();");
          return !wanted || (openId === wanted
            && (panel.innerHTML || "").indexOf(wanted) !== -1);
        })(),
        "a coverage row opens the same decision panel every other link opens");
  const covBytesBefore = JSON.stringify(page.evaluate("BUNDLE"));
  page.evaluate("renderAnswerCounterCoverage();");
  check(JSON.stringify(page.evaluate("BUNDLE")) === covBytesBefore,
        "rendering the coverage leaves the bundle bytes untouched");
  page.evaluate(
    "(function(){BUNDLE.answer={status:'pending',prose:'',"
    + "cited_decision_ids:[],statements:[]};renderAnswerCounterCoverage();})()");
  check((documentShim.getElementById("answerCounterCoverage").innerHTML || "") === "",
        "coverage stays silent until the answer has actually arrived");
  page.evaluate("resetQueryPanels();");
  check((documentShim.getElementById("answerCounterCoverage").innerHTML || "") === "",
        "starting a new query clears the coverage section");
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  let failed = 0;
  for (const a of assertions) {
    if (!a.ok) failed += 1;
    console.log((a.ok ? "ok" : "FAIL") + " - " + a.label);
  }
  console.log(failed === 0 ? "PASS " + assertions.length + " assertions" : "FAIL " + failed);
  process.exit(failed === 0 ? 0 : 1);
}, 0);
