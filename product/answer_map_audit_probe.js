#!/usr/bin/env node
/* DOM-level probe for the answer→map audit path (FAST-MVP clickable slice).
 *
 *   node product/answer_map_audit_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * QUERY_MAP_MVP §8 requires that "the map must remain available after the
 * answer so the user can independently audit what the AI said", and §7/§9
 * require proximity, inspection and a reset/fit view.  Three things stood in
 * the way of that audit on the shipped page:
 *
 *   1. VIEW={scale,ox,oy} was declared and reset by fit() but never applied —
 *      the map could not be zoomed or panned, so a 100–300 point result set
 *      could not be read branch by branch and "Ajuster" reset nothing;
 *   2. opening a cited source opened the panel without bringing the point back
 *      into the viewport, so a zoomed-away citation "opened" over empty canvas;
 *   3. a decision hidden by an active filter was described in a panel while
 *      being absent from the map, with no disclosure and no way back, and a
 *      citation the retrieval never returned was silently dropped from the
 *      Sources row.
 *
 * This probe boots the UNMODIFIED page in product/dom_shim.js, patches only
 * `cv.getContext("2d")` with a recording context, and drives the page's OWN
 * handlers (wheel/mousedown/mousemove/mouseup, cv.onclick, openCited,
 * revealSelected, locateSources, fit).  It measures; it never reimplements a
 * predicate.  Display state only: geometry, ranks, cluster ids and the bundle
 * are never mutated by navigation, filtering or the audit disclosures.
 *
 * It makes no retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");
const { recordingContext } = require("./canvas_probe");

/* Contract colour of the selected-point ring, verbatim from query.html. */
const SELECT_RING = "#111318";

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("answer_map_audit_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: "" });
  const cv = page.registry.get("cv");
  const detail = page.registry.get("detail");
  const langFilter = page.registry.get("langFilter");
  const answerMeta = page.registry.get("answerMeta");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  if (!detail) throw new Error("query.html exposes no #detail element to the dom_shim");
  if (!langFilter) throw new Error("query.html exposes no #langFilter element to the dom_shim");
  if (!answerMeta) throw new Error("query.html exposes no #answerMeta element to the dom_shim");

  const recording = recordingContext();
  cv.getContext = () => recording;

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const snapshot = () =>
    page.evaluate(
      "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id,d.rank]).sort())"
    );
  const before = snapshot();

  const view = () => JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
  const ptsCount = () => page.evaluate("PTS.length");
  const canvasSize = () =>
    JSON.parse(page.evaluate("JSON.stringify({w:cv.width,h:cv.height})"));

  /* The pre-transform screen formula, verbatim from the accepted page.  The
   * default view must reproduce it exactly or every accepted paint assertion
   * that keyed on screen coordinates would silently move. */
  function acceptedFormula(id) {
    return JSON.parse(
      page.evaluate(`(function(){
        const d=BUNDLE.decisions.find(x=>x.decision_id===${JSON.stringify(id)});
        const pad=46,W=cv.width-2*pad,H=cv.height-2*pad;
        return JSON.stringify({x:pad+(d.x+1)/2*W,y:pad+(1-(d.y+1)/2)*H});
      })()`)
    );
  }
  function screenOf(id) {
    return JSON.parse(
      page.evaluate(`(function(){
        const d=BUNDLE.decisions.find(x=>x.decision_id===${JSON.stringify(id)});
        const s=screenPos(d);
        return JSON.stringify({x:s.x,y:s.y});
      })()`)
    );
  }

  /* Sample of points spread across the pool, for the identity/pan legs. */
  const picks = JSON.parse(
    page.evaluate(`(function(){
      const ds=BUNDLE.decisions||[];
      const idx=[0,Math.floor(ds.length/3),Math.floor(2*ds.length/3),ds.length-1];
      const cited=((BUNDLE.answer&&BUNDLE.answer.cited_decision_ids)||[])
        .filter(id=>ds.some(d=>d.decision_id===id));
      return JSON.stringify({
        sample:idx.map(i=>ds[i]&&ds[i].decision_id).filter(Boolean),
        cited:cited,
        citedAbsent:(((BUNDLE.answer&&BUNDLE.answer.cited_decision_ids)||[])
          .filter(id=>!ds.some(d=>d.decision_id===id)))
      });
    })()`)
  );
  if (!picks.sample.length) throw new Error("fixture bundle exposed no decisions to sample");

  const states = {};

  /* ---- 0. The owner-facing legend documents the new gestures ------------
     The dom shim does not parse static markup into innerHTML (it starts every
     element empty and only script writes populate it), so the legend is read
     from the raw page bytes — the same source the python contract test reads. */
  const legendLine = String(html)
    .split("\n")
    .filter((ln) => ln.indexOf('id="legend"') !== -1)[0] || "";
  states.legend = {
    has_zoom: legendLine.indexOf("molette = zoom") !== -1,
    has_pan: legendLine.indexOf("glisser = déplacer") !== -1,
    has_reset: legendLine.indexOf("Ajuster") !== -1,
  };

  /* ---- 1. Default view is byte-identical to the accepted transform ------- */
  states.identity = picks.sample.map((id) => {
    const got = screenOf(id);
    const want = acceptedFormula(id);
    return {
      id,
      max_abs_diff: Math.max(Math.abs(got.x - want.x), Math.abs(got.y - want.y)),
    };
  });

  /* ---- 2. Wheel zooms around the cursor and keeps the world anchor ------- */
  const anchorCursor = { x: 300, y: 250 };
  const anchorBefore = JSON.parse(
    page.evaluate(`JSON.stringify(worldAt(${anchorCursor.x},${anchorCursor.y}))`)
  );
  /* A fixed decision, sampled before and after the wheel: zooming MUST move
     its paint.  This is the leg that catches a screenPos() which ignores
     VIEW — worldAt() would stay self-consistent (it is the algebraic inverse
     of whatever screenPos is) while the visible zoom did nothing. */
  const zoomSampleId = picks.sample[0];
  const zoomSampleBefore = JSON.parse(
    page.evaluate(`JSON.stringify(screenPos(BUNDLE.decisions.find(d=>d.decision_id===${JSON.stringify(zoomSampleId)})))`)
  );
  cv.dispatchEvent("wheel", { clientX: anchorCursor.x, clientY: anchorCursor.y, deltaY: -300 });
  const anchorAfter = JSON.parse(
    page.evaluate(`JSON.stringify(worldAt(${anchorCursor.x},${anchorCursor.y}))`)
  );
  const zoomSampleAfter = JSON.parse(
    page.evaluate(`JSON.stringify(screenPos(BUNDLE.decisions.find(d=>d.decision_id===${JSON.stringify(zoomSampleId)})))`)
  );
  /* screenPos ∘ worldAt must be the identity at a SECOND cursor too.  At the
     zoom cursor itself it holds trivially (anchoring the zoom makes that point
     a fixed point of the composition), so a round-trip measured only there
     would stay green even on a page whose screenPos ignores VIEW. */
  const roundTripCursor = { x: 640, y: 430 };
  const roundTrip = JSON.parse(
    page.evaluate(`JSON.stringify(screenPos(worldAt(${roundTripCursor.x},${roundTripCursor.y})))`)
  );
  states.zoom = {
    scale: page.evaluate("VIEW.scale"),
    anchor_before: anchorBefore,
    anchor_after: anchorAfter,
    anchor_drift: Math.max(
      Math.abs(anchorAfter.x - anchorBefore.x),
      Math.abs(anchorAfter.y - anchorBefore.y)
    ),
    zoom_sample_id: zoomSampleId,
    zoom_sample_before: zoomSampleBefore,
    zoom_sample_after: zoomSampleAfter,
    zoom_moved_paint:
      Math.abs(zoomSampleAfter.x - zoomSampleBefore.x) > 0.5 ||
      Math.abs(zoomSampleAfter.y - zoomSampleBefore.y) > 0.5,
    roundtrip_drift: Math.max(
      Math.abs(roundTrip.x - roundTripCursor.x),
      Math.abs(roundTrip.y - roundTripCursor.y)
    ),
    status: page.evaluate("document.getElementById('status').innerHTML||''"),
  };

  /* ---- 3. Panning at zoom, and the bounds that make losing the map
           impossible -------------------------------------------------------------- */
  const viewBeforeDrag = view();
  const worldBeforePan = JSON.parse(
    page.evaluate("JSON.stringify(screenPos(BUNDLE.decisions[0]))")
  );
  const panStart = { x: 400, y: 300 };
  cv.dispatchEvent("mousedown", { clientX: panStart.x, clientY: panStart.y });
  cv.dispatchEvent("mousemove", { clientX: panStart.x + 60, clientY: panStart.y + 30 });
  const viewAfterDrag = view();
  cv.dispatchEvent("mouseup", {});
  const worldAfterPan = JSON.parse(
    page.evaluate("JSON.stringify(screenPos(BUNDLE.decisions[0]))")
  );
  states.pan = {
    view_before_drag: viewBeforeDrag,
    view_after_drag: viewAfterDrag,
    point_screen_before: worldBeforePan,
    point_screen_after: worldAfterPan,
    screen_moved:
      Math.abs(worldAfterPan.x - worldBeforePan.x) > 1 ||
      Math.abs(worldAfterPan.y - worldBeforePan.y) > 1,
    pts_count: ptsCount(),
  };

  /* A drag that moved is a pan, never a click: it must neither steal nor clear
   * a selection.  Both clicks are driven through cv.onclick — the property a
   * browser invokes for the click event — because the shim's dispatchEvent
   * replays addEventListener registrations only.  Browser-faithful order: the
   * section-3 pan ends with the click a browser fires on release (which the
   * guard swallows), THEN a selection is made, THEN a second drag + release
   * click must preserve that selection, and a plain click with no drag still
   * selects the point under it. */
  page.evaluate(
    `cv.onclick({clientX:${panStart.x + 60},clientY:${panStart.y + 30}})`
  );
  page.evaluate("fit();");
  const preDragTarget = JSON.parse(
    page.evaluate(
      "JSON.stringify((function(){const p=PTS[3];return{x:p._px,y:p._py,id:p.decision_id}})())"
    )
  );
  page.evaluate(`cv.onclick({clientX:${preDragTarget.x},clientY:${preDragTarget.y}})`);
  const selectionBeforeDrag = page.evaluate("SELECTED_ID");
  cv.dispatchEvent("mousedown", { clientX: panStart.x, clientY: panStart.y });
  cv.dispatchEvent("mousemove", { clientX: panStart.x + 70, clientY: panStart.y + 40 });
  cv.dispatchEvent("mouseup", {});
  page.evaluate(
    `cv.onclick({clientX:${panStart.x + 70},clientY:${panStart.y + 40}})`
  );
  states.dragClick = {
    expected_preserved: preDragTarget.id,
    selection_before: selectionBeforeDrag,
    selection_after: page.evaluate("SELECTED_ID"),
    view: view(),
  };
  page.evaluate("fit();");
  const clickTarget = JSON.parse(
    page.evaluate(
      "JSON.stringify((function(){const p=PTS[4];return{x:p._px,y:p._py,id:p.decision_id}})())"
    )
  );
  page.evaluate(
    `cv.onclick({clientX:${clickTarget.x},clientY:${clickTarget.y}})`
  );
  states.plainClick = {
    expected: clickTarget.id,
    selected: page.evaluate("SELECTED_ID"),
    panel_visible: (detail.style.display || "none") === "block",
  };

  /* ---- 4. Bounds: extreme zoom stops at VIEW_MAX_SCALE, drag stops at the
           coverage bound, and fit() restores the accepted formula ---------- */
  for (let i = 0; i < 40; i++)
    cv.dispatchEvent("wheel", { clientX: 450, clientY: 300, deltaY: -500 });
  const extreme = view();
  cv.dispatchEvent("mousedown", { clientX: 450, clientY: 300 });
  cv.dispatchEvent("mousemove", { clientX: 800, clientY: 560 });
  cv.dispatchEvent("mouseup", {});
  const bounded = view();
  page.evaluate("fit();");
  const afterFit = view();
  const fitDiff = picks.sample.map((id) => {
    const got = screenOf(id);
    const want = acceptedFormula(id);
    return Math.max(Math.abs(got.x - want.x), Math.abs(got.y - want.y));
  });
  states.bounds = {
    extreme_scale: extreme.scale,
    bounded_view: bounded,
    after_fit: afterFit,
    fit_max_abs_diff: Math.max.apply(null, fitDiff),
  };

  /* ---- 5. Answer → map: opening a cited source brings the point back ----- */
  const auditId = picks.cited.length
    ? picks.cited[0]
    : picks.sample[Math.floor(picks.sample.length / 2)];
  page.evaluate("fit();");
  /* Zoom toward the corner OPPOSITE the target, so the citation provably
     leaves the canvas first — otherwise "it is visible" would be vacuous. */
  const targetWorld = JSON.parse(
    page.evaluate(`(function(){
      const d=BUNDLE.decisions.find(x=>x.decision_id===${JSON.stringify(auditId)});
      return JSON.stringify({x:d.x,y:d.y});
    })()`)
  );
  const zoomCursor = JSON.parse(
    page.evaluate(`JSON.stringify(screenPos({x:${-Math.sign(targetWorld.x || 1) * 0.85},
                                            y:${-Math.sign(targetWorld.y || 1) * 0.85}}))`)
  );
  for (let i = 0; i < 12 && page.evaluate("VIEW.scale") < 10; i++)
    cv.dispatchEvent("wheel", {
      clientX: Math.max(1, Math.min(canvasSize().w - 1, zoomCursor.x)),
      clientY: Math.max(1, Math.min(canvasSize().h - 1, zoomCursor.y)),
      deltaY: -500,
    });
  const offView = screenOf(auditId);
  const size0 = canvasSize();
  const pad0 = 46;
  const wasOffCanvas =
    offView.x < pad0 - 1 || offView.x > size0.w - pad0 + 1 ||
    offView.y < pad0 - 1 || offView.y > size0.h - pad0 + 1;
  recording.reset();
  page.evaluate(`openCited(${JSON.stringify(auditId)})`);
  const backInView = screenOf(auditId);
  const size = canvasSize();
  const pad = 46;
  states.reveal = {
    id: auditId,
    zoom_cursor: zoomCursor,
    view: view(),
    screen_before: offView,
    was_off_canvas: wasOffCanvas,
    screen_after: backInView,
    /* not just mathematically inside: the page's own draw() painted the
       selected-point ring for it after the pan */
    selected_ring_painted: recording.ops.some(
      (op) => op.kind === "stroke" && op.strokeStyle === SELECT_RING
    ),
    selected: page.evaluate("SELECTED_ID"),
    panel_visible: (detail.style.display || "none") === "block",
    inside:
      backInView.x >= pad - 1 && backInView.x <= size.w - pad + 1 &&
      backInView.y >= pad - 1 && backInView.y <= size.h - pad + 1,
  };

  /* ---- 6. A source the filter hides is disclosed, then revealed ---------- */
  const hiddenTarget = JSON.parse(
    page.evaluate(`(function(){
      const d=BUNDLE.decisions.find(x=>x.language==="de")||BUNDLE.decisions[0];
      return JSON.stringify({id:d.decision_id,language:d.language});
    })()`)
  );
  page.evaluate("fit();");
  const ptsBeforeHide = ptsCount();
  langFilter.value = hiddenTarget.language === "de" ? "fr" : "de";
  page.evaluate("draw();");
  const ptsWhileHidden = ptsCount();
  page.evaluate(`openCited(${JSON.stringify(hiddenTarget.id)})`);
  const hiddenHtml = detail.innerHTML || "";
  states.hidden = {
    id: hiddenTarget.id,
    language: hiddenTarget.language,
    pts_before: ptsBeforeHide,
    pts_while_hidden: ptsWhileHidden,
    disclosure_present: hiddenHtml.indexOf("Hors carte") !== -1,
    wiring_present: hiddenHtml.indexOf('onclick="return revealSelected()"') !== -1,
    selected: page.evaluate("SELECTED_ID"),
    panel_visible: (detail.style.display || "none") === "block",
  };
  page.evaluate("revealSelected();");
  const revealedHtml = detail.innerHTML || "";
  states.revealed = {
    lang_filter: langFilter.value,
    pts_after: ptsCount(),
    disclosure_gone: revealedHtml.indexOf("Hors carte") === -1,
    still_selected: page.evaluate("SELECTED_ID"),
    status: page.evaluate("document.getElementById('status').innerHTML||''"),
  };

  /* ---- 7. A citation the retrieval never returned is disclosed, not
           silently dropped.  The fixture's own answer may cite only retrieved
           decisions, so the probe injects one absent id into a COPY of the
           bundle (a synthetic answer, never the committed bytes) and drives the
           real renderAnswer/openCited. ------------------------------------ */
  page.evaluate("clearSelection();");
  const synth = JSON.parse(JSON.stringify(options.bundle));
  synth.answer = Object.assign({}, synth.answer, {
    cited_decision_ids: ((synth.answer && synth.answer.cited_decision_ids) || []).concat(
      ["bge_NOT_RETRIEVED_999"]
    ),
  });
  page.evaluate("renderBundle(" + JSON.stringify(synth) + ");");
  const absentMeta = answerMeta.innerHTML || "";
  page.evaluate('openCited("bge_NOT_RETRIEVED_999")');
  states.absent = {
    id: "bge_NOT_RETRIEVED_999",
    disclosed_in_sources: absentMeta.indexOf("bge_NOT_RETRIEVED_999") !== -1,
    absent_block: absentMeta.indexOf("answerAbsent") !== -1,
    data_id_wired: absentMeta.indexOf('data-id="bge_NOT_RETRIEVED_999"') !== -1,
    status_says_absent:
      (page.evaluate("document.getElementById('status').innerHTML||''")).indexOf(
        "Citation hors carte"
      ) !== -1,
    panel_opened: (detail.style.display || "none") === "block",
  };

  /* ---- 8. "Localiser sur la carte" fits the answer's own sources -------- */
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");
  const metaBefore = answerMeta.innerHTML || "";
  const viewBeforeLocate = view();
  page.evaluate("locateSources();");
  const viewAfterLocate = view();
  const citedOnMap = JSON.parse(
    page.evaluate(`(function(){
      const ids=new Set((BUNDLE.answer&&BUNDLE.answer.cited_decision_ids)||[]);
      return JSON.stringify(PTS.filter(p=>ids.has(p.decision_id))
        .map(p=>({id:p.decision_id,x:p._px,y:p._py})));
    })()`)
  );
  states.locate = {
    control_in_sources: metaBefore.indexOf('onclick="return locateSources()"') !== -1,
    view_before: viewBeforeLocate,
    view_after: viewAfterLocate,
    cited_on_map: citedOnMap,
    all_cited_visible: citedOnMap.every(
      (p) => p.x >= pad - 1 && p.x <= size.w - pad + 1 && p.y >= pad - 1 && p.y <= size.h - pad + 1
    ),
    status: page.evaluate("document.getElementById('status').innerHTML||''"),
  };

  /* ---- 9. A new question resets the view (per-query display state) ------ */
  page.evaluate("fit();");
  for (let i = 0; i < 5; i++)
    cv.dispatchEvent("wheel", { clientX: 450, clientY: 300, deltaY: -500 });
  const zoomedBeforeBundle = view();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  states.newBundle = { before: zoomedBeforeBundle, after: view() };

  const after = snapshot();
  const geometryIdentical = before === after;

  const invariants = {
    legend_documents_the_navigation:
      states.legend.has_zoom === true &&
      states.legend.has_pan === true &&
      states.legend.has_reset === true,
    default_view_matches_accepted_transform: states.identity.every(
      (s) => s.max_abs_diff < 1e-9
    ),
    wheel_zoom_keeps_the_cursor_anchor:
      states.zoom.scale > 1 &&
      states.zoom.anchor_drift < 1e-9 &&
      states.zoom.roundtrip_drift < 1e-9 &&
      states.zoom.zoom_moved_paint === true,
    /* Clamped AND actually engaged: without the wheel handler the scale never
       leaves 1, which is inside the clamp — asserting only "<= 12" would be
       vacuously true on a page with no zoom at all. */
    zoom_is_clamped:
      states.bounds.extreme_scale <= 12 + 1e-9 && states.bounds.extreme_scale > 1,
    pan_moves_the_paint_and_is_clamped:
      states.pan.screen_moved === true &&
      Math.abs(states.pan.view_after_drag.ox) <= states.pan.view_after_drag.scale - 1 + 1e-9 &&
      Math.abs(states.pan.view_after_drag.oy) <= states.pan.view_after_drag.scale - 1 + 1e-9,
    drag_is_not_a_click:
      states.dragClick.selection_before === states.dragClick.expected_preserved &&
      states.dragClick.selection_after === states.dragClick.selection_before &&
      states.plainClick.selected === states.plainClick.expected &&
      states.plainClick.panel_visible === true,
    fit_restores_the_accepted_transform:
      states.bounds.after_fit.scale === 1 &&
      states.bounds.after_fit.ox === 0 &&
      states.bounds.after_fit.oy === 0 &&
      states.bounds.fit_max_abs_diff < 1e-9,
    opening_a_source_brings_it_into_view:
      states.reveal.selected === auditId &&
      states.reveal.panel_visible === true &&
      states.reveal.was_off_canvas === true &&
      states.reveal.selected_ring_painted === true &&
      states.reveal.inside === true,
    a_filtered_source_is_disclosed_and_revealed:
      states.hidden.disclosure_present === true &&
      states.hidden.wiring_present === true &&
      states.hidden.selected === hiddenTarget.id &&
      states.hidden.pts_while_hidden < states.hidden.pts_before &&
      states.revealed.disclosure_gone === true &&
      states.revealed.lang_filter === "all" &&
      states.revealed.pts_after === states.hidden.pts_before &&
      states.revealed.still_selected === hiddenTarget.id,
    an_absent_citation_is_disclosed_not_dropped:
      states.absent.disclosed_in_sources === true &&
      states.absent.absent_block === true &&
      states.absent.data_id_wired === true &&
      states.absent.status_says_absent === true &&
      states.absent.panel_opened === false,
    locate_sources_fits_every_cited_point:
      states.locate.control_in_sources === true &&
      states.locate.cited_on_map.length > 0 &&
      states.locate.all_cited_visible === true,
    new_bundle_resets_the_view:
      states.newBundle.before.scale > 1 &&
      states.newBundle.after.scale === 1 &&
      states.newBundle.after.ox === 0 &&
      states.newBundle.after.oy === 0,
    navigation_never_mutates_geometry: geometryIdentical,
    navigation_never_deletes_a_point: states.pan.pts_count === nDecisions,
  };

  return {
    schema: "product-answer-map-audit-probe/1",
    run_id: options.runId || null,
    bundle: options.bundlePath || null,
    n_decisions: nDecisions,
    picks,
    states,
    geometry_identical: geometryIdentical,
    invariants,
    all_invariants: Object.values(invariants).every(Boolean),
    claim_ceiling:
      "Display-state only: asserts what the shipped page does with real navigation and audit events on an already-drawn bundle. No retrieval, legal-usefulness, frozen-bar or serve claim.",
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
    console.error("usage: node product/answer_map_audit_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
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
