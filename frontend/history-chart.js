// ClearFolio history charts (#27). Same-origin, no build step, no library.
//
// Draws the saved ScenarioHistory of one READY scenario as two date-aligned
// SVG line views (growth index from 100; rolling sample daily volatility over
// 20 observations), a keyboard date inspector and an HTML data table. Every
// plotted or listed figure is a saved value from the service: this file
// computes no return, weight, growth or volatility. Geometry uses the
// unrounded saved numbers; only visible labels are rounded. workspace.js
// validates the history first and calls render() and clear() so the charts
// change together with the scenario tables.
"use strict";

window.ClearFolioHistory = (() => {
  const SVG = "http://www.w3.org/2000/svg";
  const VIEW = { width: 640, height: 240, left: 64, right: 84, top: 16, bottom: 32 };
  const PLOT = {
    x: VIEW.left, y: VIEW.top,
    w: VIEW.width - VIEW.left - VIEW.right, h: VIEW.height - VIEW.top - VIEW.bottom,
  };
  const SERIES = [["current", "Current"], ["proposed", "Proposed"]];
  // `readout` names the readout cells: readout-<readout>-<series>.
  const CHARTS = [
    { id: "growth-chart", key: "growthIndex", digits: 2, fromZero: false, readout: "growth",
      title: "Growth index, base 100" },
    { id: "risk-chart", key: "rollingVolatility", digits: 6, fromZero: true, readout: "risk",
      title: "Rolling sample daily volatility, 20 observations" },
  ];
  const READOUTS = ["readout-date",
    ...CHARTS.flatMap((c) => SERIES.map(([name]) => `readout-${c.readout}-${name}`))];
  const UNAVAILABLE = "unavailable (fewer than 20 returns)";
  let points = null; // the saved history on screen
  const domains = new Map(); // chart id -> {min, max}, fixed while inspecting

  const $ = (id) => document.getElementById(id);

  function node(tag, attrs = {}, text) {
    const element = document.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
    if (text !== undefined) element.textContent = text;
    return element;
  }

  const coord = (n) => n.toFixed(4);
  const label = (value, digits) => (value === null ? UNAVAILABLE : value.toFixed(digits));

  function niceStep(span) {
    const raw = span / 4;
    const power = 10 ** Math.floor(Math.log10(raw));
    const unit = raw / power;
    return (unit <= 1 ? 1 : unit <= 2 ? 2 : unit <= 5 ? 5 : 10) * power;
  }

  // A readable axis domain that contains every saved value of both series.
  // Volatility starts at zero; growth is padded around its own range.
  function domain(values, fromZero) {
    const lo = Math.min(...values);
    const hi = Math.max(...values);
    if (fromZero) {
      const top = hi > 0 ? hi : 0.001;
      const step = niceStep(top);
      return { min: 0, max: Math.ceil((top * 1.05) / step) * step, step };
    }
    const span = hi - lo > 0 ? hi - lo : 1;
    const step = niceStep(span * 1.16);
    return {
      min: Math.floor((lo - span * 0.08) / step) * step,
      max: Math.ceil((hi + span * 0.08) / step) * step,
      step,
    };
  }

  const xAt = (i) => PLOT.x + (points.length < 2 ? 0 : (i * PLOT.w) / (points.length - 1));
  const yAt = (value, d) => PLOT.y + ((d.max - value) / (d.max - d.min)) * PLOT.h;

  function grid(d) {
    const group = node("g", { class: "grid" });
    const decimals = Math.max(0, -Math.floor(Math.log10(d.step) + 1e-9));
    const count = Math.round((d.max - d.min) / d.step);
    for (let k = 0; k <= count; k += 1) {
      const value = d.min + k * d.step;
      const y = coord(yAt(value, d));
      group.append(node("line", { x1: PLOT.x, x2: PLOT.x + PLOT.w, y1: y, y2: y }),
        node("text", { x: PLOT.x - 8, y, "text-anchor": "end", "dominant-baseline": "middle" },
          value.toFixed(decimals)));
    }
    return group;
  }

  function dateAxis() {
    const group = node("g", { class: "axis" });
    const bottom = PLOT.y + PLOT.h;
    group.append(node("line", { x1: PLOT.x, x2: PLOT.x + PLOT.w, y1: bottom, y2: bottom }));
    const last = points.length - 1;
    const ticks = points.map((p, i) => i).filter((i) => i === 0 || i === last
      || (points[i].date.endsWith("-01") && last - i > 6));
    for (const i of ticks) {
      const anchor = i === 0 ? "start" : i === last ? "end" : "middle";
      group.append(node("line", { x1: coord(xAt(i)), x2: coord(xAt(i)), y1: bottom, y2: bottom + 4 }),
        node("text", { x: coord(xAt(i)), y: bottom + 18, "text-anchor": anchor }, points[i].date));
    }
    return group;
  }

  // Straight segments between observed points; a null value is a gap.
  function line(chart, d, name) {
    let path = "";
    let run = [];
    const singles = [];
    const flush = () => {
      if (run.length === 1) singles.push(run[0]);
      run = [];
    };
    points.forEach((p, i) => {
      const value = p[name][chart.key];
      if (value === null) {
        flush();
        return;
      }
      path += `${run.length ? "L" : "M"}${coord(xAt(i))} ${coord(yAt(value, d))}`;
      run.push([i, value]);
    });
    flush();
    const group = node("g", { class: `series ${name}` });
    group.append(node("path", { d: path, "data-series": name }));
    for (const [i, value] of singles) {
      group.append(node("circle", { cx: coord(xAt(i)), cy: coord(yAt(value, d)), r: 2.5 }));
    }
    return group;
  }

  // Direct labels at each series' last defined point, pushed apart if they collide.
  function directLabels(chart, d) {
    const ends = SERIES.map(([name, text]) => {
      const i = points.map((p) => p[name][chart.key]).findLastIndex((v) => v !== null);
      return { name, text, y: i < 0 ? null : yAt(points[i][name][chart.key], d) };
    }).filter((e) => e.y !== null);
    if (ends.length === 2 && Math.abs(ends[0].y - ends[1].y) < 16) {
      const middle = (ends[0].y + ends[1].y) / 2;
      const [upper, lower] = ends[0].y <= ends[1].y ? ends : [ends[1], ends[0]];
      upper.y = middle - 8;
      lower.y = middle + 8;
    }
    const group = node("g", { class: "direct-labels" });
    for (const e of ends) {
      group.append(node("text", { class: `direct-label ${e.name}`, x: PLOT.x + PLOT.w + 8,
        y: coord(e.y), "dominant-baseline": "middle" }, e.text));
    }
    return group;
  }

  function cursor() {
    const group = node("g", { class: "cursor" });
    group.append(node("line", { y1: PLOT.y, y2: PLOT.y + PLOT.h }));
    for (const [name] of SERIES) group.append(node("circle", { class: name, r: 4 }));
    return group;
  }

  function summary(chart) {
    const last = points[points.length - 1];
    if (chart.key === "growthIndex") {
      return `Growth index from 100 on ${points[0].date}: on ${last.date} Current is `
        + `${label(last.current.growthIndex, 2)} and Proposed is `
        + `${label(last.proposed.growthIndex, 2)}. Every value is in the data table below.`;
    }
    const first = points.find((p) => p.current.rollingVolatility !== null);
    return `Rolling sample daily volatility over 20 observations, unavailable before `
      + `${first ? first.date : "the end of the window"}: on ${last.date} Current is `
      + `${label(last.current.rollingVolatility, 6)} and Proposed is `
      + `${label(last.proposed.rollingVolatility, 6)}. Every value is in the data table below.`;
  }

  function draw(chart) {
    const values = points.flatMap((p) => SERIES.map(([name]) => p[name][chart.key]))
      .filter((v) => v !== null);
    const d = domain(values, chart.fromZero);
    domains.set(chart.id, d);
    const svg = $(chart.id);
    svg.dataset.yMin = String(d.min);
    svg.dataset.yMax = String(d.max);
    svg.dataset.plot = [PLOT.x, PLOT.y, PLOT.w, PLOT.h].join(" ");
    svg.replaceChildren(
      node("title", { id: `${chart.id}-title` }, chart.title),
      node("desc", { id: `${chart.id}-desc` }, summary(chart)),
      grid(d), dateAxis(), ...SERIES.map(([name]) => line(chart, d, name)),
      directLabels(chart, d), cursor());
  }

  function exact(element, value, text) {
    element.textContent = text;
    element.dataset.value = value === null ? "null" : String(value);
  }

  function tableRows() {
    return points.map((p) => {
      const row = document.createElement("tr");
      const date = document.createElement("th");
      date.scope = "row";
      date.textContent = p.date;
      row.append(date);
      for (const chart of CHARTS) {
        for (const [name] of SERIES) {
          const td = document.createElement("td");
          td.className = "num";
          const value = p[name][chart.key];
          exact(td, value, value === null ? "unavailable" : value.toFixed(chart.digits));
          row.append(td);
        }
      }
      return row;
    });
  }

  // Show one date's saved values in the readout and on both charts. The
  // domains never change here.
  function inspect(i) {
    if (points === null) return;
    const point = points[i];
    const slider = $("history-date");
    slider.value = String(i);
    slider.setAttribute("aria-valuetext", point.date);
    $("readout-date").textContent = point.date;
    for (const chart of CHARTS) {
      const d = domains.get(chart.id);
      const svg = $(chart.id);
      const x = coord(xAt(i));
      const mark = svg.querySelector(".cursor line");
      mark.setAttribute("x1", x);
      mark.setAttribute("x2", x);
      for (const [name] of SERIES) {
        const value = point[name][chart.key];
        exact($(`readout-${chart.readout}-${name}`), value, label(value, chart.digits));
        const dot = svg.querySelector(`.cursor circle.${name}`);
        dot.setAttribute("cx", x);
        if (value === null) {
          dot.setAttribute("visibility", "hidden");
        } else {
          dot.setAttribute("cy", coord(yAt(value, d)));
          dot.removeAttribute("visibility");
        }
      }
      svg.dataset.inspected = String(i);
    }
  }

  // Pointer: a click on either chart inspects the nearest saved date.
  function onChartClick(event) {
    if (points === null) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const x = ((event.clientX - rect.left) * VIEW.width) / rect.width;
    const i = Math.round(((x - PLOT.x) / PLOT.w) * (points.length - 1));
    inspect(Math.min(points.length - 1, Math.max(0, i)));
  }

  function clear() {
    points = null;
    domains.clear();
    $("history-view").hidden = true;
    for (const chart of CHARTS) {
      const svg = $(chart.id);
      svg.replaceChildren();
      for (const key of ["yMin", "yMax", "plot", "inspected"]) delete svg.dataset[key];
    }
    $("history-table-body").replaceChildren();
    for (const id of [...READOUTS, "history-fixture", "history-valuation",
      "history-first-rolling"]) {
      $(id).textContent = "";
      delete $(id).dataset.value;
    }
    const slider = $("history-date");
    slider.value = "0";
    slider.removeAttribute("aria-valuetext");
  }

  // `scenario` is the validated READY scenario that owns `history`.
  function render(history, scenario) {
    clear();
    points = history.points;
    const first = points.find((p) => p.current.rollingVolatility !== null);
    $("history-fixture").textContent = scenario.fixtureVersion;
    $("history-valuation").textContent = scenario.valuationDate;
    $("history-first-rolling").textContent = first ? first.date : "not reached in this window";
    $("history-date").max = String(points.length - 1);
    for (const chart of CHARTS) draw(chart);
    $("history-table-body").replaceChildren(...tableRows());
    $("history-view").hidden = false;
    inspect(points.length - 1);
  }

  document.addEventListener("DOMContentLoaded", () => {
    $("history-date").addEventListener("input", (event) => inspect(Number(event.target.value)));
    for (const chart of CHARTS) $(chart.id).addEventListener("click", onChartClick);
  });

  return { render, clear };
})();
