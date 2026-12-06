import fs from "node:fs";
import * as d3 from "d3";

const rawInput = fs.readFileSync(0, "utf8");
const spec = JSON.parse(rawInput);

const languages = Array.isArray(spec.languages) ? spec.languages : [];
const ring = spec.ring || { innerRadius: 36, outerRadius: 54, padAngle: 0.03, cornerRadius: 2.5 };
const barsCfg = spec.bars || { x: 472, width: 282, yTop: 104, yBottom: 198 };

const totalBytes = d3.sum(languages, (d) => Math.max(0, Number(d.bytes) || 0));
const minVisualBytes = languages.length > 1 && totalBytes > 0 ? totalBytes * 0.018 : 0;

const pieData = languages.map((d) => ({
  ...d,
  visualBytes: Math.max(Number(d.bytes) || 0, minVisualBytes),
}));

const pie = d3
  .pie()
  .sort(null)
  .value((d) => d.visualBytes)
  .padAngle(languages.length > 1 ? ring.padAngle : 0);

const arcGen = d3
  .arc()
  .innerRadius(ring.innerRadius)
  .outerRadius(ring.outerRadius)
  .cornerRadius(ring.cornerRadius);

const arcs = pie(pieData).map((slice) => ({
  name: slice.data.name,
  bytes: slice.data.bytes,
  pct: slice.data.pct,
  pctLabel: slice.data.pctLabel,
  sizeLabel: slice.data.sizeLabel,
  shade: slice.data.shade,
  d: arcGen(slice) || "",
  startAngle: Number(slice.startAngle.toFixed(4)),
  endAngle: Number(slice.endAngle.toFixed(4)),
}));

const xScale = d3
  .scaleLinear()
  .domain([0, 100])
  .range([barsCfg.x, barsCfg.x + barsCfg.width]);

const yBand = d3
  .scaleBand()
  .domain(languages.map((d) => d.name))
  .range([barsCfg.yTop, barsCfg.yBottom])
  .paddingInner(0.34)
  .paddingOuter(0.12);

const bandHeight = languages.length > 0 ? yBand.bandwidth() : 12;
const barHeight = Math.min(14, Math.max(8, Number(bandHeight.toFixed(2))));

const bars = languages.map((d) => {
  const bandTop = yBand(d.name) ?? barsCfg.yTop;
  const barY = bandTop + (bandHeight - barHeight) / 2;
  const rawWidth = xScale(d.pct) - barsCfg.x;
  const barW = d.bytes > 0 ? Math.max(3, rawWidth) : 0;
  return {
    name: d.name,
    bytes: d.bytes,
    pct: d.pct,
    pctLabel: d.pctLabel,
    sizeLabel: d.sizeLabel,
    shade: d.shade,
    x: Number(barsCfg.x.toFixed(2)),
    y: Number(barY.toFixed(2)),
    w: Number(barW.toFixed(2)),
    h: Number(barHeight.toFixed(2)),
    midY: Number((barY + barHeight / 2).toFixed(2)),
  };
});

const ticks = [0, 25, 50, 75, 100].map((v) => ({
  value: v,
  label: `${v}%`,
  x: Number(xScale(v).toFixed(2)),
}));

process.stdout.write(JSON.stringify({ engine: "d3", version: d3.version, arcs, bars, ticks }));
