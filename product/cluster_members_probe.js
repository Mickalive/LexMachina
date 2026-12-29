#!/usr/bin/env node
/* Probe for the focused-cluster member list on the query map.
 *
 *   node product/cluster_members_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]
 *
 * Why this exists
 * ---------------
 * Focusing a cluster card dims the other points (cycle 47627550928), but the
 * cluster's own decisions stay scattered across the map: overlapping points,
 * small branches and off-screen clusters cannot be enumerated from the canvas.
 * The shipped page now renders, for the FOCUSED cluster only, a list of its
 * member decisions (resolved from the bundle's `member_ids`, each a direct
 * link into the same detail panel a map click opens) with rank and status
 * marks, and discloses when `size` exceeds the listed ids (the server caps
 * member_ids at 50).
 *
 * This probe boots the unmodified page in product/dom_shim.js and drives the
 * page's own renderBundle()/focusCluster()/openClusterMember()/showDetail()
 * wiring.  It asserts:
 *   - no member list is rendered before a cluster is focused;
 *   - focusing a cluster renders one anchor per resolved member id (never a
 *     different cluster's rows, never duplicates);
 *   - a cluster whose declared size exceeds its listed ids discloses the
 *     omission instead of pretending the list is complete;
 *   - opening a member link opens the detail panel on that exact decision;
 *   - clearing focus removes the list;
 *   - bundle geometry is byte-identical before/after (display state only).
 *
 * It makes no legal-usefulness, retrieval, frozen-bar or serve claim.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { createPage, HTML_PATH } = require("./dom_shim");

function memberAnchors(html) {
  const out = [];
  const re = /data-member-id="([^"]+)"/g;
  let m;
  while ((m = re.exec(html || "")) !== null) out.push(m[1]);
  return out;
}

function geometry(page) {
  return page.evaluate(
    "JSON.stringify((BUNDLE.decisions||[]).map(d=>[d.decision_id,d.x,d.y,d.cluster_id]).sort())"
  );
}

function measure(opts) {
  const options = opts || {};
  if (!options.bundle) throw new Error("cluster_members_probe.measure requires a bundle");
  const html = options.html != null ? options.html : fs.readFileSync(HTML_PATH, "utf8");
  const page = createPage({ html, bundle: options.bundle, search: options.search || "" });

  // Minimal recording context: the page's draw() calls ctx methods; this probe
  // does not inspect paint, only the cluster list / detail DOM, so a no-op
  // context is enough and keeps the probe independent of canvas_probe.js.
  const noop = () => {};
  const ctx = {
    clearRect: noop, beginPath: noop, arc: noop, fill: noop, stroke: noop,
    moveTo: noop, lineTo: noop, setLineDash: noop, fillText: noop,
    measureText: () => ({ width: 0 }),
    globalAlpha: 1, fillStyle: "", strokeStyle: "", lineWidth: 1,
  };
  const cv = page.registry.get("cv");
  if (!cv) throw new Error("query.html exposes no #cv canvas to the dom_shim");
  cv.getContext = () => ctx;
  cv.getBoundingClientRect = () => ({ left: 0, top: 0, width: 800, height: 600 });

  page.runScripts();
  page.evaluate("renderBundle(__TEST_BUNDLE__);");
  page.evaluate("fit();");

  const nDecisions = page.evaluate("(BUNDLE.decisions||[]).length");
  const nClusters = page.evaluate("(BUNDLE.clusters||[]).length");
  const cluster = page.evaluate(
    "(function(){const cs=(BUNDLE.clusters||[]).slice().sort((a,b)=>Number(b.size)-Number(a.size));return cs[0]||null})()"
  );
  const before = geometry(page);
  const initialHtml = page.evaluate("document.getElementById('clusterList').innerHTML || ''");

  const base = {
    schema: "product-cluster-members-probe/1",
    n_decisions: nDecisions,
    n_clusters: nClusters,
    member_list_absent_before_focus: initialHtml.indexOf("data-cluster-members=") === -1,
    geometry_identical: true,
  };

  if (!cluster) {
    return {
      ...base,
      cluster_id: null,
      skipped: "no cluster in bundle",
      invariants: {
        member_list_absent_before_focus: base.member_list_absent_before_focus,
        members_match_bundle_member_ids: true,
        member_list_only_when_focused: true,
        member_click_opens_detail: true,
        omission_disclosed: true,
        geometry_identical: true,
      },
    };
  }

  const cid = Number(cluster.cluster_id);
  const declaredIds = Array.isArray(cluster.member_ids) ? cluster.member_ids.slice() : [];
  const decisionIds = page.evaluate("(BUNDLE.decisions||[]).map(d=>d.decision_id)");
  const decisionSet = new Set(decisionIds);
  const expectedMembers = declaredIds.filter((id) => decisionSet.has(id));
  const expectedSorted = page.evaluate(
    "(function(ids){const m=new Map((BUNDLE.decisions||[]).map(d=>[d.decision_id,d]));" +
    "const rows=ids.map(id=>m.get(id)).filter(Boolean);" +
    "rows.sort((a,b)=>(a.rank??1e9)-(b.rank??1e9)||String(a.decision_id).localeCompare(String(b.decision_id)));" +
    "return rows.map(d=>d.decision_id)})( " + JSON.stringify(expectedMembers) + " )"
  );

  page.evaluate("focusCluster(" + cid + ");");
  const focusedHtml = page.evaluate("document.getElementById('clusterList').innerHTML || ''");
  const anchors = memberAnchors(focusedHtml);
  const uniqueAnchors = [...new Set(anchors)];
  const panelMarker = focusedHtml.indexOf('data-cluster-members="' + String(cid) + '"') !== -1;

  const declaredSize = Number(cluster.size);
  const size = Number.isFinite(declaredSize) ? declaredSize : expectedSorted.length;
  const expectOmission = size > expectedSorted.length;
  const omissionText = expectOmission
    ? (String(size - expectedSorted.length) + " autre")
    : null;
  const omissionDisclosed = expectOmission
    ? focusedHtml.includes(omissionText) && focusedHtml.includes("non listée")
    : !focusedHtml.includes("non listée");

  // Drive the shipped member link handler for the first rendered member.
  const firstId = anchors[0] || null;
  let detail = { opened_id: null, opened: false, panel_contains_id: false };
  if (firstId) {
    page.evaluate("openClusterMember(" + JSON.stringify(firstId) + ");");
    const detailEl = page.registry.get("detail");
    detail = {
      opened_id: page.evaluate("SELECTED_ID"),
      opened: !!(detailEl && detailEl.style.display === "block"),
      panel_contains_id: !!(detailEl && String(detailEl.innerHTML || "").indexOf(firstId) !== -1),
    };
  }

  page.evaluate("resetClusterFocus();");
  const clearedHtml = page.evaluate("document.getElementById('clusterList').innerHTML || ''");
  const after = geometry(page);

  const invariants = {
    member_list_absent_before_focus: base.member_list_absent_before_focus,
    members_match_bundle_member_ids:
      panelMarker &&
      anchors.length === expectedSorted.length &&
      uniqueAnchors.length === anchors.length &&
      expectedSorted.every((id) => uniqueAnchors.includes(id)),
    member_list_only_when_focused:
      focusedHtml.indexOf("data-cluster-members=") !== -1 &&
      clearedHtml.indexOf("data-cluster-members=") === -1 &&
      clearedHtml.indexOf("data-member-id=") === -1,
    // With no listed member there is nothing to click, so the honest outcome
    // is that no detail panel opened (never a fabricated row).
    member_click_opens_detail: firstId
      ? detail.opened === true &&
        detail.opened_id === firstId &&
        detail.panel_contains_id === true
      : detail.opened === false && detail.opened_id === null,
    omission_disclosed: omissionDisclosed,
    geometry_identical: before === after,
  };

  return {
    ...base,
    cluster_id: cid,
    cluster_size: size,
    declared_member_ids: declaredIds.length,
    expected_members: expectedSorted,
    rendered_members: anchors,
    omission_expected: expectOmission,
    omission_disclosed: omissionDisclosed,
    detail,
    invariants,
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
    console.error("usage: node product/cluster_members_probe.js BUNDLE.json [HTML_PATH] [--run-id ID] [--out PATH]");
    process.exit(2);
  }
  const htmlPath = positional[1];
  const bundle = JSON.parse(fs.readFileSync(bundlePath, "utf8"));
  const html = htmlPath ? fs.readFileSync(htmlPath, "utf8") : undefined;
  const report = measure({ html, bundle });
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
    console.error("cluster members probe failed: " + ((err && err.stack) || err));
    process.exit(1);
  }
}

module.exports = { measure };
