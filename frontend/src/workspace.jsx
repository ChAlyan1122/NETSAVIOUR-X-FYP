import React, { useEffect, useRef, useState } from "react";
import "./workspace-redesign.css";
import { Diagnosis, Explanation } from "./forecast-view.jsx";
import { useObservation } from "./use-observation.js";
import {
  Activity,
  ArrowUpRight,
  CalendarDays,
  Cable,
  ChevronRight,
  ClipboardList,
  Clock3,
  Monitor,
  Network,
  Play,
  Radio,
  ListFilter,
  Search,
  Server,
  ShieldAlert,
  Workflow,
} from "lucide-react";
import {
  fmtDate,
  fmtTime,
  measure,
  rate,
  scenarios,
  titleCase,
  eventState,
  triageIncidents,
} from "./data.js";
import {
  Badge,
  Empty,
  Jump,
  KeyValue,
  Panel,
  Stat,
  Topology,
  Trend,
} from "./visuals.jsx";

export function ScenarioRunner({ run, busy }) {
  const [scenario, setScenario] = useState("normal");
  return (
    <form
      className="runner"
      onSubmit={(e) => {
        e.preventDefault();
        run(scenario);
      }}
    >
      <div className="runner-label">
        <span className="runner-icon">
          <Workflow size={22} />
        </span>
        <div>
          <strong>Scenario runner</strong>
          <small>Record one independent 10-second window.</small>
        </div>
      </div>
      <div className="inline-controls">
        <select
          aria-label="Simulation scenario"
          disabled={busy}
          value={scenario}
          onChange={(e) => setScenario(e.target.value)}
        >
          {Object.entries(scenarios).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        <button className="primary" disabled={busy}>
          <Play size={15} fill="currentColor" />
          {busy ? "Recording…" : "Run scenario"}
        </button>
      </div>
    </form>
  );
}
export function Summary({ data }) {
  const current = data.observations[0];
  const online = data.devices.filter((d) => d.status === "online").length;
  const security = data.incidents.filter(
    (i) => i.classification === "security_review" && i.status !== "resolved",
  ).length;
  const critical = data.services.filter((s) => s.priority === 1);
  return (
    <div className="stats campus-kpis">
      <Stat
        name="Devices online"
        icon={Monitor}
        color="blue"
        to="topology"
        value={current ? online : "—"}
        unit={" / " + data.devices.length}
        detail="Virtual campus inventory"
      />
      <Stat
        name="Security reviews"
        icon={ShieldAlert}
        color="amber"
        to="security"
        value={security}
        detail={
          data.incident_total > data.incidents.length
            ? "Open in latest " + data.incidents.length + " cases"
            : "Open or investigating"
        }
      />
      <Stat
        name="Priority 1 services"
        icon={Server}
        color="green"
        to="services"
        value={
          current
            ? critical.filter((s) => s.status === "available").length
            : "—"
        }
        unit={" / " + critical.length}
        detail="Available at latest reading"
      />
    </div>
  );
}

function Posture({ latest, run, busy }) {
  const symptoms = latest?.assessment?.symptoms;
  const known = Array.isArray(symptoms);
  const impaired = known && symptoms.length > 0;
  return (
    <section className={"posture-band " + (known ? impaired ? "posture-impaired" : "posture-healthy" : "posture-unknown")} aria-label="Campus posture and simulation">
      <div className="posture-information">
        <span className="posture-icon"><Activity size={23} aria-hidden="true" /></span>
        <div className="posture-body">
          <h2>Network health</h2>
          <strong className="posture-state" key={known ? impaired : "unknown"}>{known ? impaired ? "Impaired" : "Healthy" : "Unknown"}</strong>
          <p>{known ? symptoms.join(" · ") || "No recorded health symptoms" : "Run the first scenario to establish campus health."}</p>
          {latest && <a className="posture-source" href={"#diagnosis?observation=" + latest.id}>Window #{latest.id} · {fmtTime(latest.timestamp)} <ArrowUpRight size={13} /></a>}
        </div>
      </div>
      <ScenarioRunner run={run} busy={busy} />
    </section>
  );
}
function Latest({ record }) {
  return (
    <Panel
      title="Latest assessment"
      icon={Radio}
      aside={record && <Jump to={"diagnosis?observation=" + record.id}>Details</Jump>}
    >
      {record ? (
        <div className="pad">
          <Badge value={record.assessment.severity} />
          <h3 className="assessment-title">
            {titleCase(record.assessment.classification)}
          </h3>
          <p>
            {record.assessment.evidence[0] ||
              "No supporting evidence recorded."}
          </p>
          <KeyValue name="ML prediction">
            <span className="caps">{titleCase(record.prediction.label)}</span>
          </KeyValue>
          <KeyValue name="Without event context">
            <Badge value={record.assessment.baseline_b} />
          </KeyValue>
          <KeyValue name="Matched event">
            {record.event_names.join(", ") || "None"}
          </KeyValue>
          <KeyValue name="Recorded">{fmtTime(record.timestamp)}</KeyValue>
        </div>
      ) : (
        <Empty icon={Radio}>
          Run a scenario to see the assessment and its evidence.
        </Empty>
      )}
    </Panel>
  );
}
function IncidentWorklist({ data }) {
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(0);
  const ranked = triageIncidents(data.incidents, status);
  const pageSize = 3;
  const currentPage = Math.min(page, Math.max(0, Math.ceil(ranked.length / pageSize) - 1));
  const offset = currentPage * pageSize;
  const serviceNames = new Map(data.services.map((service) => [service.id, service.name]));
  return (
    <Panel className="campus-worklist" title="Incident worklist" icon={ListFilter} aside={<Jump to="incidents">History</Jump>}>
      <div className="worklist-filters" role="group" aria-label="Worklist status">
        {[["", "All active"], ["open", "Open"], ["investigating", "Investigating"]].map(([value, label]) => (
          <button key={value} type="button" aria-pressed={status === value}
            onClick={() => { setStatus(value); setPage(0); }}>{label}</button>
        ))}
      </div>
      {ranked.length ? (
        <ol className="worklist" start={offset + 1}>
          {ranked.slice(offset, offset + pageSize).map((row) => (
            <li key={row.id}>
              <a href={"#incidents?case=" + row.id} aria-label={"Review incident #" + row.id}>
                <div>
                  <span className="worklist-id">#{row.id} · {serviceNames.get(row.service_id) || row.service_id}</span>
                  <strong>{titleCase(row.classification)}</strong>
                  <span className="worklist-state">{titleCase(row.status)} · {fmtDate(row.last_seen || row.timestamp)}</span>
                </div>
                <Badge value={row.priority_level || "unknown"}>
                  {Number.isFinite(row.priority_score) ? titleCase(row.priority_level) + " · " + row.priority_score : "Unscored"}
                </Badge>
                <ChevronRight aria-hidden="true" size={15} />
              </a>
            </li>
          ))}
        </ol>
      ) : (
        <Empty icon={ClipboardList}>{status ? "No " + status + " incidents in the loaded history." : "No active incidents in the loaded history."}</Empty>
      )}
      <footer className="worklist-footer">
        <small role="status">
          {ranked.length ? (offset + 1) + "–" + Math.min(offset + pageSize, ranked.length) + " of " + ranked.length + " · Highest priority first" : "0 matching incidents"}
          {data.incident_total > data.incidents.length && " · Latest " + data.incidents.length + " cases"}
        </small>
        {ranked.length > pageSize && (
          <div>
            <button type="button" aria-label="Previous incidents" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>‹</button>
            <button type="button" aria-label="Next incidents" disabled={offset + pageSize >= ranked.length} onClick={() => setPage(currentPage + 1)}>›</button>
          </div>
        )}
      </footer>
    </Panel>
  );
}
export function Overview({ data, run, busy }) {
  const active = data.incidents.filter((item) => item.status !== "resolved");
  const latestForecast = data.observations.find(
    (r) => r.fault_forecast?.status === "scored",
  );
  return (
    <>
      <Posture latest={data.observations[0]} run={run} busy={busy} />
      <Summary data={data} />
      <div className="grid-2 overview-primary">
        <Topology devices={data.devices} links={data.links} />
        <IncidentWorklist data={data} />
      </div>
      <div className="operations-strip campus-actions">
        <a href="#incidents">
          <strong>{active.length}</strong> active incidents
          {data.incident_total > data.incidents.length
            ? " in recent history"
            : ""}
        </a>
        <a href="#predictions">
          {latestForecast ? (
            <>
              Latest scored fault risk{" "}
              <strong>
                {Math.round(latestForecast.fault_forecast.probability * 100)}%
              </strong>{" "}
              · {latestForecast.fault_forecast.horizon_seconds} s horizon
            </>
          ) : (
            "Open predictive fault lab"
          )}
        </a>
        <a href="#twin">Recovery control center</a>
        <a href="#assurance">Evaluate decision evidence</a>
      </div>
      <div className="grid-2 wide-left">
        <Trend observations={data.observations} />
        <Latest record={data.observations[0]} />
      </div>
      <div className="grid-2 wide-left">
        <ObservationList records={data.observations.slice(0, 5)} compact />
        <Panel
          title="Event schedule"
          icon={CalendarDays}
          aside={<Jump to="events">Manage</Jump>}
        >
          {data.events.length ? (
            <div className="rows campus-agenda">
              {[...data.events]
                .sort((a, b) => Date.parse(b.start_at) - Date.parse(a.start_at))
                .slice(0, 4)
                .map((e) => (
                  <div className="record-row" key={e.id}>
                    <div>
                      <strong>{e.name}</strong>
                      <small>
                        {fmtDate(e.start_at)} · {e.expected_devices} devices
                      </small>
                    </div>
                    <Badge value={eventState(e)} />
                  </div>
                ))}
            </div>
          ) : (
            <Empty icon={CalendarDays}>
              No campus events scheduled. <a className="text-link" href="#events">Schedule an event <ArrowUpRight size={13} /></a>
            </Empty>
          )}
        </Panel>
      </div>
    </>
  );
}
export function ObservationList({ records, compact = false, select }) {
  const [page, setPage] = useState(0);
  const pageSize = 12;
  const lastPage = Math.max(0, Math.ceil(records.length / pageSize) - 1);
  const currentPage = Math.min(page, lastPage);
  const offset = compact ? 0 : currentPage * pageSize;
  const shown = compact ? records : records.slice(offset, offset + pageSize);
  return (
    <Panel
      title={compact ? "Recent observations" : "Monitoring history"}
      icon={Clock3}
      aside={
        compact ? (
          <Jump to="monitoring">View history</Jump>
        ) : (
          <span className="small">{records.length} {records.length === 1 ? "record" : "records"}</span>
        )
      }
    >
      {records.length ? (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Recorded (local)</th>
                <th>Scenario</th>
                <th>Traffic</th>
                <th>Latency</th>
                <th>Loss</th>
                <th>Assessment</th>
                {select && <th>Details</th>}
              </tr>
            </thead>
            <tbody>
              {shown.map((r) => (
                <tr key={r.id}>
                  <td className="observation-stamp"><a href={"#diagnosis?observation=" + r.id}>#{r.id} · {fmtDate(r.timestamp)}</a><small>{r.source || "Source unknown"}{r.lab_run_id ? " · Lab run #" + r.lab_run_id : ""}</small></td>
                  <td>{scenarios[r.scenario] || titleCase(r.scenario)}</td>
                  <td>{measure(r.traffic_mbps, 1)} Mbps</td>
                  <td>
                    {r.latency_ms == null
                      ? "Timeout"
                      : measure(r.latency_ms, 1) + " ms"}
                  </td>
                  <td>{measure(r.packet_loss_pct, 1)}%</td>
                  <td>
                    <Badge value={r.assessment.classification} />
                  </td>
                  {select && (
                    <td>
                      <button
                        className="text-link"
                        onClick={() => select(r.id)}
                      >
                        Inspect <ChevronRight size={14} />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Empty>No matching windows. Run a scenario or change the filters to see saved observations.</Empty>
      )}
      {!compact && lastPage > 0 && (
        <div className="history-pager">
          <span>Windows {offset + 1}–{offset + shown.length} of {records.length}</span>
          <button className="secondary" disabled={!currentPage} onClick={() => setPage(currentPage - 1)}>Previous</button>
          <button className="secondary" disabled={currentPage === lastPage} onClick={() => setPage(currentPage + 1)}>Next</button>
        </div>
      )}
    </Panel>
  );
}
export function Monitoring({ data, run, busy }) {
  const [scenario, setScenario] = useState("");
  const [id, setId] = useState("");
  const [query, setQuery] = useState("");
  const detail = useRef(null);
  const rows = data.observations.filter(
    (r) =>
      (!scenario || r.scenario === scenario) &&
      [
        r.id,
        r.service_id,
        titleCase(r.assessment.classification),
        scenarios[r.scenario],
      ]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const selected = rows.find((r) => r.id === id);
  useEffect(() => {
    if (selected && detail.current) detail.current.focus();
  }, [selected?.id]);
  return (
    <>
      <ScenarioRunner run={run} busy={busy} />
      <div className="filters">
        <label className="search">
          <Search size={16} />
          <input
            aria-label="Search observations"
            placeholder="Search observations"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <select
          aria-label="Filter scenario"
          value={scenario}
          onChange={(e) => setScenario(e.target.value)}
        >
          <option value="">All scenarios</option>
          {Object.entries(scenarios).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </div>
      <Trend observations={rows} />
      <ObservationList key={query + "/" + scenario} records={rows} select={setId} />
      {selected && <div className="health-inspection" role="region" aria-label={"Selected observation #" + selected.id}
        tabIndex={-1} ref={detail}><DecisionRecord r={selected} /></div>}
    </>
  );
}
export function TopologyPage({ data }) {
  const [selected, setSelected] = useState("");
  return (
    <>
      <Topology devices={data.devices} links={data.links} full selectedNodeId={selected} onSelectNode={setSelected} />
      <div className="grid-2">
        <Panel title="Device inventory" icon={Monitor}>
          <div className="rows">
            {data.devices.map((d) => (
              <button type="button" className="record-row map-inventory" key={d.id}
                aria-pressed={selected === d.id} onClick={() => setSelected(d.id)}>
                <div>
                  <strong>{d.name}</strong>
                  <small>
                    {titleCase(d.role)} · {d.id}
                  </small>
                </div>
                <Badge value={d.status} />
              </button>
            ))}
          </div>
        </Panel>
        <Panel title="Network links" icon={Cable}>
          <div className="rows">
            {data.links.map((l) => (
              <div className="record-row" key={l.id}>
                <div>
                  <strong>
                    {data.devices.find((d) => d.id === l.source)?.name ||
                      l.source}{" "}
                    <span className="subtle">↔</span>{" "}
                    {data.devices.find((d) => d.id === l.target)?.name ||
                      l.target}
                  </strong>
                  <small>{l.id}</small>
                </div>
                <Badge value={l.status} />
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </>
  );
}
export function DecisionRecord({ r }) {
  const a = r.assessment;
  return (
    <Panel
      title={"Observation #" + r.id}
      className="observation-record"
      icon={ClipboardList}
      aside={<Badge value={a.severity} />}
    >
      <div className="pad">
        <div className="record-meta">
          {fmtDate(r.timestamp)} · {r.source} · {scenarios[r.scenario]}
        </div>
        <h3 className="assessment-title">{titleCase(a.classification)}</h3>
        <div className="comparison">
          <div>
            <small>A · Rules</small>
            <Badge value={a.baseline_a} />
          </div>
          <div>
            <small>B · Without context</small>
            <Badge value={a.baseline_b} />
          </div>
          <div>
            <small>C · With context</small>
            <Badge value={a.proposed_c} />
          </div>
        </div>
        <div className="grid-2 evidence">
          <div>
            <h4>Recorded evidence</h4>
            <ul>
              {a.evidence.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
            <h4>Detected symptoms</h4>
            {a.symptoms.length ? (
              <ul>
                {a.symptoms.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            ) : (
              <p>None recorded.</p>
            )}
          </div>
          <div>
            <h4>Possible explanations</h4>
            <ul>
              {a.explanations.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
            <h4>Suggested checks</h4>
            <ul>
              {a.actions.map((x) => (
                <li key={x}>{x}</li>
              ))}
            </ul>
          </div>
        </div>
        <details className="inset observation-model">
          <summary>Model and window details</summary>
          <KeyValue name="ML inference">
            <Badge value={r.prediction.label} />
          </KeyValue>
          <p>{r.prediction.reason}</p>
          <KeyValue name="Suspicious class score">
            {rate(r.prediction.probability)}
          </KeyValue>
          <KeyValue name="Matched event">
            {r.event_names.join(", ") || "None"}
          </KeyValue>
          <KeyValue name="Observed service">{r.service_id}</KeyValue>
          <KeyValue name="Participating devices">
            {measure(r.device_count)}
          </KeyValue>
          <KeyValue name="Connections in window">
            {measure(r.connection_count)}
          </KeyValue>
        </details>
      </div>
    </Panel>
  );
}
export function EvidencePage({ data, security = false }) {
  const { id, setId, rows, message } = useObservation(data.observations);
  const [filter, setFilter] = useState(security && !id ? "security_review" : "");
  // A linked window may be ordinary or archived even when the previous filter was suspicious.
  useEffect(() => {
    const linked = rows.find((r) => String(r.id) === id);
    if (linked && filter && linked.assessment.classification !== filter) setFilter("");
  }, [id, rows, filter]);
  const list = rows.filter(
    (r) => !filter || r.assessment.classification === filter,
  );
  const selected = id ? list.find((r) => String(r.id) === id) : list[0];
  return (
    <>
      <div className="filters">
        <label>
          Classification{" "}
          <select
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setId("");
            }}
          >
            <option value="">All classifications</option>
            {[
              "security_review",
              "network_fault",
              "degraded",
              "unexplained_load",
              "expected_load",
              "ordinary",
              "unknown",
            ].map((k) => (
              <option key={k} value={k}>
                {titleCase(k)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Observation{" "}
          <select
            value={selected?.id || ""}
            onChange={(e) => setId(e.target.value)}
          >
            {!selected && <option value="">{message || "No records"}</option>}
            {list.map((r) => (
              <option key={r.id} value={r.id}>
                {"#" +
                  r.id +
                  " · " +
                  fmtDate(r.timestamp) +
                  " · " +
                  scenarios[r.scenario]}
              </option>
            ))}
          </select>
        </label>
      </div>
      {selected ? (
        <>
          <div className="evidence-workbench">
            <Panel title={security ? "Security event history" : "Diagnosis history"} icon={security ? ShieldAlert : ClipboardList}
              aside={<span className="small">{list.length} matching</span>}>
              <ol className="evidence-queue">
                {list.slice(0, 5).map((r) => (
                  <li key={r.id}><button type="button" onClick={() => setId(String(r.id))} aria-pressed={r.id === selected.id}>
                    <span><strong>#{r.id} · {scenarios[r.scenario] || titleCase(r.scenario)}</strong><small>{fmtDate(r.timestamp)} · {titleCase(r.assessment.classification)}</small></span>
                    <Badge value={r.assessment.severity} />
                  </button></li>
                ))}
              </ol>
              {list.length > 5 && <p className="queue-note">Five most recent shown. Use the observation selector for the other windows.</p>}
              {selected.incident_id && <a className="queue-case" href={"#incidents?case=" + selected.incident_id}>Review incident #{selected.incident_id} <ArrowUpRight size={14} /></a>}
            </Panel>
          <DecisionRecord r={selected} />
          </div>
          {security ? (
            <Explanation
              title="Security model explanation"
              value={selected.security_explanation}
            />
          ) : (
            <Diagnosis observation={selected} />
          )}
        </>
      ) : (
        <Panel
          title={security ? "Security event history" : "Diagnosis history"}
          icon={security ? ShieldAlert : Activity}
        >
          <Empty>
            {message || (rows.length ? "No observations match this classification." : "Run a campus scenario to record the first observation.")}
            {!message && (rows.length && filter
              ? <button className="text-link" type="button" onClick={() => { setFilter(""); setId(""); }}>Show all classifications</button>
              : <a className="text-link" href="#overview">Open scenario runner <ArrowUpRight size={14} /></a>)}
          </Empty>
        </Panel>
      )}
      {security && (
        <p className="footnote">
          A suspicious prediction opens an investigation. Administrator findings
          are recorded in Incident memory.
        </p>
      )}
    </>
  );
}
