#!/usr/bin/env node
/* Canvas/hover probe for the query map's point-hover evidence preview.
 *
 *   node product/hover_preview_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * MVP §7/§9 require that a point is a decision and that a decision/counter-
 * authority is inspectable.  Before this delta the only way to read a point's
 * identity, cluster, counter state or counter evidence was to CLICK it and open
 * the modal detail panel.  The shipped page now previews the point under the
 * cursor on the same map, so a jurist can audit contrary / unevidenced lines
 * without losing the overview.
 *
 * This probe boots the unmodified page in product/dom_shim.js, calls the page's
 * own renderBundle()/cv.onmousemove/cv.onclick handlers, and reports:
 *
 *   - with the pointer off any point the preview is hidden;
 *   - hovering a point shows the preview with THAT point's id, cluster and
 *     counter state, and never opens the detail panel (no accidental select);
 *   - moving to a different point replaces the preview;
 *   - moving to empty space hides it;
 *   - clicking a hovered point still opens the detail panel and dismisses the
 *     preview (hover must not block or shadow the click path);
 *   - geometry is byte-identical throughout (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function points(page) {
  return JSON.parse(
    page.evaluate(`JSON.stringify(PTS.map(p=>({
      id:p.decision_id,x:p._px,y:p._py,
      counter_status:p.counter_status,
      is_counter:(typeof isCounter==="function")?isCounter(p):false,
      cluster_id:p.cluster_id,
    })))`)
  );
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function tipState(page) {
  return JSON.parse(
    page.evaluate(`JSON.stringify({
      display:(document.getElementById('hoverTip')&&document.getElementById('hoverTip').style.display)||"none",
      html:document.getElementById('hoverTip')?document.getElementById('hoverTip').innerHTML:"",
      hover_id:(window.__LEX_HOVER__?window.__LEX_HOVER__.current():null),
      selected:(typeof SELECTED_ID!=="undefined")?SELECTED_ID:null,
      detail_display:(document.getElementById('detail')&&document.getElementById('detail').style.display)||"none",
    })`)
  );
}

function hoverAt(page, x, y) {
  page.evaluate(
    `document.getElementById('cv').onmousemove({clientX:${Number(x)},clientY:${Number(y)}});`
  );
  return tipState(page);
}

function clickAt(page, x, y) {
  page.evaluate(
    `document.getElementById('cv').onclick({clientX:${Number(x)},clientY:${Number(y)}});`
  );
  return tipState(page);
}

/** Find a screen position at least HOVER_RADIUS+margin away from every point. */
function findEmpty(page, radius) {
  const raw = page.evaluate(`(function(){
    const W=cv.width,H=cv.height,R=${Number(radius)||18},cos=[];
    for(let x=6;x<W;x+=18)for(let y=6;y<H;y+=18){
      let m=Infinity;
      for(const p of PTS){const dx=p._px-x,dy=p._py-y,d=dx*dx+dy*dy;if(d<m)m=d;}
      if(Math.sqrt(m)>R+4)return JSON.stringify({x:x,y:y,mindist:Math.sqrt(m)});
    }
    return JSON.stringify(null);
  })()`);
  return JSON.parse(raw);
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("hover_preview_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");

  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });
  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const before = geometry(page);
  const pts = points(page);
  const radius = page.evaluate("(window.__LEX_HOVER__?window.__LEX_HOVER__.radius:18)");

  const empty = findEmpty(page, radius);
  const counter = pts.find((p) => p.is_counter) || null;
  const plain = pts.find((p) => !p.is_counter) || null;
  const second = pts.find((p) => p !== plain && (!counter || p.id !== counter.id)) || null;

  const initial = tipState(page);
  const offPoint = empty ? hoverAt(page, empty.x, empty.y) : initial;

  const firstTarget = counter || plain;
  if (!firstTarget) {
    return {
      n_decisions: pts.length,
      skipped: "no point on the map to hover",
      invariants: { map_has_points: false },
    };
  }
  const first = hoverAt(page, firstTarget.x, firstTarget.y);
  const secondTarget = second || plain;
  const moved = secondTarget && secondTarget.id !== firstTarget.id
    ? hoverAt(page, secondTarget.x, secondTarget.y)
    : null;

  const clicked = clickAt(page, firstTarget.x, firstTarget.y);

  const counterTip = counter ? hoverAt(page, counter.x, counter.y) : null;
  if (counterTip) {
    page.evaluate("clearSelection();");
  }

  const after = geometry(page);

  const htmlHas = (state, needle) =>
    state && typeof state.html === "string" && state.html.indexOf(needle) >= 0;

  return {
    n_decisions: pts.length,
    n_counter_points: pts.filter((p) => p.is_counter).length,
    hover_radius: radius,
    empty_position: empty,
    initial: { display: initial.display, hover_id: initial.hover_id, selected: initial.selected },
    off_point: { display: offPoint.display, hover_id: offPoint.hover_id },
    first: {
      target: firstTarget.id,
      display: first.display,
      hover_id: first.hover_id,
      selected: first.selected,
      detail_display: first.detail_display,
      mentions_id: htmlHas(first, firstTarget.id),
      mentions_cluster: htmlHas(first, "C" + firstTarget.cluster_id),
    },
    moved: moved
      ? {
          target: secondTarget.id,
          display: moved.display,
          hover_id: moved.hover_id,
          mentions_id: htmlHas(moved, secondTarget.id),
          replaced: moved.hover_id === secondTarget.id && moved.hover_id !== first.hover_id,
        }
      : null,
    counter_tip: counter
      ? {
          target: counter.id,
          display: counterTip ? counterTip.display : null,
          hover_id: counterTip ? counterTip.hover_id : null,
          mentions_status: counterTip ? htmlHas(counterTip, String(counter.counter_status)) : false,
          states_evidence_axis: counterTip
            ? htmlHas(counterTip, "étayée") || htmlHas(counterTip, "non étayée")
            : false,
        }
      : null,
    clicked: {
      display: clicked.display,
      hover_id: clicked.hover_id,
      selected: clicked.selected,
      detail_display: clicked.detail_display,
    },
    geometry_identical: before === after,
    invariants: {
      map_has_points: pts.length > 0,
      preview_hidden_at_start:
        initial.display === "none" && initial.hover_id === null,
      empty_space_hides_preview:
        !empty || (offPoint.display === "none" && offPoint.hover_id === null),
      hover_shows_matching_preview:
        first.display === "block" &&
        first.hover_id === firstTarget.id &&
        htmlHas(first, firstTarget.id) &&
        htmlHas(first, "C" + firstTarget.cluster_id),
      hover_does_not_select:
        first.selected === null && first.detail_display !== "block",
      moving_between_points_replaces_preview:
        !moved ||
        (moved.display === "block" &&
          moved.hover_id === secondTarget.id &&
          moved.hover_id !== firstTarget.id),
      counter_preview_states_evidence:
        !counter ||
        (counterTip &&
          counterTip.display === "block" &&
          htmlHas(counterTip, String(counter.counter_status)) &&
          (htmlHas(counterTip, "étayée") || htmlHas(counterTip, "non étayée"))),
      click_after_hover_opens_detail_and_dismisses_preview:
        clicked.selected === firstTarget.id &&
        clicked.detail_display === "block" &&
        clicked.display === "none",
      geometry_identical: before === after,
    },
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
    console.error("usage: node product/hover_preview_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
  report.schema = "product-hover-preview-probe/1";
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
    console.error("hover preview probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
