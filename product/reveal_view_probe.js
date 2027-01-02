#!/usr/bin/env node
/* DOM-level probe for "revealing a filter-hidden authority lands on the map"
 * under an active zoom/pan view.
 *
 *   node product/reveal_view_probe.js [BUNDLE.json] [HTML_PATH] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Two shipped legs meet here and each was tested alone:
 *   - the view control (map_view_probe.js) pans an off-canvas authority back
 *     into view from showDetail() -> ensureOnScreen(), using the current PTS;
 *   - the list->map reveal audit (detail_reveal_probe.js) resets only the
 *     toolbar controls that excluded a row and repaints its selection ring.
 * But revealOnMap() called showDetail() before PTS had been recomputed under
 * the reset controls.  A filter-hidden row is absent from the previous
 * frame's PTS, so ensureOnScreen() found no point and returned; the final
 * draw() then painted the revealed point wherever the zoom/pan left it —
 * possibly entirely off-canvas.  The jurist clicked "Afficher sur la carte"
 * and still could not see where the authority sits on the map
 * (QUERY_MAP_MVP §§7-8: answer + counter-authorities + map are ONE audit
 * layer).
 *
 * This probe boots the UNMODIFIED shipped page in product/dom_shim.js and
 * drives its own showDetail()/revealOnMap()/view wiring.  It asserts:
 *   1. hidden_after_pan            - with a filter active and the view panned
 *                                    far away, the target is not in PTS and the
 *                                    detail card discloses why;
 *   2. reveal_brings_point_on_screen - revealOnMap() resets the filter AND the
 *                                    revealed point ends inside the canvas;
 *   3. reveal_pans_without_zooming - the recovery changes only the pan offset,
 *                                    never the zoom level;
 *   4. reveal_keeps_selection_and_clears_notice - selection ring + status, no
 *                                    stale notice;
 *   5. identity_reveal_keeps_identity_view - with no zoom/pan the identity
 *                                    view is untouched (no spurious offset);
 *   6. reveal_preserves_bundle_bytes - rows, clusters and geometry unchanged.
 *
 * Display-state only: no retrieval, legal-usefulness, frozen-bar or serve claim.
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
      row("rev-a", "fr", 0, -0.8, 0.6, 1, "alpha alpha", {}),
      row("rev-b", "de", 0, -0.3, 0.2, 2, "beta beta", {}),
      row("rev-c", "fr", 1, 0.5, -0.4, 3, "gamma gamma", {
        counter_status: "candidate-limiting",
        counter_evidence: "Le tribunal s'écarte de la solution précédente.",
      }),
      row("rev-d", "it", 1, 0.8, 0.7, 4, "delta delta", {}),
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

/* Two decision_ids each present in exactly one row's searchable evidence, so
   filtering on the second id provably excludes the first on ANY bundle. */
function isolatedIds(bundle) {
  const rows = bundle.decisions || [];
  const evidence = (x) => String(
    [x.decision_id, x.court, x.docket_number, x.title, x.regeste, x.snippet,
      x.full_text, x.counter_evidence, x.legal_area,
      Array.isArray(x.citation) ? x.citation.join(" ") : x.citation].join(" ")
  ).toLowerCase();
  const iso = rows.filter((d) => {
    const q = String(d.decision_id || "").trim().toLowerCase();
    return q.length >= 4 && rows.filter((x) => evidence(x).includes(q)).length === 1;
  });
  if (iso.length < 2) throw new Error("reveal_view_probe: bundle needs two isolatable decision_ids");
  return { target: iso[0].decision_id, other: iso[1].decision_id };
}

function measure(options) {
  const opts = options || {};
  const bundle = opts.bundle || syntheticBundle();
  const html = opts.html != null
    ? (opts.html.indexOf("<!DOCTYPE html") === 0 ? opts.html : fs.readFileSync(opts.html, "utf8"))
    : fs.readFileSync(HTML_PATH, "utf8");
  const page = createPage({ html, bundle, search: "" });
  const rec = recordingContext();
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => rec.ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const filter = page.registry.get("filter");
  const counterFilter = page.registry.get("counterFilter");
  const langFilter = page.registry.get("langFilter");
  const statusEl = page.registry.get("status");
  const detail = page.registry.get("detail");
  const { target, other } = isolatedIds(bundle);

  const W = () => page.evaluate("cv.width");
  const H = () => page.evaluate("cv.height");
  const view = () => JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
  const positions = () => JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))"));
  const hasPoint = (id) => page.evaluate("PTS.some(p=>p.decision_id===" + JSON.stringify(id) + ")");
  const noticeHtml = () => (detail.innerHTML || "");
  const hasNotice = () => noticeHtml().indexOf('id="detailMapNotice"') !== -1;
  const hasSelectionRing = () => rec.strokes.some((s) => s.r === 9);
  const insideCanvas = (p) => !!p && p[1] >= 0 && p[1] <= W() && p[2] >= 0 && p[2] <= H();
  const bytesOf = () => page.evaluate(
    "JSON.stringify({d:(BUNDLE.decisions||[]),c:(BUNDLE.clusters||[]),r:(BUNDLE.relations||[])})"
  );
  const geometryOf = () => JSON.stringify(
    (bundle.decisions || []).map((d) => [d.decision_id, d.x, d.y, d.cluster_id, d.rank]).sort()
  );

  const beforeBytes = bytesOf();
  const beforeGeometry = geometryOf();
  const invariants = {};
  const states = {};
  const ok = (name, condition, detail) => {
    invariants[name] = !!condition;
    if (detail !== undefined) states[name] = detail;
    return !!condition;
  };

  const resetFilters = () => {
    filter.value = "";
    counterFilter.value = "all";
    langFilter.value = "all";
    page.evaluate("draw();");
  };

  /* ---- 1/2/4: pan+zoom away, hide target by filter, reveal must land it -- */
  resetFilters();
  page.evaluate("fit();");
  /* Zoom at a corner four steps (x1.25^4 ~= 2.44) then pan 2000/1400 px so
     EVERY point is off-canvas; the target is additionally filtered out. */
  for (let i = 0; i < 4; i++) {
    cv.dispatchEvent("wheel", { clientX: 12, clientY: 12, deltaY: -100 });
  }
  cv.dispatchEvent("mousedown", { clientX: 400, clientY: 300, button: 0 });
  cv.dispatchEvent("mousemove", { clientX: 2400, clientY: 1700, button: 0 });
  cv.dispatchEvent("mouseup", { clientX: 2400, clientY: 1700, button: 0 });
  const zoomBefore = view().scale;
  filter.value = String(other).toLowerCase();
  page.evaluate("draw();");
  const allOff = positions().every((p) => p[2] < 0 || p[2] > H() || p[1] < 0 || p[1] > W());
  rec.strokes.length = 0;
  page.evaluate("openCited(" + JSON.stringify(target) + ");");
  const viewBeforeReveal = view();
  invariants.hidden_after_pan =
    zoomBefore > 1 && allOff && !hasPoint(target) && hasNotice() && !hasSelectionRing();
  states.hidden_after_pan = {
    target, other, zoom: zoomBefore, all_points_off_canvas: allOff,
    target_in_pts: hasPoint(target), notice: hasNotice(), ring: hasSelectionRing(),
    view: view(), canvas: [W(), H()],
  };

  rec.strokes.length = 0;
  page.evaluate("revealOnMap(" + JSON.stringify(target) + ");");
  const revealed = positions().find((p) => p[0] === target);
  const viewAfter = view();
  invariants.reveal_brings_point_on_screen =
    hasPoint(target) && insideCanvas(revealed) && filter.value === "" && hasNotice() === false;
  states.reveal_brings_point_on_screen = {
    target, screen: revealed ? [revealed[1], revealed[2]] : null,
    canvas: [W(), H()], view: viewAfter, filter_after: filter.value,
    notice: hasNotice(),
  };

  invariants.reveal_pans_without_zooming =
    viewAfter.scale === viewBeforeReveal.scale &&
    (viewAfter.ox !== viewBeforeReveal.ox || viewAfter.oy !== viewBeforeReveal.oy);
  states.reveal_pans_without_zooming = {
    zoom_before: viewBeforeReveal.scale, zoom_after: viewAfter.scale,
    offset_before: [viewBeforeReveal.ox, viewBeforeReveal.oy],
    offset_after: [viewAfter.ox, viewAfter.oy],
  };

  invariants.reveal_keeps_selection_and_clears_notice =
    page.evaluate("SELECTED_ID") === target && hasSelectionRing() &&
    ((statusEl && statusEl.innerHTML) || "").indexOf(target) !== -1;
  states.reveal_keeps_selection_and_clears_notice = {
    selected_id: page.evaluate("SELECTED_ID"), ring: hasSelectionRing(),
    notice: hasNotice(), status: (statusEl && statusEl.innerHTML) || "",
  };

  /* ---- 5: identity view reveals without any pan offset ------------------ */
  resetFilters();
  page.evaluate("fit();");
  filter.value = String(other).toLowerCase();
  page.evaluate("draw();");
  page.evaluate("revealOnMap(" + JSON.stringify(target) + ");");
  const identityView = view();
  const identityPos = positions().find((p) => p[0] === target);
  invariants.identity_reveal_keeps_identity_view =
    identityView.scale === 1 && identityView.ox === 0 && identityView.oy === 0 &&
    insideCanvas(identityPos) && page.evaluate("SELECTED_ID") === target;
  states.identity_reveal_keeps_identity_view = {
    view: identityView, screen: identityPos ? [identityPos[1], identityPos[2]] : null,
  };

  /* ---- 6: display state only ------------------------------------------- */
  invariants.reveal_preserves_bundle_bytes =
    bytesOf() === beforeBytes && geometryOf() === beforeGeometry;
  states.reveal_preserves_bundle_bytes = {
    bytes_equal: bytesOf() === beforeBytes, geometry_equal: geometryOf() === beforeGeometry,
  };

  const failed = Object.keys(invariants).filter((k) => !invariants[k]);
  return {
    schema: "product-reveal-view-probe/1",
    n_decisions: (bundle.decisions || []).length,
    target,
    other,
    all_invariants: failed.length === 0,
    invariants,
    failed_invariants: failed,
    states,
    claim_ceiling:
      "Display-state only: asserts that revealing a filter-hidden authority under a zoom/pan view lands on the visible canvas. No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

module.exports = { measure, syntheticBundle, isolatedIds };

if (require.main === module) {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf("--out");
  const out = outIdx >= 0 ? args[outIdx + 1] : null;
  const files = args.filter((a, i) => a !== "--out" && (outIdx < 0 || i !== outIdx + 1));
  const bundlePath = files[0] && fs.existsSync(files[0]) ? files[0] : null;
  const htmlPath = files[1] && fs.existsSync(files[1]) ? files[1] : null;
  const opts = { bundle: bundlePath ? JSON.parse(fs.readFileSync(bundlePath, "utf8")) : syntheticBundle() };
  if (htmlPath) opts.html = fs.readFileSync(htmlPath, "utf8");
  const report = measure(opts);
  const json = JSON.stringify(report, null, 2);
  if (out) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, json + "\n");
  }
  console.log(json);
  process.exit(report.all_invariants ? 0 : 1);
}
