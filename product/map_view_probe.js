#!/usr/bin/env node
/* DOM-level probe for the query map's view control (zoom / pan / fit-as-reset).
 *
 *   node product/map_view_probe.js --synthetic [--run-id ID] [--out PATH]
 *   node product/map_view_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * The MVP map holds 100-300 query-specific decisions (QUERY_MAP_MVP §2/§7) and
 * §9 asks for "reset / fit view".  Before this leg the shipped page had no view
 * at all: VIEW was written by fit() and read by nothing, so overlapping points
 * could never be separated and "Ajuster" always reset an unchanging view.
 * The page now applies one display-only screen-space transform (zoom at the
 * cursor, drag to pan, +/-/buttons, fit restores the identity view).
 *
 * This probe boots the unmodified page in product/dom_shim.js and drives the
 * page's OWN wheel/mousedown/mousemove/mouseup/click/keydown wiring through
 * dispatchEvent.  It proves, on a synthetic bundle and on a real shipped
 * bundle:
 *
 *   1. identity view  - the default rendering is the pre-zoom formula, exactly;
 *   2. cursor anchor  - a wheel zoom leaves the point under the cursor put;
 *   3. pan            - a drag translates every point by exactly (dx, dy);
 *   4. drag != click  - the release of a drag never selects a decision;
 *   5. hit test       - a click at a zoomed point's screen position opens THAT
 *                       decision (the transform reaches selection, not just paint);
 *   6. fit            - "Ajuster" restores the identity view and the ×readout;
 *   7. clamps         - the zoom buttons stop at VIEW_MIN / VIEW_MAX;
 *   8. keyboard       - +/-/0 drive the same view as the wheel and buttons;
 *   9. on-screen      - opening an authority the view panned off-canvas brings
 *                       it back into the canvas (answer -> map audit loop);
 *  10. bytes          - decisions/clusters/relations are byte-identical
 *                       throughout (display state only).
 *
 * It makes no retrieval, legal-usefulness, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

/* A deterministic bundle: 14 decisions spread over the full [-1,1] field, two
   clusters, one evidenced counter row, one cited row, one relation pair.  No
   fixture dependency, so the synthetic leg runs on a bare checkout. */
function syntheticBundle() {
  const decisions = [];
  const N = 14;
  for (let i = 0; i < N; i++) {
    const x = -0.92 + (1.84 * i) / (N - 1);
    const y = i % 2 === 0 ? -0.7 + 0.13 * i : 0.7 - 0.13 * i;
    decisions.push({
      decision_id: "syn_" + String(i + 1).padStart(2, "0"),
      x: Number(x.toFixed(4)),
      y: Number(y.toFixed(4)),
      cluster_id: i % 2,
      rank: i + 1,
      court: i % 3 === 0 ? "TF" : "GE",
      language: ["de", "fr", "it"][i % 3],
      decision_date: "2019-0" + ((i % 9) + 1) + "-1",
      snippet: "Extrait synthétique " + (i + 1),
      counter_status: i === 5 ? "limiting" : i === 9 ? "cited" : "none",
      counter_evidence: i === 5 ? "synthetic contrary span" : "",
      counter_evidence_verified: i === 5,
      counter_uncertainty: i === 5 ? 0.4 : null,
      citation: ["syn_" + String(i + 1).padStart(2, "0")],
      canonical_url: "https://example.invalid/dec/" + (i + 1),
    });
  }
  return {
    query: "synthetic view probe",
    decisions,
    clusters: [
      { cluster_id: 0, size: 7, label: "branche A", member_ids: decisions.filter((d) => d.cluster_id === 0).map((d) => d.decision_id) },
      { cluster_id: 1, size: 7, label: "branche B", member_ids: decisions.filter((d) => d.cluster_id === 1).map((d) => d.decision_id) },
    ],
    relations: [{ source: "syn_01", target: "syn_02", kind: "citation", confidence: 0.8 }],
    answer: { text: "Réponse synthétique.", cited_decision_ids: ["syn_01"], statements: [] },
    provenance: {},
  };
}

function loadBundle(arg) {
  return JSON.parse(fs.readFileSync(path.resolve(arg), "utf8"));
}

function measure(opts) {
  const options = opts || {};
  const bundle = options.bundle;
  if (!bundle) throw new Error("map_view_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle, search: "" });
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);fit();");

  const invariants = {};
  const details = {};
  const ok = (name, condition, detail) => {
    invariants[name] = !!condition;
    if (detail !== undefined) details[name] = detail;
    return !!condition;
  };

  const W = () => page.evaluate("cv.width");
  const H = () => page.evaluate("cv.height");
  const view = () => JSON.parse(page.evaluate("JSON.stringify(VIEW)"));
  const positions = () => JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>[p.decision_id,p._px,p._py]))"));
  const bytes = () =>
    page.evaluate(
      "JSON.stringify({d:(BUNDLE.decisions||[]),c:(BUNDLE.clusters||[]),r:(BUNDLE.relations||[])})"
    );
  /* The pre-zoom screen formula, computed INDEPENDENTLY here: pad 46, normalized
     [-1,1] field mapped into the padded canvas.  If applyView ever leaks into
     the identity path, this comparison fails. */
  const identityPos = (id) =>
    JSON.parse(
      page.evaluate(
        "(function(id){const d=BUNDLE.decisions.find(x=>x.decision_id===id);const pad=46," +
          "W=cv.width-2*pad,H=cv.height-2*pad;" +
          "return JSON.stringify([pad+(d.x+1)/2*W,pad+(1-(d.y+1)/2)*H]);})(" + JSON.stringify(id) + ")"
      )
    );

  const bytesBefore = bytes();
  const ids = JSON.parse(page.evaluate("JSON.stringify(PTS.map(p=>p.decision_id))"));
  if (!ids.length) throw new Error("bundle renders no points; nothing to probe");

  /* ---- 1. identity view ------------------------------------------------ */
  {
    const v = view();
    const pos = positions();
    let maxDelta = 0;
    for (const [id, px, py] of pos) {
      const [ix, iy] = identityPos(id);
      maxDelta = Math.max(maxDelta, Math.abs(px - ix), Math.abs(py - iy));
    }
    ok(
      "identity_default",
      v.scale === 1 && v.ox === 0 && v.oy === 0 && maxDelta < 1e-9,
      { view: v, max_delta_vs_pre_zoom_formula: maxDelta, n_points: pos.length }
    );
  }

  /* Pick two well-separated points for the geometric invariants. */
  const pick = JSON.parse(
    page.evaluate(`(function(){
      const ps=PTS.slice();
      let a=ps[0],b=ps[ps.length-1];
      for(const p of ps){if(Math.abs(p._px-a._px)+Math.abs(p._py-a._py)>0){b=p;break}}
      return JSON.stringify({a:a.decision_id,b:b.decision_id});
    })()`)
  );

  /* ---- 2. wheel zoom keeps the point under the cursor ------------------- */
  {
    const beforePos = positions();
    const before = view();
    const [ax, ay] = beforePos.find((p) => p[0] === pick.a).slice(1);
    const [obx, oby] = beforePos.find((p) => p[0] === pick.b).slice(1);
    cv.dispatchEvent("wheel", { clientX: ax, clientY: ay, deltaY: -100 });
    const after = view();
    const posAfter = positions();
    const [nax, nay] = posAfter.find((p) => p[0] === pick.a).slice(1);
    const [nbx, nby] = posAfter.find((p) => p[0] === pick.b).slice(1);
    const cx = W() / 2, cy = H() / 2;
    const anchorDelta = Math.abs(nax - ax) + Math.abs(nay - ay);
    /* Cursor-anchored zoom: new = c + (old - m)*k + (m - c).  The anchor point
       (old == m) is therefore fixed, and every other point scales about it. */
    const wantX = cx + (obx - ax) * after.scale + (ax - cx);
    const wantY = cy + (oby - ay) * after.scale + (ay - cy);
    const scaleDelta = Math.abs(nbx - wantX) + Math.abs(nby - wantY);
    ok(
      "wheel_anchor_invariant",
      after.scale === before.scale * 1.25 &&
        after.scale > before.scale &&
        anchorDelta < 1e-6 &&
        scaleDelta < 1e-6,
      { scale_before: before.scale, scale_after: after.scale, anchor_delta: anchorDelta, scale_delta: scaleDelta }
    );
  }

  /* ---- 3. drag pans every point by exactly (dx, dy) --------------------- */
  {
    const before = positions();
    cv.dispatchEvent("mousedown", { clientX: 120, clientY: 110, button: 0 });
    cv.dispatchEvent("mousemove", { clientX: 160, clientY: 130, button: 0 });
    cv.dispatchEvent("mousemove", { clientX: 220, clientY: 170, button: 0 });
    cv.dispatchEvent("mouseup", { clientX: 220, clientY: 170, button: 0 });
    const after = positions();
    let maxDelta = 0;
    for (let i = 0; i < before.length; i++) {
      maxDelta = Math.max(maxDelta, Math.abs(after[i][1] - before[i][1] - 100), Math.abs(after[i][2] - before[i][2] - 60));
    }
    ok("drag_pan_translation", maxDelta < 1e-6, { dx: 100, dy: 60, max_delta: maxDelta });
  }

  /* ---- 4. the release of a drag is not a click --------------------------
     The drag starts ON a point and ends 60/40 px away; because the pan moves
     the map by exactly that delta, the released cursor sits precisely on the
     same point again.  Without the suppression the release would therefore
     SELECT that decision - which is exactly what this invariant forbids. */
  {
    page.evaluate("clearSelection();");
    const target = ids[0];
    const [sx, sy] = positions().find((p) => p[0] === target).slice(1);
    cv.dispatchEvent("mousedown", { clientX: sx, clientY: sy, button: 0 });
    cv.dispatchEvent("mousemove", { clientX: sx + 60, clientY: sy + 40, button: 0 });
    cv.dispatchEvent("mouseup", { clientX: sx + 60, clientY: sy + 40, button: 0 });
    cv.onclick({ clientX: sx + 60, clientY: sy + 40 });
    const selected = page.evaluate("SELECTED_ID");
    const detailShown = page.evaluate("(document.getElementById('detail').style.display||'')==='block'");
    ok("drag_not_a_click", selected === null && !detailShown, {
      dragged_from: target,
      selected_after_drag_click: selected,
    });
  }

  /* ---- 5. hit test follows the transform ------------------------------- */
  {
    const target = ids[Math.min(3, ids.length - 1)];
    const [tx, ty] = positions().find((p) => p[0] === target).slice(1);
    cv.onclick({ clientX: tx, clientY: ty });
    const selected = page.evaluate("SELECTED_ID");
    ok("zoomed_hit_test_opens_that_decision", selected === target, {
      clicked: target,
      selected,
      at: [tx, ty],
      view: view(),
    });
    page.evaluate("clearSelection();");
  }

  /* ---- 6. fit restores the identity view + readout ---------------------- */
  {
    page.evaluate("fit();");
    const v = view();
    const pos = positions();
    let maxDelta = 0;
    for (const [id, px, py] of pos) {
      const [ix, iy] = identityPos(id);
      maxDelta = Math.max(maxDelta, Math.abs(px - ix), Math.abs(py - iy));
    }
    const readout = page.evaluate("(document.getElementById('viewZoom')||{}).textContent||''");
    ok(
      "fit_resets_view",
      v.scale === 1 && v.ox === 0 && v.oy === 0 && maxDelta < 1e-9 && readout === "×1.00",
      { view: v, max_delta: maxDelta, readout }
    );
  }

  /* ---- 7. zoom buttons clamp at VIEW_MIN / VIEW_MAX --------------------- */
  {
    const zoomIn = page.registry.get("zoomIn");
    const zoomOut = page.registry.get("zoomOut");
    if (!zoomIn || !zoomOut) {
      ok("zoom_button_clamps", false, "toolbar exposes no #zoomIn / #zoomOut control");
    } else {
      for (let i = 0; i < 12; i++) zoomIn.click();
      const atMax = view().scale;
      for (let i = 0; i < 30; i++) zoomOut.click();
      const atMin = view().scale;
      ok("zoom_button_clamps", atMax === 8 && atMin === 1, { at_max: atMax, at_min: atMin });
      page.evaluate("fit();");
    }
  }

  /* ---- 8. keyboard path: +/- zoom, 0 resets ----------------------------- */
  {
    cv.dispatchEvent("keydown", { key: "+" });
    const zoomed = view().scale;
    cv.dispatchEvent("keydown", { key: "0" });
    const reset = view();
    ok("keyboard_zoom_and_reset", zoomed > 1 && reset.scale === 1 && reset.ox === 0 && reset.oy === 0, {
      after_plus: zoomed,
      after_zero: reset,
    });
  }

  /* ---- 9. opening an off-canvas authority brings it into view ----------- */
  {
    cv.dispatchEvent("mousedown", { clientX: 450, clientY: 300, button: 0 });
    cv.dispatchEvent("mousemove", { clientX: 2450, clientY: 1700, button: 0 });
    cv.dispatchEvent("mouseup", { clientX: 2450, clientY: 1700, button: 0 });
    const off = JSON.parse(
      page.evaluate(`(function(){
        const ps=PTS.filter(p=>p._px<0||p._px>cv.width||p._py<0||p._py>cv.height);
        return JSON.stringify(ps.length?ps[0].decision_id:null);
      })()`)
    );
    if (!off) {
      ok("detail_brings_point_on_screen", false, "the drag left no point off-canvas to test with");
    } else {
      page.evaluate("showDetail(" + JSON.stringify(off) + ");");
      const pos = positions().find((p) => p[0] === off);
      const inside = pos[1] >= 0 && pos[1] <= W() && pos[2] >= 0 && pos[2] <= H();
      const detailShown = page.evaluate("(document.getElementById('detail').style.display||'')==='block'");
      ok("detail_brings_point_on_screen", inside && detailShown, {
        decision_id: off,
        screen: [pos[1], pos[2]],
        canvas: [W(), H()],
        view: view(),
      });
      page.evaluate("clearSelection();fit();");
    }
  }

  /* ---- 10. display state only ------------------------------------------ */
  {
    const unchanged = bytes() === bytesBefore;
    ok("bundle_bytes_unchanged", unchanged, { bytes_equal: unchanged });
  }

  const failed = Object.keys(invariants).filter((k) => !invariants[k]);
  return {
    probe: "map_view",
    run_id: options.runId || null,
    bundle_path: options.bundlePath || null,
    n_decisions: JSON.parse(page.evaluate("JSON.stringify((BUNDLE.decisions||[]).length)")),
    n_clusters: JSON.parse(page.evaluate("JSON.stringify((BUNDLE.clusters||[]).length)")),
    canvas: [W(), H()],
    invariants,
    details,
    failed_invariants: failed,
    all_invariants: failed.length === 0,
    claim_ceiling:
      "Display-state only: asserts the view transform the shipped page applies to an already-drawn bundle. " +
      "No retrieval, legal-usefulness, frozen-bar or serve claim.",
  };
}

function main() {
  const argv = process.argv.slice(2);
  let bundlePath = null;
  let htmlPath = null;
  let runId = null;
  let outPath = null;
  let synthetic = false;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--run-id") runId = argv[++i];
    else if (a === "--out") outPath = argv[++i];
    else if (a === "--html") htmlPath = argv[++i];
    else if (a === "--synthetic") synthetic = true;
    else if (!bundlePath) bundlePath = a;
    else if (!htmlPath) htmlPath = a;
  }
  if (!synthetic && !bundlePath) {
    console.error(
      "usage: node product/map_view_probe.js --synthetic [--html PAGE] [--out PATH] | BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]"
    );
    process.exit(2);
  }
  const report = measure({
    bundle: synthetic ? syntheticBundle() : loadBundle(bundlePath),
    bundlePath: synthetic ? "synthetic" : bundlePath,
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

module.exports = { measure, syntheticBundle };
