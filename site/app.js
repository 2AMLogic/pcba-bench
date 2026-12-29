/* pcba-bench 2-mode bench controller -- deterministic hydration over embedded #pcba-bench-data.
   Zero external dependencies; hard visual cuts only. */
(function () {
  "use strict";

  const dataEl = document.getElementById("pcba-bench-data");
  if (!dataEl) return;

  let DATA;
  try {
    DATA = JSON.parse(dataEl.textContent);
  } catch (err) {
    console.error("Failed to parse #pcba-bench-data:", err);
    return;
  }

  const hasV3 = Boolean(DATA.v3_full && DATA.v3_full.combos && DATA.v3_full.combos.length > 0);

  const state = {
    mode: "leaderboard", // "leaderboard" | "boards"
    view: hasV3 ? "v3" : "v2", // "v3" or "v2"
    yAxis: "suite", // "suite" | "mfr"
    xAxis: "cost_usd", // "cost_usd" | "time_min" | "tool_min" | "tokens_m"
    pairLines: true,
    showFrontier: true,
    sortField: "default",
    sortAsc: true,
    highlightedKey: null,
    selectedBoardId: DATA.boards.length ? DATA.boards[0].id : "00-simple-led",
    inspectorTab: "brief" // "brief" | "reqs" (single-pane tabbed spec only)
  };

  const AXIS_META = {
    suite: { label: "Suite Score (0-100)", short: "Suite", fmt: (v) => (v == null ? "–" : v.toFixed(1)), min0: true, maxHint: 100 },
    mfr: { label: "Manufacturable (/10)", short: "Mfr", fmt: (v) => (v == null ? "–" : String(Math.round(v * 10) / 10) + "/10"), min0: true, maxHint: 10 },
    cost_usd: { label: "Cost ($ USD)", short: "Cost", fmt: (v) => (v == null ? "–" : "$" + v.toFixed(2)), min0: true },
    time_min: { label: "Wall Time (min)", short: "Time", fmt: (v) => (v == null ? "–" : Math.round(v) + "m"), min0: true },
    tool_min: { label: "In-Tool Time (min)", short: "In Tools", fmt: (v) => (v == null ? "–" : Math.round(v) + "m"), min0: true },
    tokens_m: { label: "Tokens (M)", short: "Tokens", fmt: (v) => (v == null ? "–" : v.toFixed(1) + "M"), min0: true }
  };

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtUsd(val, reported) {
    if (val == null) return "–";
    return "$" + val.toFixed(2) + (reported ? "*" : "");
  }

  function fmtMin(val, dec) {
    if (val == null) return "–";
    return dec ? val.toFixed(dec) : String(Math.round(val));
  }

  function fmtTok(valM) {
    if (valM == null) return "–";
    return valM.toFixed(1);
  }

  function tkBadgeClass(track) {
    if (track === "bare") return "tk-badge tk-bare";
    if (track === "kicad-tools") return "tk-badge tk-kicad-tools";
    return "tk-badge tk-kicad-tools-cli";
  }

  function shortTk(track) {
    if (track === "kicad-tools") return "kct";
    if (track === "kicad-tools-cli") return "cli";
    return track;
  }

  function heatClass(attempted, score, mfr) {
    if (!attempted || score == null) return "heat-none";
    if (mfr) return "heat-mfr";
    if (score >= 85) return "heat-high";
    if (score >= 60) return "heat-mid";
    return "heat-low";
  }

  function activeDataset() {
    if (state.view === "v3" && hasV3) {
      return DATA.v3_full;
    }
    return DATA.v2_archived;
  }

  function matrixDataset() {
    if (state.view === "v3" && DATA.v3_full.runs && DATA.v3_full.runs.length > 0) {
      return { runs: DATA.v3_full.runs, label: "Protocol v3 (open-ended)" };
    }
    return { runs: DATA.v2_archived.runs, label: "Archived v2 · 60m" };
  }

  function setMode(mode) {
    state.mode = mode;
    const tabLb = document.getElementById("tab-mode-leaderboard");
    const tabBd = document.getElementById("tab-mode-boards");
    const paneLb = document.getElementById("mode-leaderboard");
    const paneBd = document.getElementById("mode-boards");

    if (tabLb && tabBd) {
      const isLb = mode === "leaderboard";
      tabLb.classList.toggle("active", isLb);
      tabLb.setAttribute("aria-selected", isLb ? "true" : "false");
      tabBd.classList.toggle("active", !isLb);
      tabBd.setAttribute("aria-selected", !isLb ? "true" : "false");
    }
    if (paneLb && paneBd) {
      paneLb.classList.toggle("hidden", mode !== "leaderboard");
      paneBd.classList.toggle("hidden", mode !== "boards");
    }
  }

  function compute2DFrontier(combos, xKey, yKey) {
    let pts = combos
      .filter((c) => c[xKey] != null && c[yKey] != null && (state.view === "v2" || c.complete_suite))
      .map((c) => ({ key: c.key, x: c[xKey], y: c[yKey], combo: c }));
    if (pts.some((p) => p.y > 0)) {
      pts = pts.filter((p) => p.y > 0);
    }
    const front = pts.filter(
      (p) => !pts.some((o) => o.key !== p.key && o.x <= p.x && o.y >= p.y && (o.x < p.x || o.y > p.y))
    );
    front.sort((a, b) => a.x - b.x || b.y - a.y);
    return front;
  }

  const LABEL_CANDIDATES = [
    [10, -8, "start"],
    [10, 15, "start"],
    [10, 4, "start"],
    [-10, -8, "end"],
    [-10, 15, "end"],
    [-10, 4, "end"],
    [10, 20, "start"],
    [-10, 20, "end"],
    [0, -12, "middle"],
    [0, 18, "middle"],
    [12, -23, "start"],
    [12, 29, "start"],
    [-12, -23, "end"],
    [-12, 29, "end"],
    [28, -8, "start"],
    [28, 15, "start"],
    [-28, -8, "end"],
    [-14, -38, "end"],
    [-14, -53, "end"],
    [-14, -68, "end"],
    [14, -38, "start"],
    [14, 44, "start"],
    [-14, 44, "end"]
  ];

  function segsIntersect(ax, ay, bx, by, cx, cy, dx, dy) {
    const ccw = (p1x, p1y, p2x, p2y, p3x, p3y) =>
      (p3y - p1y) * (p2x - p1x) - (p2y - p1y) * (p3x - p1x);
    const d1 = ccw(cx, cy, dx, dy, ax, ay);
    const d2 = ccw(cx, cy, dx, dy, bx, by);
    const d3 = ccw(ax, ay, bx, by, cx, cy);
    const d4 = ccw(ax, ay, bx, by, dx, dy);
    return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
  }

  function segIntersectsBox(x1, y1, x2, y2, bx0, by0, bx1, by1) {
    const steps = 20;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const px = x1 + (x2 - x1) * t;
      const py = y1 + (y2 - y1) * t;
      if (px >= bx0 && px <= bx1 && py >= by0 && py <= by1) {
        return true;
      }
    }
    return false;
  }

  function boxOverlapArea(a, b) {
    const ix = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0]));
    const iy = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
    return ix * iy;
  }

  function renderScatterPlot() {
    const svgSlot = document.getElementById("pareto-svg-slot");
    const titleEl = document.getElementById("plot-title-text");
    const readoutEl = document.getElementById("plot-readout");
    if (!svgSlot) return;

    const ds = activeDataset();
    const combos = ds.combos || [];
    const xMeta = AXIS_META[state.xAxis];
    const yMeta = AXIS_META[state.yAxis];
    const dsLabel = state.view === "v3" && hasV3 ? "Protocol v3" : "Archived v2 (60m)";
    if (titleEl) {
      titleEl.textContent = `${yMeta.label} vs ${xMeta.label} · ${dsLabel}`;
    }

    if (!combos.length) {
      svgSlot.innerHTML = "";
      return;
    }

    const W = 640;
    const H = 384;
    const padL = 52;
    const padR = 26;
    const padT = 28;
    const padB = 44;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const xs = combos.map((c) => c[state.xAxis]).filter((v) => v != null);
    const ys = combos.map((c) => c[state.yAxis]).filter((v) => v != null);

    let xMin = 0;
    let xMax = xs.length ? Math.max(...xs) : 10;
    if (xMax === xMin) xMax = xMin + 10;
    const sameX = xs.length > 0 && Math.min(...xs) === Math.max(...xs);
    if (sameX) {
      const v = xs[0];
      xMin = Math.max(0, v - 20);
      xMax = v + 20;
    } else {
      xMax = xMax * 1.12;
    }

    const yMin = 0;
    const yMax = yMeta.maxHint || (ys.length ? Math.max(...ys) * 1.1 : 100);

    const sx = (v) => padL + ((v - xMin) / (xMax - xMin)) * plotW;
    const sy = (v) => padT + plotH - ((v - yMin) / (yMax - yMin)) * plotH;

    const parts = [];
    parts.push(`<svg id="pareto-svg" class="pareto-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(yMeta.label)} versus ${esc(xMeta.label)} scatter plot">`);

    const yTicks = state.yAxis === "mfr" ? [0, 2, 4, 6, 8, 10] : [0, 20, 40, 60, 80, 100];
    for (const yv of yTicks) {
      const py = sy(yv).toFixed(1);
      parts.push(`<line x1="${padL}" y1="${py}" x2="${W - padR}" y2="${py}" stroke="#232a36" stroke-width="1"/>`);
      parts.push(`<text x="${padL - 8}" y="${(Number(py) + 4).toFixed(1)}" text-anchor="end" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${yv}</text>`);
    }

    const xTickCount = 5;
    for (let i = 0; i <= xTickCount; i++) {
      const xv = xMin + ((xMax - xMin) * i) / xTickCount;
      const px = sx(xv).toFixed(1);
      parts.push(`<line x1="${px}" y1="${padT}" x2="${px}" y2="${H - padB}" stroke="#232a36" stroke-width="1"/>`);
      const lbl = state.xAxis === "cost_usd" ? "$" + xv.toFixed(0) : xv.toFixed(0);
      parts.push(`<text x="${px}" y="${H - padB + 17}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${esc(lbl)}</text>`);
    }

    parts.push(`<rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="none" stroke="#232a36" stroke-width="1"/>`);
    parts.push(`<text x="${padL + plotW / 2}" y="${H - 8}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${esc(xMeta.label)} (lower is cheaper / faster -&gt;)</text>`);
    parts.push(`<text x="15" y="${padT + plotH / 2}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11" transform="rotate(-90 15 ${padT + plotH / 2})">${esc(yMeta.label)}</text>`);

    const frontSegs = [];
    if (state.showFrontier) {
      const front = compute2DFrontier(combos, state.xAxis, state.yAxis);
      if (front.length >= 1) {
        const d = [];
        for (let i = 0; i < front.length; i++) {
          const fxNum = sx(front[i].x);
          const fyNum = sy(front[i].y);
          const fx = fxNum.toFixed(1);
          const fy = fyNum.toFixed(1);
          if (i === 0) {
            d.push(`M ${fx} ${(H - padB).toFixed(1)} L ${fx} ${fy}`);
            frontSegs.push([fxNum, H - padB, fxNum, fyNum]);
          } else {
            const prevXNum = sx(front[i - 1].x);
            const prevYNum = sy(front[i - 1].y);
            const prevY = prevYNum.toFixed(1);
            d.push(`L ${fx} ${prevY} L ${fx} ${fy}`);
            frontSegs.push([prevXNum, prevYNum, fxNum, prevYNum]);
            frontSegs.push([fxNum, prevYNum, fxNum, fyNum]);
          }
          if (i === front.length - 1) {
            d.push(`L ${(W - padR).toFixed(1)} ${fy}`);
            frontSegs.push([fxNum, fyNum, W - padR, fyNum]);
          }
        }
        parts.push(`<path d="${d.join(" ")}" fill="none" stroke="#ffa028" stroke-width="1.75" stroke-opacity="0.72"/>`);
      }
    }

    const pairSegs = [];
    if (state.pairLines) {
      const byModel = new Map();
      for (const c of combos) {
        if (c[state.xAxis] == null || c[state.yAxis] == null) continue;
        const gk = JSON.stringify([c.model, c.harness]);
        if (!byModel.has(gk)) byModel.set(gk, {});
        byModel.get(gk)[c.track] = c;
      }
      for (const tracks of byModel.values()) {
        if (!tracks.bare) continue;
        const x1 = sx(tracks.bare[state.xAxis]);
        const y1 = sy(tracks.bare[state.yAxis]);
        for (const track of ["kicad-tools", "kicad-tools-cli"]) {
          const toolkit = tracks[track];
          if (!toolkit) continue;
          const x2 = sx(toolkit[state.xAxis]);
          const y2 = sy(toolkit[state.yAxis]);
          pairSegs.push([x1, y1, x2, y2]);
          parts.push(`<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="#8d97a5" stroke-width="1.3" stroke-dasharray="4 3"/>`);
        }
      }
    }

    const plotted = [];
    for (const c of combos) {
      const xv = c[state.xAxis];
      const yv = c[state.yAxis];
      if (xv == null || yv == null) continue;
      plotted.push({ c, xv, yv, cx: sx(xv), cy: sy(yv) });
    }

    const placedBoxes = [];
    const leaderParts = [];
    const markerParts = [];
    const labelParts = [];

    for (const pt of plotted) {
      const { c, xv, yv, cx, cy } = pt;
      const isHi = state.highlightedKey === c.key;

      markerParts.push(`<g class="plot-node" data-combo-key="${esc(c.key)}" tabindex="0" role="button" aria-label="${esc(c.model + " " + c.track + ": " + yMeta.fmt(yv) + " at " + xMeta.fmt(xv))}">`);
      if (isHi) {
        markerParts.push(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="12" fill="none" stroke="#ffa028" stroke-width="1.6"/>`);
      }
      if (c.track === "bare") {
        markerParts.push(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5.8" fill="#3ee0e8" stroke="#0b0e13" stroke-width="1.4"/>`);
      } else if (c.track === "kicad-tools") {
        const s = 6.0;
        const pts = `${cx.toFixed(1)},${(cy - s).toFixed(1)} ${(cx + s).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + s).toFixed(1)} ${(cx - s).toFixed(1)},${cy.toFixed(1)}`;
        markerParts.push(`<polygon points="${pts}" fill="#ffa028" stroke="#0b0e13" stroke-width="1.4"/>`);
      } else {
        const s = 6.2;
        const pts = `${cx.toFixed(1)},${(cy - s).toFixed(1)} ${(cx + s).toFixed(1)},${(cy + s * 0.8).toFixed(1)} ${(cx - s).toFixed(1)},${(cy + s * 0.8).toFixed(1)}`;
        markerParts.push(`<polygon points="${pts}" fill="#c6cdd6" stroke="#0b0e13" stroke-width="1.4"/>`);
      }
      markerParts.push(`</g>`);

      const shortModel = c.model.replace(/^claude-/, "").replace(/^gpt-/, "gpt-");
      const lbl = `${shortModel} (${shortTk(c.track)})`;
      const tw = lbl.length * 6.45 + 4;
      let best = null;

      for (let pi = 0; pi < LABEL_CANDIDATES.length; pi++) {
        const [dx, dy, anc] = LABEL_CANDIDATES[pi];
        const lx = cx + dx;
        const ly = cy + dy;
        let bx0, bx1;
        if (anc === "start") {
          bx0 = lx - 2;
          bx1 = lx + tw;
        } else if (anc === "end") {
          bx0 = lx - tw;
          bx1 = lx + 2;
        } else {
          bx0 = lx - tw / 2 - 1;
          bx1 = lx + tw / 2 + 1;
        }
        const by0 = ly - 9.5;
        const by1 = ly + 2.5;

        let cost = pi * 1.5;
        if (bx0 < padL + 3 || bx1 > W - padR - 3 || by0 < 4 || by1 > H - padB - 3) {
          cost += 50000;
        } else if (by0 < padT + 2) {
          cost += 120;
        }
        for (const ob of placedBoxes) {
          const ov = boxOverlapArea([bx0 - 3, by0 - 1.5, bx1 + 3, by1 + 1.5], ob);
          if (ov > 0) cost += 20000 + ov * 50;
        }
        for (const op of plotted) {
          if (op.cx >= bx0 - 5 && op.cx <= bx1 + 5 && op.cy >= by0 - 5 && op.cy <= by1 + 5) {
            cost += 8000;
          }
        }
        for (const seg of frontSegs) {
          if (segIntersectsBox(seg[0], seg[1], seg[2], seg[3], bx0 - 1.5, by0 - 1.5, bx1 + 1.5, by1 + 1.5)) {
            cost += 2500;
          }
        }
        for (const seg of pairSegs) {
          if (segIntersectsBox(seg[0], seg[1], seg[2], seg[3], bx0, by0, bx1, by1)) {
            cost += 400;
          }
        }
        const candNearX = Math.max(bx0, Math.min(cx, bx1));
        const candNearY = Math.max(by0, Math.min(cy, by1));
        const candDist = Math.hypot(candNearX - cx, candNearY - cy);
        if (candDist > 15) {
          cost += 180 + candDist * 3;
          for (const seg of frontSegs) {
            if (segsIntersect(cx, cy, candNearX, candNearY, seg[0], seg[1], seg[2], seg[3])) {
              cost += 3500;
            }
          }
          for (const seg of pairSegs) {
            if (segsIntersect(cx, cy, candNearX, candNearY, seg[0], seg[1], seg[2], seg[3])) {
              cost += 500;
            }
          }
        }
        if (!best || cost < best.cost) {
          best = { cost, lx, ly, anc, box: [bx0, by0, bx1, by1] };
        }
      }

      placedBoxes.push(best.box);
      const nearX = Math.max(best.box[0], Math.min(cx, best.box[2]));
      const nearY = Math.max(best.box[1], Math.min(cy, best.box[3]));
      const dist = Math.hypot(nearX - cx, nearY - cy);
      if (dist > 15) {
        const ux = (nearX - cx) / dist;
        const uy = (nearY - cy) / dist;
        leaderParts.push(
          `<line x1="${(cx + ux * 7).toFixed(1)}" y1="${(cy + uy * 7).toFixed(1)}" x2="${nearX.toFixed(1)}" y2="${nearY.toFixed(1)}" stroke="#8d97a5" stroke-width="1" stroke-opacity="0.65"/>`
        );
      }

      const fill = isHi ? "#ffa028" : "#c6cdd6";
      labelParts.push(
        `<text class="plot-node-label" data-combo-key="${esc(c.key)}" x="${best.lx.toFixed(1)}" y="${best.ly.toFixed(1)}" text-anchor="${best.anc}" fill="${fill}" stroke="#0b0e13" stroke-width="3.5" stroke-linejoin="round" paint-order="stroke" font-family="ui-monospace, monospace" font-size="10.5">${esc(lbl)}</text>`
      );
    }

    parts.push(...leaderParts);
    parts.push(...markerParts);
    parts.push(`<g class="plot-labels">${labelParts.join("")}</g>`);
    parts.push(`</svg>`);
    svgSlot.innerHTML = parts.join("");

    svgSlot.querySelectorAll(".plot-node, .plot-node-label").forEach((node) => {
      const key = node.getAttribute("data-combo-key");
      node.addEventListener("mouseenter", () => setHighlight(key));
      node.addEventListener("click", () => setHighlight(key));
      node.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setHighlight(key);
        }
      });
    });

    updatePlotReadout(readoutEl, combos);
  }

  function updatePlotReadout(readoutEl, combos) {
    if (!readoutEl) return;
    const chosen = combos.find((c) => c.key === state.highlightedKey) || combos[0];
    if (!chosen) {
      readoutEl.textContent = "Hover or click any point to inspect combo metrics.";
      return;
    }
    readoutEl.innerHTML = `
      <span>
        <strong style="color:var(--neon-orange)">${esc(chosen.model)}</strong> ·
        <span>${esc(chosen.harness)}</span> ·
        <span class="${tkBadgeClass(chosen.track)}">${esc(chosen.track)}</span>
      </span>
      <span>
        Suite <strong>${chosen.suite.toFixed(1)}</strong> ·
        Mfr <strong style="color:var(--neon-cyan)">${chosen.mfr}/10</strong> ·
        Att <strong>${chosen.avg_attempted}/10</strong> (${chosen.attempted_mean != null ? chosen.attempted_mean.toFixed(1) : "–"}) ·
        <strong>${fmtMin(chosen.time_min)}m</strong> (${fmtMin(chosen.tool_min)}m tools) ·
        <strong>${fmtUsd(chosen.cost_usd, chosen.cost_reported)}</strong>
      </span>`;
  }

  function sortedCombos(combos) {
    const arr = combos.slice();
    if (state.sortField === "default") return arr;
    const f = state.sortField;
    const dir = state.sortAsc ? 1 : -1;
    arr.sort((a, b) => {
      const av = a[f];
      const bv = b[f];
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === "string") return av.localeCompare(bv) * dir;
      return (av - bv) * dir;
    });
    return arr;
  }

  function sortIndicator(field) {
    if (state.sortField !== field) return "";
    return state.sortAsc ? " ▲" : " ▼";
  }

  function renderLeaderboardTable() {
    const slot = document.getElementById("leaderboard-table-slot");
    if (!slot) return;
    const ds = activeDataset();
    const isV3 = state.view === "v3" && hasV3;
    const combos = sortedCombos(ds.combos || []);
    if (!combos.length) {
      slot.innerHTML = "";
      return;
    }

    const th = (field, label, isNum, defaultAsc) => {
      const cls = ["sortable", isNum ? "num" : "", state.sortField === field ? "sorted" : ""].filter(Boolean).join(" ");
      return `<th class="${cls}" data-sort="${field}" data-default-asc="${defaultAsc ? "1" : "0"}">${esc(label)}${sortIndicator(field)}</th>`;
    };

    const frontHead = isV3 ? th("front_sort", "Front", false, true) : "";

    const rowsHtml = combos.map((c) => {
      const hiClass = state.highlightedKey === c.key ? "row-highlighted" : "";
      const frontCell = isV3
        ? `<td><span class="front-pill ${c.front_tier === 1 ? "front-f1" : ""}">${esc(c.front_label)}</span></td>`
        : "";
      const mfrCls = c.mfr > 0 ? "mfr-good" : "mfr-zero";

      const miniCells = c.cells.map((cell) => {
        const cls = heatClass(cell.attempted, cell.score, cell.mfr_count > 0);
        const txt = cell.attempted ? Math.round(cell.score) + (cell.mfr_count > 0 ? "✓" : "") : "–";
        return `<button type="button" class="mini-cell ${cls}" data-jump-board="${esc(cell.board_id)}" title="${esc(cell.board_id + ": " + cell.label)}">${esc(txt)}</button>`;
      }).join("");

      return `
        <tr class="combo-row ${hiClass}" data-combo-key="${esc(c.key)}">
          ${frontCell}
          <td class="model-cell">
            <strong>${esc(c.model)}</strong>
            <span class="model-sub">${esc(c.harness)}</span>
          </td>
          <td><span class="${tkBadgeClass(c.track)}">${esc(shortTk(c.track))}</span></td>
          <td class="num score-strong">${c.suite.toFixed(1)}</td>
          <td class="num ${mfrCls}">${c.mfr}/10</td>
          <td><div class="mini-heat">${miniCells}</div></td>
          <td class="num">${fmtMin(c.time_min)}m</td>
          <td class="num">${fmtMin(c.tool_min)}m</td>
          <td class="num">${fmtTok(c.tokens_m)}M</td>
          <td class="num">${fmtUsd(c.cost_usd, c.cost_reported)}</td>
        </tr>`;
    }).join("");

    slot.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            ${frontHead}
            ${th("model", "Model / Harness", false, true)}
            ${th("track", "Tk", false, true)}
            ${th("suite", "Suite", true, false)}
            ${th("mfr", "Mfr", true, false)}
            <th>10-Board Heatmap (00..09)</th>
            ${th("time_min", "Time", true, true)}
            ${th("tool_min", "Tools", true, true)}
            ${th("tokens_m", "Tok", true, true)}
            ${th("cost_usd", "Cost", true, true)}
          </tr>
        </thead>
        <tbody>
          ${rowsHtml}
        </tbody>
      </table>`;

    slot.querySelectorAll("th.sortable").forEach((el) => {
      el.addEventListener("click", () => {
        const field = el.getAttribute("data-sort");
        const defAsc = el.getAttribute("data-default-asc") === "1";
        if (state.sortField === field) {
          state.sortAsc = !state.sortAsc;
        } else {
          state.sortField = field;
          state.sortAsc = defAsc;
        }
        renderLeaderboardTable();
      });
    });

    slot.querySelectorAll("tr.combo-row").forEach((tr) => {
      const key = tr.getAttribute("data-combo-key");
      tr.addEventListener("mouseenter", () => setHighlight(key, true));
      tr.addEventListener("click", (e) => {
        if (e.target.closest("[data-jump-board]")) return;
        setHighlight(key);
      });
    });

    slot.querySelectorAll("[data-jump-board]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const bid = btn.getAttribute("data-jump-board");
        setMode("boards");
        selectBoard(bid);
      });
    });
  }

  function setHighlight(key, skipTableRebuild) {
    if (state.highlightedKey === key) return;
    state.highlightedKey = key;
    renderScatterPlot();
    if (skipTableRebuild) {
      document.querySelectorAll("tr.combo-row").forEach((tr) => {
        tr.classList.toggle("row-highlighted", tr.getAttribute("data-combo-key") === key);
      });
    } else {
      renderLeaderboardTable();
    }
  }

  function setView(view) {
    if (view === "v3" && !hasV3) {
      view = "v2";
    }
    state.view = view;
    state.sortField = "default";
    state.highlightedKey = null;

    const btnV3 = document.getElementById("btn-view-v3");
    const btnV2 = document.getElementById("btn-view-v2");
    if (btnV3 && btnV2) {
      btnV3.classList.toggle("active", view === "v3");
      btnV3.setAttribute("aria-selected", view === "v3" ? "true" : "false");
      btnV2.classList.toggle("active", view === "v2");
      btnV2.setAttribute("aria-selected", view === "v2" ? "true" : "false");
    }

    const statusPill = document.getElementById("dataset-status-pill");
    if (statusPill) {
      statusPill.textContent =
        view === "v3"
          ? `PROTOCOL V3 · ${DATA.v3_full.runs.length} RUNS`
          : `ARCHIVED V2 · ${DATA.v2_archived.runs.length} RUNS`;
    }

    renderScatterPlot();
    renderLeaderboardTable();
    renderMatrixTable();
    renderBoardInspector();
  }

  function renderMatrixTable() {
    const slot = document.getElementById("matrix-table-slot");
    if (!slot) return;
    const mds = matrixDataset();
    const runs = (mds.runs || []).slice().sort((a, b) => b.suite_score - a.suite_score);

    const runHeaders = runs.map((r) => {
      const shortM = r.model.replace(/^claude-/, "").replace(/^gpt-/, "gpt-");
      const tkCls = r.track === "bare" ? "color:var(--neon-cyan)" : "color:var(--neon-orange)";
      return `<th class="matrix-run-head" title="${esc(r.model + " / " + r.harness + " / " + r.track + " (" + r.run_id + ")")}">
        <span class="matrix-run-model">${esc(shortM)}</span>
        <span class="matrix-run-tk" style="${tkCls}">${esc(shortTk(r.track))}</span>
      </th>`;
    }).join("");

    const bodyRows = DATA.boards.map((b) => {
      const isSel = b.id === state.selectedBoardId;
      let mfrTotal = 0;
      const scores = [];
      const cells = runs.map((r) => {
        const br = (r.boards || {})[b.id] || { attempted: false };
        if (br.attempted && br.score != null) {
          scores.push(br.score);
          if (br.manufacturable) mfrTotal += 1;
        }
        const cls = heatClass(br.attempted, br.score, br.manufacturable);
        const flag = br.flagged ? "⚑" : "";
        const txt = br.attempted && br.score != null
          ? `${Math.round(br.score)}${br.manufacturable ? "✓" : ""}${flag}`
          : "–";
        return `<td class="matrix-cell ${cls}">${esc(txt)}</td>`;
      }).join("");

      const meanScore = scores.length ? (scores.reduce((s, x) => s + x, 0) / scores.length).toFixed(1) : "–";
      const sizeTxt = b.max_board_mm ? `${b.max_board_mm[0]}x${b.max_board_mm[1]}` : "open";

      return `
        <tr class="matrix-board-row ${isSel ? "selected-board-row" : ""}" data-board-id="${esc(b.id)}">
          <td class="matrix-board-name" title="${esc(b.id + " · " + b.title)}"><strong class="matrix-board-id">${esc(b.short_id)}</strong> · ${esc(b.title)}</td>
          <td class="num">${b.max_layers}L</td>
          <td>${esc(sizeTxt)}</td>
          <td class="num">${b.requirement_count}</td>
          <td>${esc(b.difficulty_hint)}</td>
          ${cells}
          <td class="num">${meanScore}</td>
          <td class="num ${mfrTotal > 0 ? "mfr-good" : "mfr-zero"}">${mfrTotal}/${runs.length}</td>
        </tr>`;
    }).join("");

    slot.innerHTML = `
      <table class="data-table matrix-table">
        <thead>
          <tr>
            <th>Board (${esc(mds.label)})</th>
            <th class="num">Layers</th>
            <th>Max Size</th>
            <th class="num">Reqs</th>
            <th>Hint</th>
            ${runHeaders}
            <th class="num">Mean</th>
            <th class="num">Mfr</th>
          </tr>
        </thead>
        <tbody>
          ${bodyRows}
        </tbody>
      </table>`;

    slot.querySelectorAll(".matrix-board-row").forEach((tr) => {
      tr.addEventListener("click", () => selectBoard(tr.getAttribute("data-board-id")));
    });
  }

  function renderBoardInspector() {
    const slot = document.getElementById("board-inspector-slot");
    if (!slot) return;
    const board = DATA.boards.find((b) => b.id === state.selectedBoardId) || DATA.boards[0];
    if (!board) return;

    const mds = matrixDataset();
    const runs = (mds.runs || []).slice().sort((a, b) => {
      const ba = (a.boards || {})[board.id] || {};
      const bb = (b.boards || {})[board.id] || {};
      const sa = ba.attempted ? ba.score : -1;
      const sb = bb.attempted ? bb.score : -1;
      return sb - sa || b.suite_score - a.suite_score;
    });

    const sizeTxt = board.max_board_mm ? `${board.max_board_mm[0]} x ${board.max_board_mm[1]} mm max` : "unconstrained outline";
    const isBrief = state.inspectorTab !== "reqs";

    const reqsHtml = board.requirements.map((req) => `
      <div class="req-item">
        <div class="req-top">
          <span class="req-id">${esc(req.id)}</span>
          <span class="${req.must ? "req-must" : "req-opt"}">${req.must ? "MUST" : "OPTIONAL"}</span>
          <span class="req-cat">${esc(req.category)}</span>
        </div>
        <p class="req-text">${esc(req.text)}</p>
        <p class="req-evidence">Evidence: ${esc(req.evidence)}</p>
      </div>`).join("");

    const runCardsHtml = runs.map((r) => {
      const br = (r.boards || {})[board.id] || { attempted: false };
      if (!br.attempted) {
        return `
          <div class="board-run-card run-unattempted">
            <div class="brc-top">
              <div class="brc-combo">
                <span class="brc-model">${esc(r.model)}</span>
                <span class="brc-harness">${esc(r.harness)}</span>
                <span class="${tkBadgeClass(r.track)}">${esc(r.track)}</span>
              </div>
              <div class="brc-score-wrap">
                <span style="color:var(--fog-400)">0.0 · NOT ATTEMPTED</span>
              </div>
            </div>
          </div>`;
      }

      const cardCls = br.manufacturable ? "run-mfr-pass" : "run-attempted";
      const statusPill = br.manufacturable
        ? `<span class="gate-ok">MFR PASS ✓</span>`
        : `<span class="gate-fail">MFR FALSE</span>`;

      const med = br.median || {};
      const critOrder = ["A", "B", "C", "D", "E", "F"];
      const critHtml = critOrder.map((k) => {
        const v = med[k] != null ? med[k] : "–";
        return `<div class="crit-pill" title="Criterion ${k} median (0-4)"><span>${k}</span>${v}/4</div>`;
      }).join("");

      const failedGates = (br.gates_failed || []).map((g) => `<span class="gate-fail">${esc(g)}</span>`).join("");
      const cleanGate = !failedGates && br.manufacturable
        ? `<span class="gate-ok">0 ERC · 0 DRC · LVS match · BOM &amp; CPL clean</span>`
        : "";

      const jt = br.judge_totals || {};
      const judgePills = Object.keys(jt).sort().map((v) => `<span class="gate-judge">${esc(v)}: ${jt[v].toFixed(1)}</span>`).join("");
      const rs = br.requirements_summary;
      const reqSummary = rs
        ? `<span class="gate-judge">reqs: ${rs.met} met${rs.partial ? ", " + rs.partial + " partial" : ""}${rs.unmet ? ", " + rs.unmet + " unmet" : ""}</span>`
        : "";

      return `
        <div class="board-run-card ${cardCls}">
          <div class="brc-top">
            <div class="brc-combo">
              <span class="brc-model">${esc(r.model)}</span>
              <span class="brc-harness">${esc(r.harness)}</span>
              <span class="${tkBadgeClass(r.track)}">${esc(r.track)}</span>
              <code style="font-size:10px">${esc(r.run_id)}</code>
            </div>
            <div class="brc-score-wrap">
              <strong>${br.score.toFixed(1)}</strong>
              ${statusPill}
            </div>
          </div>
          <div class="brc-criteria">${critHtml}</div>
          <div class="brc-gates">
            ${cleanGate}${failedGates}${reqSummary}${judgePills}
          </div>
        </div>`;
    }).join("");

    slot.innerHTML = `
      <div class="inspector-header">
        <div>
          <div class="inspector-title-row">
            <span class="inspector-id">boards/${esc(board.id)}/</span>
            <h3 class="inspector-title">${esc(board.title)}</h3>
          </div>
          <p class="inspector-purpose">${esc(board.purpose)}</p>
        </div>
        <div class="inspector-meta">
          <span class="chip chip-cyan">max ${board.max_layers}L</span>
          <span class="chip">${esc(sizeTxt)}</span>
          <span class="chip">${esc(board.fab)} · ${esc(board.assembly)}</span>
          <span class="chip chip-orange">${board.requirement_count} reqs (${board.must_count} must · ${board.optional_count} opt)</span>
          <span class="chip">hint: ${esc(board.difficulty_hint)}</span>
        </div>
      </div>
      <div class="inspector-grid">
        <div class="inspector-col">
          <div class="sub-tabs">
            <h4 class="sub-heading">Board Specification</h4>
            <div class="seg-group" role="tablist" aria-label="Board specification tabs">
              <button type="button" class="seg-btn ${isBrief ? "active" : ""}" data-insp-tab="brief" role="tab" aria-selected="${isBrief ? "true" : "false"}">BRIEF.md</button>
              <button type="button" class="seg-btn ${!isBrief ? "active" : ""}" data-insp-tab="reqs" role="tab" aria-selected="${!isBrief ? "true" : "false"}">requirements.toml (${board.requirement_count})</button>
            </div>
          </div>
          ${isBrief ? `<div class="brief-prose">${board.brief_html}</div>` : `<div class="req-list">${reqsHtml}</div>`}
        </div>
        <div class="inspector-col">
          <div class="sub-tabs">
            <h4 class="sub-heading">Scored Runs on Board ${esc(board.short_id)} (${runs.length} runs · ${esc(mds.label)})</h4>
          </div>
          <div class="board-runs-list">
            ${runCardsHtml}
          </div>
        </div>
      </div>`;

    slot.querySelectorAll("[data-insp-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.inspectorTab = btn.getAttribute("data-insp-tab");
        renderBoardInspector();
      });
    });
  }

  function selectBoard(boardId) {
    if (!boardId) return;
    state.selectedBoardId = boardId;
    renderMatrixTable();
    renderBoardInspector();
  }

  function bindControls() {
    document.querySelectorAll(".mode-tab").forEach((tab) => {
      tab.addEventListener("click", () => setMode(tab.getAttribute("data-mode")));
    });

    const btnV3 = document.getElementById("btn-view-v3");
    const btnV2 = document.getElementById("btn-view-v2");
    if (btnV3) btnV3.addEventListener("click", () => setView("v3"));
    if (btnV2) btnV2.addEventListener("click", () => setView("v2"));

    document.querySelectorAll("#y-axis-group .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.yAxis = btn.getAttribute("data-yaxis");
        document.querySelectorAll("#y-axis-group .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderScatterPlot();
      });
    });

    document.querySelectorAll("#x-axis-group .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.xAxis = btn.getAttribute("data-xaxis");
        document.querySelectorAll("#x-axis-group .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
        renderScatterPlot();
      });
    });

    const chkPair = document.getElementById("chk-pair-lines");
    if (chkPair) {
      chkPair.addEventListener("change", () => {
        state.pairLines = chkPair.checked;
        renderScatterPlot();
      });
    }

    const chkFront = document.getElementById("chk-pareto-line");
    if (chkFront) {
      chkFront.addEventListener("change", () => {
        state.showFrontier = chkFront.checked;
        renderScatterPlot();
      });
    }
  }

  bindControls();
  setMode(state.mode);
  setView(state.view);
})();
