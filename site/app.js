/* pcba-bench interactive client -- deterministic hydration over embedded #pcba-bench-data.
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

  const state = {
    view: DATA.meta.default_view || "v2", // "v3" or "v2"
    yAxis: "suite", // "suite" | "mfr"
    xAxis: "cost_usd", // "cost_usd" | "time_min" | "tool_min" | "tokens_m"
    pairLines: true,
    showFrontier: true,
    sortField: "default",
    sortAsc: true,
    highlightedKey: null,
    selectedBoardId: DATA.boards.length ? DATA.boards[0].id : "00-simple-led",
    inspectorTab: "all" // "all" | "brief" | "reqs"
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

  function heatClass(attempted, score, mfr) {
    if (!attempted || score == null) return "heat-none";
    if (mfr) return "heat-mfr";
    if (score >= 85) return "heat-high";
    if (score >= 60) return "heat-mid";
    return "heat-low";
  }

  function activeDataset() {
    return state.view === "v3" ? DATA.v3_full : DATA.v2_archived;
  }

  function matrixDataset() {
    if (state.view === "v3" && DATA.v3_full.runs && DATA.v3_full.runs.length > 0) {
      return { runs: DATA.v3_full.runs, label: "Protocol v3 (open-ended)" };
    }
    return { runs: DATA.v2_archived.runs, label: "Archived v2 · 60m" };
  }

  function renderProtocolBanner() {
    const slot = document.getElementById("protocol-banner-slot");
    if (!slot) return;
    const v3Count = DATA.v3_full.combos.length;
    const v2Count = DATA.v2_archived.combos.length;
    const unjudgedCount = DATA.unjudged.total;

    if (state.view === "v2") {
      const whyDefault = v3Count === 0
        ? `Primary <strong>Protocol v3 (open-ended)</strong> currently has <strong>0</strong> scored full-suite runs (${unjudgedCount} abbreviated trial runs are archived unjudged), so this view defaults to the <strong>${v2Count} scored Protocol v2 runs</strong>.`
        : `Viewing the archived <strong>Protocol v2 (60-minute deadline)</strong> baseline (${v2Count} scored runs).`;
      slot.innerHTML = `
        <div class="protocol-banner banner-v2">
          <div class="protocol-banner-text">
            <strong>ARCHIVED PROTOCOL v2 BASELINE (60-MINUTE LIMIT)</strong> · ${whyDefault}
            Under v2 every agent worked against a fixed 60-minute clock and scored 0 on boards it had not reached when time expired; v2 and open-ended v3 scores are never mixed on one frontier.
          </div>
          <button type="button" class="seg-btn" id="banner-switch-v3">Inspect Protocol v3 spec</button>
        </div>`;
      const btn = document.getElementById("banner-switch-v3");
      if (btn) btn.addEventListener("click", () => setView("v3"));
    } else {
      if (v3Count === 0) {
        slot.innerHTML = `
          <div class="protocol-banner banner-v3">
            <div class="protocol-banner-text">
              <strong>PROTOCOL v3 PRIMARY LEADERBOARD (OPEN-ENDED · NO DEADLINE)</strong> ·
              <strong>0 full-suite open-ended runs scored yet.</strong> New runs have no clock allotment: the agent decides when it is done by writing <code>.done</code>, and combos rank across <code>Suite</code>, <code>Wall Time</code>, and <code>Cost</code> via Pareto front tiers (<code>F1</code>, <code>F2</code>, ...).
            </div>
            <button type="button" class="seg-btn active" id="banner-switch-v2">View 8 scored v2 runs</button>
          </div>`;
        const btn = document.getElementById("banner-switch-v2");
        if (btn) btn.addEventListener("click", () => setView("v2"));
      } else {
        slot.innerHTML = `
          <div class="protocol-banner banner-v3">
            <div class="protocol-banner-text">
              <strong>PROTOCOL v3 PRIMARY LEADERBOARD (OPEN-ENDED · NO DEADLINE)</strong> ·
              Showing <strong>${v3Count}</strong> scored model + harness + toolkit combos across all ${DATA.meta.board_count} boards. Pareto tiers (<code>F1</code>, <code>F2</code>, ...) rank complete runs across quality, wall-clock minutes, and list-price spend.
            </div>
            <button type="button" class="seg-btn" id="banner-switch-v2">Compare archived v2 (60m)</button>
          </div>`;
        const btn = document.getElementById("banner-switch-v2");
        if (btn) btn.addEventListener("click", () => setView("v2"));
      }
    }
  }

  function compute2DFrontier(combos, xKey, yKey) {
    const pts = combos
      .filter((c) => c[xKey] != null && c[yKey] != null && (state.view === "v2" || c.complete_suite))
      .map((c) => ({ key: c.key, x: c[xKey], y: c[yKey], combo: c }));
    // Non-dominated for x minimize, y maximize
    const front = pts.filter(
      (p) => !pts.some((o) => o.key !== p.key && o.x <= p.x && o.y >= p.y && (o.x < p.x || o.y > p.y))
    );
    front.sort((a, b) => a.x - b.x || b.y - a.y);
    return front;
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
    if (titleEl) {
      titleEl.textContent = `${yMeta.label} vs ${xMeta.label} · ${state.view === "v3" ? "Protocol v3" : "Archived v2 (60m)"}`;
    }

    if (!combos.length) {
      svgSlot.innerHTML = "";
      return;
    }

    const W = 740;
    const H = 360;
    const padL = 56;
    const padR = 34;
    const padT = 26;
    const padB = 46;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const xs = combos.map((c) => c[state.xAxis]).filter((v) => v != null);
    const ys = combos.map((c) => c[state.yAxis]).filter((v) => v != null);

    let xMin = 0;
    let xMax = xs.length ? Math.max(...xs) : 10;
    if (xMax === xMin) xMax = xMin + 10;
    // If all points share the same X (e.g. v2 60m wall time), center around 60m cleanly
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
    parts.push(`<svg class="pareto-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(yMeta.label)} versus ${esc(xMeta.label)} scatter plot">`);

    // Gridlines
    const yTicks = state.yAxis === "mfr" ? [0, 2, 4, 6, 8, 10] : [0, 20, 40, 60, 80, 100];
    for (const yv of yTicks) {
      const py = sy(yv).toFixed(1);
      parts.push(`<line x1="${padL}" y1="${py}" x2="${W - padR}" y2="${py}" stroke="#232a36" stroke-width="1"/>`);
      parts.push(`<text x="${padL - 8}" y="${( Number(py) + 4 ).toFixed(1)}" text-anchor="end" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${yv}</text>`);
    }

    const xTickCount = 5;
    for (let i = 0; i <= xTickCount; i++) {
      const xv = xMin + ((xMax - xMin) * i) / xTickCount;
      const px = sx(xv).toFixed(1);
      parts.push(`<line x1="${px}" y1="${padT}" x2="${px}" y2="${H - padB}" stroke="#232a36" stroke-width="1"/>`);
      const lbl = state.xAxis === "cost_usd" ? "$" + xv.toFixed(0) : xv.toFixed(0);
      parts.push(`<text x="${px}" y="${H - padB + 18}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${esc(lbl)}</text>`);
    }

    // Axes border
    parts.push(`<rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="none" stroke="#232a36" stroke-width="1"/>`);
    parts.push(`<text x="${padL + plotW / 2}" y="${H - 8}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11">${esc(xMeta.label)} (lower is cheaper / faster -&gt;)</text>`);
    parts.push(`<text x="15" y="${padT + plotH / 2}" text-anchor="middle" fill="#8d97a5" font-family="ui-monospace, monospace" font-size="11" transform="rotate(-90 15 ${padT + plotH / 2})">${esc(yMeta.label)}</text>`);

    // 2D Pareto frontier step line
    if (state.showFrontier) {
      const front = compute2DFrontier(combos, state.xAxis, state.yAxis);
      if (front.length >= 1) {
        const d = [];
        for (let i = 0; i < front.length; i++) {
          const fx = sx(front[i].x).toFixed(1);
          const fy = sy(front[i].y).toFixed(1);
          if (i === 0) {
            d.push(`M ${fx} ${(H - padB).toFixed(1)} L ${fx} ${fy}`);
          } else {
            const prevY = sy(front[i - 1].y).toFixed(1);
            d.push(`L ${fx} ${prevY} L ${fx} ${fy}`);
          }
          if (i === front.length - 1) {
            d.push(`L ${(W - padR).toFixed(1)} ${fy}`);
          }
        }
        parts.push(`<path d="${d.join(" ")}" fill="none" stroke="#ffa028" stroke-width="1.75" stroke-opacity="0.7"/>`);
      }
    }

    // Model pairing lines (bare <-> kicad-tools)
    if (state.pairLines) {
      const byModel = new Map();
      for (const c of combos) {
        if (c[state.xAxis] == null || c[state.yAxis] == null) continue;
        const gk = `${c.model}|${c.harness}`;
        if (!byModel.has(gk)) byModel.set(gk, {});
        byModel.get(gk)[c.track] = c;
      }
      for (const pair of byModel.values()) {
        if (pair.bare && pair["kicad-tools"]) {
          const x1 = sx(pair.bare[state.xAxis]).toFixed(1);
          const y1 = sy(pair.bare[state.yAxis]).toFixed(1);
          const x2 = sx(pair["kicad-tools"][state.xAxis]).toFixed(1);
          const y2 = sy(pair["kicad-tools"][state.yAxis]).toFixed(1);
          parts.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#8d97a5" stroke-width="1.35" stroke-dasharray="4 3"/>`);
        }
      }
    }

    // Nodes & Labels
    const placedLabels = [];
    for (const c of combos) {
      const xv = c[state.xAxis];
      const yv = c[state.yAxis];
      if (xv == null || yv == null) continue;
      const cx = sx(xv);
      const cy = sy(yv);
      const isHi = state.highlightedKey === c.key;

      parts.push(`<g class="plot-node" data-combo-key="${esc(c.key)}" tabindex="0" role="button" aria-label="${esc(c.model + " " + c.track + ": " + yMeta.fmt(yv) + " at " + xMeta.fmt(xv))}">`);
      if (isHi) {
        parts.push(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="12" fill="none" stroke="#3ee0e8" stroke-width="1.5"/>`);
      }
      if (c.track === "bare") {
        parts.push(`<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="6" fill="#3ee0e8" stroke="#0b0e13" stroke-width="1.5"/>`);
      } else if (c.track === "kicad-tools") {
        const s = 6.2;
        const pts = `${cx.toFixed(1)},${(cy - s).toFixed(1)} ${(cx + s).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + s).toFixed(1)} ${(cx - s).toFixed(1)},${cy.toFixed(1)}`;
        parts.push(`<polygon points="${pts}" fill="#ffa028" stroke="#0b0e13" stroke-width="1.5"/>`);
      } else {
        const s = 6.5;
        const pts = `${cx.toFixed(1)},${(cy - s).toFixed(1)} ${(cx + s).toFixed(1)},${(cy + s * 0.8).toFixed(1)} ${(cx - s).toFixed(1)},${(cy + s * 0.8).toFixed(1)}`;
        parts.push(`<polygon points="${pts}" fill="#c6cdd6" stroke="#0b0e13" stroke-width="1.5"/>`);
      }

      // Smart label offset to prevent overlaps
      const shortModel = c.model.replace(/^claude-/, "").replace(/^gpt-/, "gpt-");
      const shortTk = c.track === "kicad-tools" ? "kct" : (c.track === "kicad-tools-cli" ? "cli" : "bare");
      const lbl = `${shortModel} (${shortTk})`;
      const nearRight = cx > W - padR - 130;
      let lx = nearRight ? cx - 9 : cx + 9;
      let ly = nearRight && cy < padT + 50 ? cy + 14 : cy + 3;
      const anchor = nearRight ? "end" : "start";
      for (const prev of placedLabels) {
        if (Math.abs(prev.x - lx) < 88 && Math.abs(prev.y - ly) < 13) {
          ly = ly <= cy ? ly - 13 : ly + 13;
        }
      }
      placedLabels.push({ x: lx, y: ly });
      const fill = isHi ? "#ffa028" : "#c6cdd6";
      parts.push(`<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="${anchor}" fill="${fill}" font-family="ui-monospace, monospace" font-size="10.5">${esc(lbl)}</text>`);
      parts.push(`</g>`);
    }

    parts.push(`</svg>`);
    svgSlot.innerHTML = parts.join("");

    svgSlot.querySelectorAll(".plot-node").forEach((node) => {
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
        <strong style="color: var(--neon-cyan)">${esc(chosen.model)}</strong> ·
        <span>${esc(chosen.harness)}</span> ·
        <span class="${tkBadgeClass(chosen.track)}">${esc(chosen.track)}</span>
      </span>
      <span>
        Suite <strong>${chosen.suite.toFixed(1)}</strong> ·
        Mfr <strong>${chosen.mfr}/10</strong> ·
        Attempted avg <strong>${chosen.attempted_mean != null ? chosen.attempted_mean.toFixed(1) : "–"}</strong> (${chosen.avg_attempted}/10) ·
        Time <strong>${fmtMin(chosen.time_min)}m</strong> (${fmtMin(chosen.tool_min)}m tools) ·
        Cost <strong>${fmtUsd(chosen.cost_usd, chosen.cost_reported)}</strong>
      </span>`;
  }

  function renderFindingsPanel() {
    const slot = document.getElementById("findings-slot");
    if (!slot) return;
    if (state.view === "v3" && DATA.v3_full.combos.length > 0) {
      const f1 = DATA.v3_full.combos.filter((c) => c.front_tier === 1);
      slot.innerHTML = `
        <div class="eyebrow eyebrow-orange">PARETO FRONTIER SUMMARY (F1)</div>
        <h3>Non-Dominated Combos (${f1.length})</h3>
        <p>Only combos that attempted all ${DATA.meta.board_count} boards compete for <code>F1</code> across Suite Score (&uarr;), Wall Time (&darr;), and Spend (&darr;).</p>
        <ul class="finding-notes">
          ${f1.map((c) => `<li><strong>${esc(c.model)} (${esc(c.track)})</strong>: Suite ${c.suite.toFixed(1)}, ${c.mfr}/10 Mfr, ${fmtMin(c.time_min)}m, ${fmtUsd(c.cost_usd, c.cost_reported)}</li>`).join("")}
        </ul>`;
      return;
    }

    const pairs = DATA.v2_archived.paired_models || [];
    slot.innerHTML = `
      <div>
        <div class="eyebrow eyebrow-orange">WHY PROTOCOL v3 REMOVED THE 60-MINUTE CLOCK</div>
        <h3>Why <code>bare</code> outscored <code>kicad-tools</code> under v2</h3>
      </div>
      <table class="pair-delta-table">
        <thead>
          <tr>
            <th>Model</th>
            <th class="num">bare (60m)</th>
            <th class="num">kicad-tools (60m)</th>
            <th class="num">kct Att Avg</th>
          </tr>
        </thead>
        <tbody>
          ${pairs.map((p) => `
            <tr>
              <td>${esc(p.model)}</td>
              <td class="num"><span style="color:var(--neon-cyan)">${p.bare_suite.toFixed(1)}</span> (${p.bare_mfr}/10)</td>
              <td class="num"><span style="color:var(--neon-orange)">${p.kct_suite.toFixed(1)}</span> (${p.kct_mfr}/10)</td>
              <td class="num">${p.kct_att_mean.toFixed(1)} (${p.kct_att}/10)</td>
            </tr>`).join("")}
        </tbody>
      </table>
      <ul class="finding-notes">
        <li>
          <strong>1. Clock truncation:</strong> <code>kicad-tools</code> sessions spent 19-37 min inside tool calls (vs 6-29 min on <code>bare</code>) and ran out of the 60m budget at 5-9 boards. Unreached boards scored 0 (<code>gpt-6-astra + kicad-tools</code> averaged 98.0 across its 7 completed boards).
        </li>
        <li>
          <strong>2. Parity gate:</strong> Every attempted v2 <code>kicad-tools</code> board tripped <code>schematic_parity_errors</code> under the Dec 2026 grader, yielding 0/10 Manufacturable even on 0-DRC, LVS-clean layouts.
        </li>
        <li>
          <strong>3. Open-ended v3 + v3.1:</strong> Protocol v3 drops the deadline for a 3-axis Pareto frontier, and v3.1 adds <code>kicad-tools-cli</code> + MCP call counts to separate CLI value from MCP server overhead.
        </li>
      </ul>`;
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
    const isV3 = state.view === "v3";
    const combos = sortedCombos(ds.combos || []);
    if (!combos.length) {
      slot.innerHTML = "";
      return;
    }

    const th = (field, label, isNum, defaultAsc) => {
      const cls = ["sortable", isNum ? "num" : "", state.sortField === field ? "sorted" : ""].filter(Boolean).join(" ");
      return `<th class="${cls}" data-sort="${field}" data-default-asc="${defaultAsc ? "1" : "0"}">${esc(label)}${sortIndicator(field)}</th>`;
    };

    const extraHeads = isV3
      ? `${th("usd_per_mfr", "$/Mfr", true, true)}${th("min_per_mfr", "min/Mfr", true, true)}<th class="num">#Q/#T/#$</th>`
      : "";

    const rowsHtml = combos.map((c) => {
      const hiClass = state.highlightedKey === c.key ? "row-highlighted" : "";
      const frontCell = isV3
        ? `<span class="front-pill ${c.front_tier === 1 ? "front-f1" : ""}">${esc(c.front_label)}</span>`
        : `<span class="front-pill">${c.minutes}m</span>`;
      const mfrCls = c.mfr > 0 ? "mfr-good" : "mfr-zero";

      const miniCells = c.cells.map((cell) => {
        const cls = heatClass(cell.attempted, cell.score, cell.mfr_count > 0);
        const txt = cell.attempted ? Math.round(cell.score) + (cell.mfr_count > 0 ? "✓" : "") : "–";
        return `<button type="button" class="mini-cell ${cls}" data-jump-board="${esc(cell.board_id)}" title="${esc(cell.board_id + ": " + cell.label)}">${esc(txt)}</button>`;
      }).join("");

      const extraCols = isV3
        ? `<td class="num">${fmtUsd(c.usd_per_mfr, c.cost_reported)}</td>
           <td class="num">${fmtMin(c.min_per_mfr, 1)}</td>
           <td class="num">${c.rank_q ? "#" + c.rank_q : "–"}/${c.rank_t ? "#" + c.rank_t : "–"}/${c.rank_c ? "#" + c.rank_c : "–"}</td>`
        : "";

      return `
        <tr class="combo-row ${hiClass}" data-combo-key="${esc(c.key)}">
          <td>${frontCell}</td>
          <td><strong>${esc(c.model)}</strong></td>
          <td>${esc(c.harness)}</td>
          <td><span class="${tkBadgeClass(c.track)}">${esc(c.track)}</span></td>
          <td class="num score-strong">${c.suite.toFixed(1)}</td>
          <td class="num ${mfrCls}">${c.mfr}/10</td>
          <td><div class="mini-heat">${miniCells}</div></td>
          <td class="num">${fmtMin(c.time_min)}m</td>
          <td class="num">${fmtMin(c.tool_min)}m</td>
          <td class="num">${fmtTok(c.tokens_m)}M</td>
          <td class="num">${fmtUsd(c.cost_usd, c.cost_reported)}</td>
          ${extraCols}
        </tr>`;
    }).join("");

    slot.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            ${isV3 ? th("front_sort", "Front", false, true) : "<th>Limit</th>"}
            ${th("model", "Model", false, true)}
            ${th("harness", "Harness", false, true)}
            ${th("track", "Toolkit", false, true)}
            ${th("suite", "Suite", true, false)}
            ${th("mfr", "Mfr", true, false)}
            <th>Per-Board Heatmap (00..09)</th>
            ${th("time_min", "Time", true, true)}
            ${th("tool_min", "In Tools", true, true)}
            ${th("tokens_m", "Tokens", true, true)}
            ${th("cost_usd", "Cost", true, true)}
            ${extraHeads}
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
        selectBoard(bid, true);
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

    const emptySlot = document.getElementById("v3-empty-slot");
    const explorer = document.getElementById("scored-explorer");
    const v3Empty = view === "v3" && DATA.v3_full.combos.length === 0;
    if (emptySlot) emptySlot.classList.toggle("hidden", !v3Empty);
    if (explorer) explorer.classList.toggle("hidden", v3Empty);

    renderProtocolBanner();
    if (!v3Empty) {
      renderScatterPlot();
      renderFindingsPanel();
      renderLeaderboardTable();
    }
    renderMatrixTable();
    renderBoardInspector();
  }

  function renderBoardTabs() {
    const slot = document.getElementById("board-tabs-slot");
    if (!slot) return;
    slot.innerHTML = DATA.boards.map((b) => {
      const active = b.id === state.selectedBoardId;
      return `
        <button type="button" class="board-tab ${active ? "active" : ""}" data-board-id="${esc(b.id)}" role="tab" aria-selected="${active ? "true" : "false"}">
          <span class="board-tab-id">
            <span>${esc(b.short_id)}</span>
            <span class="board-tab-layers">${b.max_layers}L · ${b.requirement_count}R</span>
          </span>
          <span class="board-tab-title">${esc(b.title)}</span>
        </button>`;
    }).join("");

    slot.querySelectorAll(".board-tab").forEach((btn) => {
      btn.addEventListener("click", () => selectBoard(btn.getAttribute("data-board-id"), false));
    });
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
        <span class="matrix-run-tk" style="${tkCls}">${esc(r.track)}</span>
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
          <td class="matrix-board-name" title="${esc(b.id + " · " + b.title)}"><strong style="color:var(--neon-cyan)">${esc(b.short_id)}</strong> · ${esc(b.title)}</td>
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
      tr.addEventListener("click", () => selectBoard(tr.getAttribute("data-board-id"), false));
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
    const showBrief = state.inspectorTab === "all" || state.inspectorTab === "brief";
    const showReqs = state.inspectorTab === "all" || state.inspectorTab === "reqs";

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
              <code style="font-size:0.68rem">${esc(r.run_id)}</code>
            </div>
            <div class="brc-score-wrap">
              <strong style="font-size:0.95rem">${br.score.toFixed(1)}</strong>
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
          <span class="chip chip-cyan">max ${board.max_layers} copper layers</span>
          <span class="chip">${esc(sizeTxt)}</span>
          <span class="chip">${esc(board.fab)} · ${esc(board.assembly)}</span>
          <span class="chip chip-orange">${board.requirement_count} reqs (${board.must_count} must · ${board.optional_count} opt)</span>
          <span class="chip">hint: ${esc(board.difficulty_hint)}</span>
        </div>
      </div>
      <div class="inspector-grid">
        <div class="inspector-col">
          <div class="sub-tabs">
            <h4 class="sub-heading">Customer Specification</h4>
            <div class="seg-group">
              <button type="button" class="seg-btn ${state.inspectorTab === "all" ? "active-cyan" : ""}" data-insp-tab="all">Brief + Reqs</button>
              <button type="button" class="seg-btn ${state.inspectorTab === "brief" ? "active-cyan" : ""}" data-insp-tab="brief">BRIEF.md</button>
              <button type="button" class="seg-btn ${state.inspectorTab === "reqs" ? "active-cyan" : ""}" data-insp-tab="reqs">requirements.toml (${board.requirement_count})</button>
            </div>
          </div>
          ${showBrief ? `<div class="brief-prose" style="${showReqs ? "max-height:300px;margin-bottom:0.9rem;border-bottom:1px solid var(--night-700);padding-bottom:0.8rem;" : ""}">${board.brief_html}</div>` : ""}
          ${showReqs ? `<div class="req-list" style="${showBrief ? "max-height:300px;" : ""}">${reqsHtml}</div>` : ""}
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

  function selectBoard(boardId, scrollIntoView) {
    if (!boardId) return;
    state.selectedBoardId = boardId;
    renderBoardTabs();
    renderMatrixTable();
    renderBoardInspector();
    if (scrollIntoView) {
      const el = document.getElementById("board-inspector-slot");
      if (el) el.scrollIntoView({ behavior: "instant", block: "start" });
    }
  }

  function bindControls() {
    const btnV3 = document.getElementById("btn-view-v3");
    const btnV2 = document.getElementById("btn-view-v2");
    if (btnV3) btnV3.addEventListener("click", () => setView("v3"));
    if (btnV2) btnV2.addEventListener("click", () => setView("v2"));

    const emptySwitchBtn = document.getElementById("empty-switch-v2");
    if (emptySwitchBtn) emptySwitchBtn.addEventListener("click", () => setView("v2"));

    document.querySelectorAll("#y-axis-group .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.yAxis = btn.getAttribute("data-yaxis");
        document.querySelectorAll("#y-axis-group .seg-btn").forEach((b) => b.classList.toggle("active-cyan", b === btn));
        renderScatterPlot();
      });
    });

    document.querySelectorAll("#x-axis-group .seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.xAxis = btn.getAttribute("data-xaxis");
        document.querySelectorAll("#x-axis-group .seg-btn").forEach((b) => b.classList.toggle("active-cyan", b === btn));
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
  setView(state.view);
  renderBoardTabs();
})();
