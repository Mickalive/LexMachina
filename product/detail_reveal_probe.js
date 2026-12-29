#!/usr/bin/env node
/* DOM-level probe for the list→map "reveal on map" audit leg.
 *
 *   node product/detail_reveal_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Answer citations, counter-authority cards, adversarial discoveries, cluster
 * members and relation hops all call showDetail(id).  Before this delta, if the
 * toolbar filters or an active cluster focus hid/dimmed that decision, the
 * detail panel opened while the point stayed off the canvas: the jurist could
 * read the authority but could not see where it sat in the jurisprudence,
 * breaking QUERY_MAP_MVP §§7-8 (answer + map as one audit layer; counter
 * authorities visually discoverable).
 *
 * The shipped page now discloses the hiding controls and offers a one-click,
 * display-only reveal that resets ONLY the controls excluding that row.  This
 * probe boots the UNMODIFIED page in product/dom_shim.js and drives its own
 * openCited()/showDetail()/focusCluster()/revealOnMap()/draw() wiring.  It
 * asserts:
 *   - a visible row opens with no hiding notice and a painted selection ring;
 *   - a row excluded by the search/status/language filter shows the honest
 *     notice with visible/total counts and the reveal link;
 *   - revealOnMap resets only the blocking controls, repaints the row with the
 *     selection ring, preserves unrelated filters and clears the notice;
 *   - cluster focus dimming is disclosed and cleared by revealOnMap;
 *   - bundle geometry and rows are byte-identical before/after.
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function syntheticBundle() {
  const row = (id, language, cluster_id, x, y, rank, snippet, extra) => ({
    decision_id: id, court: "BGER", language, docket_number: "4A_" + rank + "/2026",
    rank, score: 1 - rank / 10, snippet, regeste: "", full_text: "", title: "",
    cluster_id, x, y, counter_status: "none", provenance: {},
    canonical_url: "https://example.com/" + id, citation: "", ...(extra || {}),
  });
  return {
    query: "question synthétique",
    query_variants: [],
    answer: { status: "ready", prose: "", cited_decision_ids: ["rev-c"] },
    decisions: [
      row("rev-a", "fr", 0, -0.5, 0.2, 1, "alpha alpha", {}),
      row("rev-b", "de", 0, -0.2, 0.4, 2, "beta beta", {}),
      row("rev-c", "fr", 1, 0.4, -0.3, 3, "gamma gamma", {
        counter_status: "candidate-limiting",
        counter_evidence: "Le tribunal s'écarte de la solution précédente.",
      }),
      row("rev-d", "it", 1, 0.6, -0.1, 4, "delta delta", {}),
    ],
    clusters: [
      { cluster_id: 0, size: 2, label: "C0", member_ids: ["rev-a", "rev-b"] },
      { cluster_id: 1, size: 2, label: "C1", member_ids: ["rev-c", "rev-d"] },
    ],
    relations: [],
    provenance: {},
  };
}

function recordingContext() {
  const strokes = [];
  const noop = () => {};
  return {
    strokes,
    ctx: {
      clearRect: noop, beginPath: noop, arc: (x, y, r) => strokes.push({ x, y, r }),
      fill: noop, stroke: noop, moveTo: noop, lineTo: noop, setLineDash: noop,
      fillText: noop, measureText: () => ({ width: 0 }),
      globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
    },
  };
}

/* Derive discriminating controls from ANY real bundle without hardcoded ids:
 * two decision_ids whose own id occurs in exactly one row.  The first is the
 * target; the second's id is a text filter that hides the target while leaving
 * that other point visible. */
function deriveOptions(bundle, html) {
  const rows = bundle.decisions || [];
  const evidence = (x) => String(
    [x.decision_id, x.court, x.docket_number, x.title, x.regeste, x.snippet,
      x.full_text, x.counter_evidence, x.legal_area, x.citation].join(" ")
  ).toLowerCase();
  const isolated = rows.filter((d) => {
    const q = String(d.decision_id || "").trim().toLowerCase();
    return q.length >= 4 && rows.filter((x) => evidence(x).includes(q)).length === 1;
  });
  if (isolated.length < 2) {
    throw new Error("detail_reveal_probe: bundle needs two isolatable decision_ids");
  }
  const target = isolated[0], other = isolated[1];
  const targetLang = target.language || "und";
  const otherLang = ["de", "fr", "it", "und"].find((l) => l !== targetLang);
  return {
    bundle, html,
    target: target.decision_id,
    filterToken: String(other.decision_id).toLowerCase(),
    unrelatedFilter: "",
    requireNonemptyUnrelated: false,
    statusExclude: String(target.counter_status || "none") === "cited"
      ? "counter" : "cited",
    langExclude: otherLang,
  };
}

function measure(opts) {
  let options = opts || {};
  if (options.bundle && !options.target) {
    options = deriveOptions(options.bundle, options.html);
  }
  const html = options.html != null
    ? (options.html.indexOf("<!DOCTYPE html") === 0 ? options.html : fs.readFileSync(options.html, "utf8"))
    : fs.readFileSync(HTML_PATH, "utf8");
  const bundle = options.bundle || syntheticBundle();
  const page = createPage({ html, bundle, search: "" });
  const rec = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => rec.ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const detail = page.registry.get("detail");
  const filter = page.registry.get("filter");
  const counterFilter = page.registry.get("counterFilter");
  const langFilter = page.registry.get("langFilter");
  const resultCount = page.registry.get("resultCount");
  const statusEl = page.registry.get("status");
  const decisions = bundle.decisions || [];
  const beforeRows = JSON.stringify(decisions);
  const geometryOf = () => JSON.stringify(
    decisions.map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );
  const beforeGeometry = geometryOf();

  const isVisible = (id) => page.evaluate(
    "PTS.some(p=>p.decision_id===" + JSON.stringify(id) + ")"
  );
  const hasSelectionRing = () => rec.strokes.some((s) => s.r === 9);
  const noticeHtml = () => (detail.innerHTML || "");
  const hasNotice = () => noticeHtml().indexOf("id=\"detailMapNotice\"") !== -1;
  const ptsCount = () => page.evaluate("PTS.length");
  const invariants = {};
  const states = {};

  /* 1. visible baseline — no notice, selection ring drawn */
  const targetId = options.target || "rev-c";
  rec.strokes.length = 0;
  page.evaluate("showDetail(" + JSON.stringify(targetId) + ");");
  invariants.visible_row_has_no_notice = !hasNotice();
  invariants.visible_row_is_selected_on_map =
    isVisible(targetId) && hasSelectionRing() &&
    page.evaluate("SELECTED_ID") === targetId;
  states.baseline = { target: targetId, pts: ptsCount(), ring: hasSelectionRing() };

  /* 2. text filter excludes the target, answer-citation entry opens detail */
  const filterToken = options.filterToken || "alpha";
  filter.value = filterToken;
  page.evaluate("draw();");
  rec.strokes.length = 0;
  page.evaluate("openCited(" + JSON.stringify(targetId) + ");");
  const noticeText = noticeHtml();
  states.filter_hidden = {
    pts: ptsCount(), total: decisions.length,
    target_visible: isVisible(targetId),
    notice: noticeText.indexOf("detailMapNotice") !== -1,
    reveal_link: noticeText.indexOf('data-reveal-id="' + targetId + '"') !== -1,
    count_published: (resultCount && resultCount.textContent) || "",
  };
  invariants.filter_hidden_row_discloses_notice =
    !isVisible(targetId) && states.filter_hidden.notice && states.filter_hidden.reveal_link;
  invariants.notice_publishes_visible_total =
    String(states.filter_hidden.count_published).startsWith(ptsCount() + " / " + decisions.length);
  invariants.hidden_row_draws_no_selection_ring = !hasSelectionRing();

  /* 3. reveal resets only the blocking control and repaints the selection */
  const beforeRevealFilter = filter.value;
  rec.strokes.length = 0;
  page.evaluate("revealOnMap(" + JSON.stringify(targetId) + ");");
  states.reveal = {
    filter_after: filter.value, pts: ptsCount(),
    selected_id: page.evaluate("SELECTED_ID"),
    ring: hasSelectionRing(), notice: hasNotice(),
    status: (statusEl && statusEl.innerHTML) || "",
  };
  invariants.reveal_restores_point_with_selection =
    isVisible(targetId) && states.reveal.selected_id === targetId &&
    states.reveal.ring && !states.reveal.notice;
  invariants.reveal_clears_blocking_filter =
    beforeRevealFilter === filterToken && filter.value === "";
  invariants.reveal_publishes_status =
    states.reveal.status.indexOf(targetId) !== -1;

  /* 4. targeted reset: status+language exclude the row, unrelated search stays */
  const unrelatedFilter = options.unrelatedFilter != null ? options.unrelatedFilter : "rev";
  filter.value = unrelatedFilter;
  counterFilter.value = options.statusExclude || "outlier";
  langFilter.value = options.langExclude || "de";
  page.evaluate("draw();");
  rec.strokes.length = 0;
  page.evaluate("showDetail(" + JSON.stringify(targetId) + ");");
  const multiNotice = noticeHtml();
  states.multi_block = {
    pts: ptsCount(), notice: hasNotice(),
    names_statut: multiNotice.indexOf("statut") !== -1,
    names_langue: multiNotice.indexOf("langue") !== -1,
  };
  invariants.multi_filter_notice_names_both_controls =
    !isVisible(targetId) && states.multi_block.notice &&
    states.multi_block.names_statut && states.multi_block.names_langue;
  page.evaluate("revealOnMap(" + JSON.stringify(targetId) + ");");
  states.targeted_reveal = {
    unrelated_filter_before: unrelatedFilter,
    filter_after: filter.value,
    counter_after: counterFilter.value,
    lang_after: langFilter.value,
    pts: ptsCount(), ring: hasSelectionRing(), notice: hasNotice(),
  };
  invariants.targeted_reveal_preserves_unrelated_filter =
    filter.value === unrelatedFilter &&
    counterFilter.value === "all" && langFilter.value === "all";
  if (options.requireNonemptyUnrelated !== false) {
    invariants.unrelated_filter_nonempty = unrelatedFilter.length > 0;
  }
  invariants.targeted_reveal_restores_point =
    isVisible(targetId) && states.targeted_reveal.ring && !states.targeted_reveal.notice;

  /* 5. cluster focus dims the row: notice + reveal clears focus */
  filter.value = "";
  counterFilter.value = "all";
  langFilter.value = "all";
  page.evaluate("draw();");
  const otherCluster = (bundle.clusters || []).find(
    (c) => Number(c.cluster_id) !== Number((decisions.find((d) => d.decision_id === targetId) || {}).cluster_id)
  );
  if (otherCluster) {
    page.evaluate("focusCluster(" + Number(otherCluster.cluster_id) + ");");
    rec.strokes.length = 0;
    page.evaluate("showDetail(" + JSON.stringify(targetId) + ");");
    const focusNotice = noticeHtml();
    states.focus_dim = {
      focus: page.evaluate("FOCUS_CLUSTER"),
      notice: hasNotice(),
      names_focus: focusNotice.indexOf("focus sur un autre cluster") !== -1,
      dimmed: page.evaluate("focusDimmed(" + JSON.stringify(page.evaluate("SELECTED_ID")) + ")"),
    };
    invariants.focus_dim_discloses_notice =
      states.focus_dim.dimmed && states.focus_dim.notice && states.focus_dim.names_focus;
    page.evaluate("revealOnMap(" + JSON.stringify(targetId) + ");");
    states.focus_reveal = {
      focus: page.evaluate("FOCUS_CLUSTER"),
      pts: ptsCount(), ring: hasSelectionRing(), notice: hasNotice(),
    };
    invariants.focus_reveal_clears_focus =
      states.focus_reveal.focus === null && isVisible(targetId) &&
      states.focus_reveal.ring && !states.focus_reveal.notice;
  } else {
    states.focus_dim = { skipped: "bundle carries no second cluster" };
  }

  invariants.geometry_identical = geometryOf() === beforeGeometry;
  invariants.bundle_rows_identical = JSON.stringify(decisions) === beforeRows;
  const allInvariants = Object.values(invariants).every(Boolean);
  return {
    schema: "product-detail-reveal-probe/1",
    n_decisions: decisions.length,
    target: targetId,
    all_invariants: allInvariants,
    invariants,
    states,
  };
}

module.exports = { measure, syntheticBundle, deriveOptions };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const bundlePath = files[0] && fs.existsSync(files[0]) ? files[0] : null;
  const htmlPath = files[1] && fs.existsSync(files[1]) ? files[1] : HTML_PATH;
  let opts;
  if (bundlePath) {
    const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
    opts = deriveOptions(bundle, htmlPath);
  } else {
    opts = { html: htmlPath };
  }
  const report = measure(opts);
  const json = JSON.stringify(report, null, 2);
  if (out) fs.writeFileSync(out, json + "\n");
  console.log(json);
  process.exit(report.all_invariants ? 0 : 1);
}
