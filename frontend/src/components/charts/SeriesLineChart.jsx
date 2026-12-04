import React from "react";
import { fmtNumber } from "../../lib/format.js";
import { linear, niceTicks, tickLabel } from "../../lib/scale.js";
import { ChartTable } from "./ChartTable.jsx";

const W = 640, H = 300, M = { t: 16, r: 16, b: 64, l: 52 };

// Multi-series line chart over an ORDERED categorical axis (e.g. handoff 1, 2, 3 ...), same props as BarChart.
// `null` values are never drawn as zero and never interpolated: the line breaks and an "n/a" is shown at the baseline.
export default function SeriesLineChart({ id, title, unit, categories, series, digits = 1, categoryHeader }) {
  const vals = series.flatMap((s) => s.values).filter((v) => v !== null && v !== undefined);
  const max = vals.length ? Math.max(...vals) : 0;
  const ticks = niceTicks(0, max, 5, true);
  const y = linear(ticks[0], ticks[ticks.length - 1], H - M.b, M.t);
  const n = categories.length;
  const x = (i) => (n <= 1 ? (M.l + W - M.r) / 2 : M.l + 16 + (i * (W - M.l - M.r - 32)) / (n - 1));
  const every = Math.max(1, Math.ceil(n / 12)); // thin the x labels when there are many points
  const has = (v) => v !== null && v !== undefined;
  const label = `${title}${unit ? ` in ${unit}` : ""}: ${categories.map((c, i) => `${c} ${series.map((s) => `${s.name} ${has(s.values[i]) ? fmtNumber(s.values[i], digits) : "not available"}`).join(", ")}`).join("; ")}`;
  const pathFor = (s) => { let d = "", pen = false; s.values.forEach((v, i) => { if (!has(v)) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)} `; pen = true; }); return d.trim(); };
  return (
    <figure className="chart" data-chart={id}>
      <figcaption><strong>{title}</strong>{unit ? <span className="muted"> · {unit}</span> : null}</figcaption>
      {vals.length === 0 ? <p className="muted chart-empty">No measured values for this chart (all values are “not measurable”).</p> : null}
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} preserveAspectRatio="xMidYMid meet">
        {ticks.map((t) => (
          <g key={t}><line x1={M.l} x2={W - M.r} y1={y(t)} y2={y(t)} className="grid" /><text x={M.l - 6} y={y(t) + 4} textAnchor="end" className="tick">{tickLabel(t)}</text></g>
        ))}
        <line x1={M.l} x2={W - M.r} y1={y(0)} y2={y(0)} className="axis" />
        {categories.map((c, i) => (i % every === 0 ? (
          <text key={`${c}-${i}`} x={x(i)} y={H - M.b + 16} textAnchor="middle" className="cat">{String(c).split(" · ").map((p, k) => <tspan key={k} x={x(i)} dy={k ? 13 : 0}>{p}</tspan>)}</text>
        ) : null))}
        {series.map((s, si) => <path key={`l-${s.key || si}`} d={pathFor(s)} fill="none" className={`line s${si % 6}`} />)}
        {series.map((s, si) => s.values.map((v, i) => (has(v)
          ? <circle key={`${s.key || si}-${i}`} cx={x(i)} cy={y(v)} r="3.5" className={`point s${si % 6}`}><title>{`${categories[i]} — ${s.name}: ${fmtNumber(v, digits)}${unit ? ` ${unit}` : ""}`}</title></circle>
          : null)))}
        {categories.map((c, i) => (series.every((s) => !has(s.values[i])) ? <text key={`na-${i}`} x={x(i)} y={y(0) - 4} textAnchor="middle" className="na">n/a</text> : null))}
        {series.length === 1 && n <= 12 ? series[0].values.map((v, i) => (has(v) ? <text key={`v-${i}`} x={x(i)} y={y(v) - 8} textAnchor="middle" className="value">{fmtNumber(v, digits)}</text> : null)) : null}
      </svg>
      {series.length > 1 ? <ul className="legend">{series.map((s, si) => <li key={s.key || si}><span className={`swatch s${si % 6}`} />{s.name}</li>)}</ul> : null}
      <ChartTable categories={categories} series={series} digits={digits} unit={unit} categoryHeader={categoryHeader} />
    </figure>
  );
}
