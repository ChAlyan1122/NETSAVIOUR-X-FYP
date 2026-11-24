import React, { useEffect, useId, useRef, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Focus,
  Globe,
  Laptop,
  Monitor,
  Network,
  Minus,
  Plus,
  Router,
  Server,
  Terminal,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  ReferenceLine,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { hierarchy, tree } from "d3-hierarchy";
import { fmtTime, measure, sortedReadings, titleCase } from "./data.js";

export function Logo() {
  return (
    <span className="logo">
      <svg aria-hidden="true" viewBox="0 0 34 34">
        <path
          d="M4 22V10l6-4 13 13v-8l7-4v18l-6 4L11 16v10l-7 4z"
          fill="currentColor"
        />
      </svg>
      <span className="edition-logo">
        SENTRAVYON <small>NETSAVIOUR X RESEARCH EDITION</small>
      </span>
    </span>
  );
}
const tones = {
  online: "green",
  up: "green",
  available: "green",
  normal: "green",
  ordinary: "green",
  expected_load: "green",
  active: "green",
  approved: "green",
  resolved: "green",
  critical: "red",
  offline: "red",
  down: "red",
  security_review: "red",
  suspicious: "red",
  network_fault: "red",
  warning: "amber",
  unexplained_load: "amber",
  degraded: "amber",
  open: "amber",
  investigating: "amber",
  scheduled: "blue",
  preview: "blue",
  standby: "blue",
  scored: "green",
  ended: "muted",
  high: "red",
  medium: "amber",
  low: "green",
  evaluated: "blue",
  executed: "green",
  failed: "red",
  rolled_back: "blue",
  supported: "green",
  consistent: "green",
  matched: "green",
  expired: "amber",
  insufficient_evidence: "amber",
  contradicted: "red",
  rejected: "red",
  inconsistent: "red",
};
export function Badge({ value, children }) {
  return (
    <span className={"badge " + (tones[value] || "muted")}>
      <i />
      {children || titleCase(value)}
    </span>
  );
}
export function Empty({ children, icon: Icon = Activity }) {
  return (
    <div className="empty">
      <Icon size={23} strokeWidth={1.4} />
      <span>{children}</span>
    </div>
  );
}
export function Panel({ title, icon: Icon, aside, children, className = "" }) {
  return (
    <section className={"panel " + className}>
      <header className="panel-head">
        <h2>
          {Icon && <Icon size={18} />} {title}
        </h2>
        {aside}
      </header>
      {children}
    </section>
  );
}
export function Jump({ to, children = "Open" }) {
  return (
    <a className="text-link" href={"#" + to}>
      {children} <ArrowUpRight size={15} />
    </a>
  );
}
export function KeyValue({ name, children }) {
  return (
    <div className="kv">
      <span>{name}</span>
      <strong>{children}</strong>
    </div>
  );
}
export function Stat({
  icon: Icon,
  name,
  value,
  unit,
  detail,
  color = "green",
  to,
}) {
  const Wrapper = to ? "a" : "div";
  return (
    <Wrapper className={"stat" + (to ? " stat-linked" : "")} href={to ? "#" + to : undefined}>
      <div className="stat-name">
        {to && <Icon className={"tint-" + color} size={17} />}
        <span>{name}</span>
        {!to && <Icon className={"tint-" + color} size={17} />}
        {to && <ArrowUpRight size={14} className="stat-open" aria-hidden="true" />}
      </div>
      <div className="stat-number" key={String(value)}>
        {value}
        <small>{unit}</small>
      </div>
      <div className="stat-detail">{detail}</div>
    </Wrapper>
  );
}
export function Trend({ observations }) {
  const [metric, setMetric] = useState("traffic_mbps");
  const [limit, setLimit] = useState(24);
  const [pinned, setPinned] = useState("");
  const fillId = useId().replace(/:/g, "");
  const config = {
    traffic_mbps: ["Traffic", "Mbps", "#53d7c6"],
    latency_ms: ["Latency", "ms", "#88a9ff"],
    packet_loss_pct: ["Packet loss", "%", "#f0bc75"],
  };
  const [name, unit, color] = config[metric];
  const rows = sortedReadings(observations, limit);
  const selected = rows.find((r) => String(r.id) === pinned) || rows.at(-1);
  const hasValues = rows.some((r) => Number.isFinite(r[metric]));
  return (
    <Panel
      title="Telemetry trend"
      className="recorded-trend"
      icon={Activity}
      aside={
        <select
          className="compact"
          aria-label="Chart window"
          value={limit}
          onChange={(e) => setLimit(+e.target.value)}
        >
          <option value={12}>Last 12 windows</option>
          <option value={24}>Last 24 windows</option>
          <option value={100}>Last 100 windows</option>
        </select>
      }
    >
      <div className="chart-tools">
        <div className="segments">
          {Object.entries(config).map(([k, [n]]) => (
            <button
              key={k}
              className={k === metric ? "selected" : ""}
              aria-pressed={k === metric}
              onClick={() => setMetric(k)}
            >
              {n}
            </button>
          ))}
        </div>
        <small>{rows.length} saved {rows.length === 1 ? "window" : "windows"} · {unit}</small>
      </div>
      {hasValues ? (
        <div
          className="chart"
          role="img"
          aria-label={
            name +
            " chart. Latest value " +
            measure(rows.at(-1)[metric], 2) +
            " " +
            unit
          }
        >
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <AreaChart
              data={rows}
              onClick={(point) => {
                const id = point?.activeLabel;
                if (id != null) setPinned(String(id));
              }}
              margin={{ top: 15, right: 19, left: 0, bottom: 1 }}
            >
              <defs>
                <linearGradient id={fillId} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={color} stopOpacity={0.28} />
                  <stop offset="100%" stopColor={color} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                vertical={false}
                stroke="#31445b"
                strokeDasharray="3 6"
              />
              <XAxis
                dataKey="id"
                tickFormatter={(value) => "#" + value}
                tick={{ fill: "#a3b7ca", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                minTickGap={36}
                dy={6}
              />
              <YAxis
                width={49}
                tick={{ fill: "#a3b7ca", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: "#142338",
                  border: "1px solid #405574",
                  borderRadius: 6,
                  color: "#f3f8f5",
                }}
                formatter={(v) => [measure(v, 2) + " " + unit, name]}
                labelFormatter={(id) => {
                  const row = rows.find((item) => item.id === id);
                  return row ? "#" + id + " · " + fmtTime(row.timestamp) : "#" + id;
                }}
              />
              {pinned && selected && <ReferenceLine x={selected.id} stroke="#b9c8dc" strokeDasharray="3 4" />}
              <Area
                dataKey={metric}
                type="linear"
                stroke={color}
                strokeWidth={2}
                fill={"url(#" + fillId + ")"}
                dot={{ r: 2, fill: color, strokeWidth: 0 }}
                activeDot={{ r: 5 }}
                connectNulls={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      ) : <Empty>{rows.length ? "These saved windows have no measured " + name.toLowerCase() + " value." : "Run a scenario to record the first observation window."}</Empty>}
      {selected && (
        <div className="reading-inspector">
          <label>Inspect window
            <select aria-label="Inspect chart window" value={selected.id}
              onChange={(event) => setPinned(event.target.value)}>
              {[...rows].reverse().map((r) => <option key={r.id} value={r.id}>#{r.id} · {fmtTime(r.timestamp)}</option>)}
            </select>
          </label>
          <div><span>{name}</span><strong>{Number.isFinite(selected[metric]) ? measure(selected[metric], 2) + " " + unit : "No measurement"}</strong></div>
          <a className="text-link" href={"#diagnosis?observation=" + selected.id}>Inspect evidence <ArrowUpRight size={14} /></a>
        </div>
      )}
    </Panel>
  );
}

function deviceIcon(device) {
  const type = (device.role + " " + device.id).toLowerCase();
  if (/internet|gateway|wan/.test(type)) return Globe;
  if (/switch|router|core/.test(type)) return Router;
  if (/server|portal|application/.test(type)) return Server;
  if (/admin/.test(type)) return Terminal;
  if (/student|teacher|faculty/.test(type)) return Laptop;
  return Monitor;
}
function buildLayout(devices, links, narrow) {
  if (!devices.length) return [];
  const byId = new Map(devices.map((d) => [d.id, d]));
  const connected = new Map(devices.map((d) => [d.id, []]));
  for (const link of links) {
    // Lay out the primary tree first. The standby edge is drawn across that tree.
    if (!link.is_backup && byId.has(link.source) && byId.has(link.target)) {
      connected.get(link.source).push(link.target);
      connected.get(link.target).push(link.source);
    }
  }
  const start =
    devices.find((d) =>
      /internet|wan/.test((d.role + " " + d.id).toLowerCase()),
    ) || devices[0];
  const visited = new Set();
  function branch(id) {
    visited.add(id);
    const children = [];
    for (const next of connected.get(id))
      if (!visited.has(next)) children.push(branch(next));
    return { id, children };
  }
  const root = branch(start.id);
  for (const d of devices)
    if (!visited.has(d.id)) root.children.push(branch(d.id));
  const layout = tree().size(narrow ? [330, 330] : [280, 594])(hierarchy(root));
  return layout
    .descendants()
    .map((n) => ({
      ...byId.get(n.data.id),
      x: narrow ? 22 + n.x : 78 + n.y,
      y: narrow ? 41 + n.y : 18 + n.x,
    }));
}

function labelLines(name) {
  const lines = [""];
  for (const word of name.split(" ")) {
    const index = lines.length - 1;
    if (lines[index] && (lines[index] + " " + word).length > 15) lines.push(word);
    else lines[index] += (lines[index] ? " " : "") + word;
  }
  return lines;
}

const HOME_VIEW = { zoom: 1, x: 0, y: 0 };
const bound = (value, limit) => Math.max(-limit, Math.min(limit, value));

export function Topology({ devices, links, full = false, selectedNodeId, onSelectNode }) {
  const [localId, setLocalId] = useState(null);
  const selected = selectedNodeId === undefined ? localId : selectedNodeId;
  const setSelected = onSelectNode || setLocalId;
  const [view, setView] = useState(HOME_VIEW);
  const [narrow, setNarrow] = useState(false);
  const frame = useRef(null);
  const drag = useRef(null);
  const helpId = useId();
  const width = narrow ? 374 : 750;
  const height = narrow ? 430 : 328;
  const nodes = buildLayout(devices, links, narrow);
  const current = nodes.find((d) => d.id === selected);
  const map = new Map(nodes.map((d) => [d.id, d]));
  const adjacent = current ? links.filter((l) => l.source === current.id || l.target === current.id) : [];
  useEffect(() => {
    if (!frame.current) return;
    const observer = new ResizeObserver(([entry]) => setNarrow(entry.contentRect.width < 495));
    observer.observe(frame.current);
    return () => observer.disconnect();
  }, [Boolean(nodes.length)]);
  useEffect(() => { setView(HOME_VIEW); }, [narrow]);
  function zoomBy(delta) {
    setView((previous) => {
      const zoom = Math.min(2.5, Math.max(1, previous.zoom + delta));
      return { zoom, x: bound(previous.x, (zoom - 1) * width / 2), y: bound(previous.y, (zoom - 1) * height / 2) };
    });
  }
  function shiftView(x, y) {
    setView((v) => ({
      zoom: v.zoom, x: bound(v.x + x, (v.zoom - 1) * width / 2),
      y: bound(v.y + y, (v.zoom - 1) * height / 2),
    }));
  }
  function onMapKey(event) {
    if (event.currentTarget !== event.target) return;
    const directions = { ArrowLeft: [32, 0], ArrowRight: [-32, 0], ArrowUp: [0, 32], ArrowDown: [0, -32] };
    if (directions[event.key]) shiftView(...directions[event.key]);
    else if (["+", "="].includes(event.key)) zoomBy(.25);
    else if (event.key === "-") zoomBy(-.25);
    else if (event.key === "Home") setView(HOME_VIEW);
    else return;
    event.preventDefault();
  }
  function startDrag(e) {
    if (!full || view.zoom === 1 || e.button !== 0 || e.target.closest(".map-node")) return;
    drag.current = { x: e.clientX, y: e.clientY };
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function moveDrag(e) {
    if (!drag.current || !e.currentTarget.hasPointerCapture(e.pointerId)) return;
    const ratio = e.currentTarget.getScreenCTM()?.a;
    if (!ratio) return;
    shiftView((e.clientX - drag.current.x) / ratio, (e.clientY - drag.current.y) / ratio);
    drag.current = { x: e.clientX, y: e.clientY };
  }
  return (
    <Panel
      className={"campus-map" + (full ? " campus-map-full" : "")}
      title="Campus topology"
      icon={Network}
      aside={
        full ? (
          <span className="mono small">
            {devices.length} nodes · {links.length} links
          </span>
        ) : (
          <Jump to="topology">Expand</Jump>
        )
      }
    >
      {!nodes.length ? (
        <Empty icon={Network}>No devices in the virtual inventory.</Empty>
      ) : (
        <div ref={frame} className={"net-map" + (view.zoom > 1 ? " map-zoomed" : "")}>
          <svg
            viewBox={`0 0 ${width} ${height}`}
            role="group"
            tabIndex={full ? 0 : undefined}
            aria-label="Interactive simulated campus topology"
            aria-describedby={full ? helpId : undefined}
            onKeyDown={full ? onMapKey : undefined}
            onPointerDown={startDrag}
            onPointerMove={moveDrag}
            onLostPointerCapture={() => { drag.current = null; }}
          >
            <g className="map-projection" transform={`translate(${width / 2 + view.x} ${height / 2 + view.y}) scale(${view.zoom}) translate(${-width / 2} ${-height / 2})`}>
            {links.map((l) => {
              const a = map.get(l.source),
                b = map.get(l.target);
              if (!a || !b) return null;
              return (
                <path
                  key={l.id}
                  className={"edge " + l.status}
                  d={l.is_backup
                    ? (narrow
                      ? `M${a.x},${a.y} Q${(a.x + b.x) / 2},${Math.min(a.y, b.y) - 45} ${b.x},${b.y}`
                      : `M${a.x},${a.y} Q${Math.max(a.x, b.x) + 56},${(a.y + b.y) / 2} ${b.x},${b.y}`)
                    : `M${a.x},${a.y} L${b.x},${b.y}`}
                  fill="none"
                >
                  <title>{a.name + " to " + b.name + " · " + l.status}</title>
                </path>
              );
            })}
            {nodes.map((d) => {
              const Icon = deviceIcon(d);
              return (
                <g
                  key={d.id}
                  role="button"
                  tabIndex={0}
                  aria-label={d.name + ", " + d.status}
                  aria-pressed={selected === d.id}
                  onClick={() => setSelected(d.id)}
                  onKeyDown={(e) => {
                    if (["Enter", " "].includes(e.key)) {
                      e.preventDefault();
                      setSelected(d.id);
                    }
                  }}
                  transform={"translate(" + d.x + "," + d.y + ")"}
                  className={
                    "map-node " +
                    d.status +
                    (d.id === selected ? " chosen" : "")
                  }
                >
                  <title>{d.name + " · " + d.status}</title>
                  <rect x="-19" y="-19" width="38" height="38" rx="9" />
                  <Icon
                    x="-10"
                    y="-10"
                    width="20"
                    height="20"
                    strokeWidth="1.8"
                  />
                  <circle className="node-status" cx="15" cy="-15" r="4" />
                  <text textAnchor="middle" y="35">
                    {labelLines(d.name).map((s, i) => <tspan key={i} x="0" dy={i ? "1.1em" : "0"}>{s}</tspan>)}
                  </text>
                </g>
              );
            })}
            </g>
          </svg>
          {full && <div className="map-toolbar" role="group" aria-label="Map view">
            <button type="button" title="Zoom out" aria-label="Zoom out" disabled={view.zoom === 1} onClick={() => zoomBy(-.25)}><Minus size={15} /></button>
            <span aria-live="polite">{Math.round(view.zoom * 100)}%</span>
            <button type="button" title="Zoom in" aria-label="Zoom in" disabled={view.zoom === 2.5} onClick={() => zoomBy(.25)}><Plus size={15} /></button>
            <button type="button" title="Fit topology to view" aria-label="Fit topology to view" onClick={() => setView(HOME_VIEW)}><Focus size={16} /></button>
          </div>}
        </div>
      )}
      <div className="map-footer">
        {current ? (
          <span>
            <strong>{current.name}</strong> · {titleCase(current.role)} ·{" "}
            <Badge value={current.status} /> · {adjacent.length} connected {adjacent.length === 1 ? "link" : "links"}
          </span>
        ) : (
          <span>Select a node to inspect it</span>
        )}
        <span className="legend">
          <i className="line-key" />
          Up <i className="line-key down" />
          Down <i className="line-key standby" />
          Standby
          {links.some((l) => l.status === "unknown") && <> <i className="line-key unknown" /> Unknown</>}
        </span>
      </div>
      {full && <p className="map-instructions" id={helpId}>Zoom in to pan. Drag the canvas or focus it and use the arrow keys. Home fits the map.</p>}
    </Panel>
  );
}
