import React, { useEffect, useState } from "react";
import {
  ArrowUpRight,
  CalendarDays,
  Clock3,
  Cpu,
  Database,
  Globe2,
  GraduationCap,
  History,
  Plus,
  Save,
  Search,
  Server,
  ShieldCheck,
  Stethoscope,
} from "lucide-react";
import {
  api,
  eventState,
  features,
  filterIncidents,
  fmtDate,
  localInput,
  measure,
  rate,
  titleCase,
} from "./data.js";
import { Badge, Empty, KeyValue, Panel } from "./visuals.jsx";
import { Explanation, ForecastLab } from "./forecast-view.jsx";
import { RecoveryHistory } from "./recovery-view.jsx";
import { LoadState, useResource } from "./edition-tools.jsx";
import "./investigations.css";

function savedDraft(form) {
  (form.isConnected ? form : document).dispatchEvent(new Event("nsx:draft-saved", { bubbles: true }));
}

function EventAgenda({ events, services }) {
  const [filter, setFilter] = useState("");
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const at = Date.now();
    const next = Math.min(...events.flatMap((event) => [Date.parse(event.start_at), Date.parse(event.end_at)]).filter((boundary) => boundary > at));
    if (!Number.isFinite(next)) return;
    const timer = window.setTimeout(() => setNow(Date.now()), Math.min(next - at + 1, 2147483647));
    return () => window.clearTimeout(timer);
  }, [events, now]);
  const at = Math.max(now, Date.now());
  const order = { active: 0, scheduled: 1, ended: 2 };
  const rows = events.map((event) => ({ ...event, state: eventState(event, at) }))
    .filter((event) => !filter || event.state === filter)
    .sort((a, b) => order[a.state] - order[b.state] || (a.state === "ended"
      ? Date.parse(b.end_at) - Date.parse(a.end_at)
      : Date.parse(a.start_at) - Date.parse(b.start_at)));
  return (
    <Panel title="Scheduled events" icon={Clock3} className="ix-agenda" aside={<span className="small">{events.length} records</span>}>
      <div className="ix-agenda-tools">
        <label htmlFor="agenda-status">Show events</label>
        <select id="agenda-status" value={filter} onChange={(event) => setFilter(event.target.value)}>
          <option value="">All states</option>
          <option value="active">Active now</option>
          <option value="scheduled">Upcoming</option>
          <option value="ended">Ended</option>
        </select>
      </div>
      {rows.length ? (
        <ol className="ix-agenda-list">
          {rows.map((event) => (
            <li key={event.id}>
              <time dateTime={event.start_at} className="ix-calendar-date">
                <span>{new Date(event.start_at).toLocaleDateString(undefined, { month: "short" })}</span>
                <strong>{new Date(event.start_at).getDate()}</strong>
              </time>
              <div>
                <div className="ix-agenda-heading"><strong>{event.name}</strong><Badge value={event.state} /></div>
                <p><time dateTime={event.start_at}>{fmtDate(event.start_at)}</time> – <time dateTime={event.end_at}>{fmtDate(event.end_at)}</time></p>
                <small>{services.find((service) => service.id === event.critical_service)?.name || event.critical_service} · {measure(event.expected_devices)} devices · {event.expected_behavior} load · P{event.priority}</small>
              </div>
            </li>
          ))}
        </ol>
      ) : <Empty icon={CalendarDays}>{events.length ? "No events match this state." : "Schedule an event to see its local time and campus service here."}</Empty>}
    </Panel>
  );
}

export function Events({ data, mutate, busy }) {
  const [now] = useState(() => new Date());
  const [start, setStart] = useState(
    localInput(new Date(now.getTime() - 60000)),
  );
  const [end, setEnd] = useState(localInput(new Date(now.getTime() + 3600000)));
  const [message, setMessage] = useState("");
  async function submit(e) {
    e.preventDefault();
    const f = e.currentTarget,
      v = Object.fromEntries(new FormData(f));
    if (new Date(end) <= new Date(start)) {
      setMessage("End time must follow start time.");
      return;
    }
    setMessage("");
    const ok = await mutate(
      "events",
      "POST",
      {
        ...v,
        start_at: new Date(start).toISOString(),
        end_at: new Date(end).toISOString(),
        expected_devices: +v.expected_devices,
        priority: +v.priority,
      },
      "Event scheduled.",
    );
    if (ok) {
      f.elements.name.value = "";
      savedDraft(f);
    }
  }
  return (
    <div className="grid-2 form-layout ix-planner">
      <Panel title="Schedule an event" icon={CalendarDays}>
        <form className="fields" onSubmit={submit} data-protect-draft>
          <label>
            Event name
            <input
              name="name"
              required
              maxLength={100}
              placeholder="Online examination"
            />
          </label>
          <div className="form-pair">
            <label>
              Start · local time
              <input
                type="datetime-local"
                value={start}
                onChange={(e) => setStart(e.target.value)}
                required
              />
            </label>
            <label>
              End · local time
              <input
                type="datetime-local"
                value={end}
                onChange={(e) => { setEnd(e.target.value); setMessage(""); }}
                aria-invalid={message ? true : undefined}
                aria-describedby={message ? "event-time-error" : "event-zone"}
                required
              />
            </label>
          </div>
          <small className="ix-form-note" id="event-zone"><Clock3 size={14} /> {Intl.DateTimeFormat().resolvedOptions().timeZone} · Times use this device's timezone.</small>
          <div className="form-pair">
            <label>
              Expected devices
              <input
                name="expected_devices"
                type="number"
                min="1"
                max="100000"
                step="1"
                required
                defaultValue="150"
              />
            </label>
            <label>
              Expected load
              <select name="expected_behavior">
                <option value="elevated">Elevated traffic</option>
                <option value="normal">Normal traffic</option>
              </select>
            </label>
          </div>
          <div className="form-pair">
            <label>
              Critical service
              <select name="critical_service" defaultValue="exam">
                {data.services.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Event priority
              <select name="priority" defaultValue="1">
                {[1, 2, 3].map((p) => (
                  <option key={p} value={p}>
                    Priority {p}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {message && (
            <p role="alert" className="error" id="event-time-error">
              {message}
            </p>
          )}
          <button className="primary" disabled={busy}>
            <Plus size={16} />
            Schedule event
          </button>
        </form>
      </Panel>
      <EventAgenda events={data.events} services={data.services} />
    </div>
  );
}
export function Services({ data, mutate, busy }) {
  const snapshot = data.observations[0];
  const serviceIcons = { exam: GraduationCap, records: Database, internet: Globe2 };
  return (
    <Panel
      title="Service priorities"
      icon={Server}
      className="ix-service-directory"
      aside={<span className="small">Priority 1 is highest</span>}
    >
      <div className="service-grid">
        {[...data.services]
          .sort((a, b) => a.priority - b.priority)
          .map((s) => {
            const Icon = serviceIcons[s.id] || Server;
            const endpoint = data.devices.find((device) => device.id === s.endpoint);
            return (
            <article className="service-card ix-service" key={s.id} aria-labelledby={"service-name-" + s.id}>
              <div className="ix-service-status">
                <div className="service-icon"><Icon size={22} aria-hidden="true" /></div>
                <Badge value={s.status} />
              </div>
              <h3 id={"service-name-" + s.id}>{s.name}</h3>
              <div className="ix-dependency"><span>Endpoint</span><strong>{endpoint?.name || s.endpoint || "Unknown"}</strong></div>
              <small className="ix-service-source">{snapshot ? "Observed " + fmtDate(snapshot.timestamp) : "Awaiting a campus observation"}</small>
              <label>
                Service criticality
                <select
                  disabled={busy}
                  value={s.criticality || ""}
                  onChange={(e) =>
                    mutate(
                      "services/" + encodeURIComponent(s.id),
                      "PATCH",
                      { criticality: e.target.value },
                      "Service criticality saved.",
                    )
                  }
                >
                  {!s.criticality && (
                    <option value="" disabled>
                      Choose criticality
                    </option>
                  )}
                  {["critical", "high", "medium", "low"].map((level) => (
                    <option key={level} value={level}>
                      {titleCase(level)}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Recovery priority
                <select
                  disabled={busy}
                  value={s.priority}
                  onChange={(e) =>
                    mutate(
                      "services/" + encodeURIComponent(s.id),
                      "PATCH",
                      { priority: +e.target.value },
                      "Service priority saved.",
                    )
                  }
                >
                  {[1, 2, 3].map((p) => (
                    <option value={p} key={p}>
                      Priority {p}
                    </option>
                  ))}
                </select>
              </label>
            </article>
          );})}
      </div>
      <p className="ix-policy-note">Service status follows simulated reachability. Changes to criticality and recovery priority update the same service policy.</p>
    </Panel>
  );
}

const featureDescriptions = {
  flows_per_sec: "Completed flows per second. A scored 10-second window needs at least 10 flows.",
  failed_ratio: "Fraction of unsuccessful attempts, from 0 to 1.",
  unique_destinations: "Whole number of distinct destinations reached in this window.",
  mean_bytes_per_flow: "Average payload bytes per flow across both directions, zero or greater.",
};

export function Predictions({ data, mutate, busy }) {
  const [view, setView] = useState("forecast");
  const [explainId, setExplainId] = useState("");
  const [values, setValues] = useState({});
  const [inputObservation, setInputObservation] = useState(null);
  const [result, setResult] = useState(null);
  const report = useResource(view === "security" ? "reports" : null);
  const latest = data.observations[0];
  const history = data.observations.slice(0, 25);
  const explained =
    history.find((r) => String(r.id) === explainId) || history[0];
  async function submit(e) {
    e.preventDefault();
    const r = await mutate(
      "predict",
      "POST",
      {
        features: Object.fromEntries(
          features.map(([k]) => [k, Number(values[k])]),
        ),
      },
      "Flow inference completed.",
      false,
    );
    if (r) setResult({ ...r, inputObservation });
  }
  return (
    <>
      <div className="view-switch" aria-label="Prediction task">
        <button
          aria-pressed={view === "forecast"}
          onClick={() => setView("forecast")}
        >
          Fault forecasting
        </button>
        <button
          aria-pressed={view === "security"}
          onClick={() => setView("security")}
        >
          Flow classification
        </button>
      </div>
      {view === "forecast" ? (
        <ForecastLab data={data} mutate={mutate} busy={busy} />
      ) : (
        <>
          <div className="grid-2 ix-inference">
            <Panel
              title="Flow inference"
              icon={Cpu}
              aside={
                latest && (
                  <button
                    className="text-link"
                    onClick={() => {
                      setValues(latest.features);
                      setInputObservation(latest.id);
                      setResult(null);
                    }}
                  >
                    Use latest window
                  </button>
                )
              }
            >
              <form onSubmit={submit} className="fields" aria-busy={busy}>
                <p>Enter summaries for one 10-second campus-edge window.</p>
                <div className="form-pair">
                  {features.map(([k, n, min, max, step]) => (
                    <div className="ix-feature" key={k}>
                      <label htmlFor={"flow-" + k}>{n}</label>
                      <input
                        id={"flow-" + k}
                        aria-describedby={"help-" + k}
                        type="number"
                        disabled={busy}
                        required
                        min={min}
                        max={max}
                        step={step}
                        value={values[k] ?? ""}
                        onChange={(e) => {
                          setValues({ ...values, [k]: e.target.value });
                          setInputObservation(null);
                          setResult(null);
                        }}
                      />
                      <small id={"help-" + k}>{featureDescriptions[k]}</small>
                    </div>
                  ))}
                </div>
                <details className="ix-inline-details">
                  <summary>Training ranges</summary>
                  {report.data?.training_feature_ranges ? features.map(([key, name]) => {
                    const bounds = report.data.training_feature_ranges[key];
                    return <KeyValue key={key} name={name}>{Array.isArray(bounds) ? bounds.map((v) => measure(v, 3)).join(" – ") : "Unavailable"}</KeyValue>;
                  }) : <p>{report.error || "Loading the local model report…"}</p>}
                  <p>These are observed training ranges. The model returns its own reason when it cannot score a window.</p>
                </details>
                <button disabled={busy} className="primary">
                  <Cpu size={16} />
                  Run inference
                </button>
              </form>
            </Panel>
            <Panel title="Inference result" icon={ShieldCheck} className="ix-result-panel">
              {result ? (
                <div className="pad" aria-live="polite">
                  <Badge value={result.label} />
                  <h3 className="assessment-title">
                    {result.status === "scored"
                      ? rate(result.probability)
                      : "Unknown"}
                  </h3>
                  <p>
                    {result.status === "scored" ? "Suspicious class score" : ""}
                  </p>
                  <p>{result.reason}</p>
                  <KeyValue name="Feature source">{result.inputObservation ? "Saved observation #" + result.inputObservation : "Manual input"}</KeyValue>
                  {result.model_name && <KeyValue name="Model">{result.model_name} · v{result.model_version}</KeyValue>}
                  {result.training_source && <KeyValue name="Training source">{titleCase(result.training_source)}</KeyValue>}
                </div>
              ) : (
                <Empty icon={Cpu}>
                  Submit a window to inspect its classification.
                </Empty>
              )}
            </Panel>
          </div>
          {result?.security_explanation?.contributions?.length > 0 && (
            <Explanation title="Submitted window explanation" value={result.security_explanation} />
          )}
          {explained && (
            <>
              <div className="filters">
                <label>
                  Explain stored observation{" "}
                  <select
                    value={explained.id}
                    onChange={(e) => setExplainId(e.target.value)}
                  >
                    {history.map((r) => (
                      <option key={r.id} value={r.id}>
                        #{r.id} · {fmtDate(r.timestamp)} ·{" "}
                        {titleCase(r.prediction.label)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <Explanation
                title="Security model explanation"
                value={explained.security_explanation}
              />
            </>
          )}
          <Panel title="Stored predictions" icon={Database}>
            {history.length ? (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Observation</th>
                      <th>Recorded</th>
                      <th>ML label</th>
                      <th>Suspicious score</th>
                      <th>Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((r) => (
                      <tr key={r.id}>
                        <td>#{r.id}</td>
                        <td>{fmtDate(r.timestamp)}</td>
                        <td>
                          <Badge value={r.prediction.label} />
                        </td>
                        <td>{rate(r.prediction.probability)}</td>
                        <td>{r.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty>Run a scenario to store a prediction.</Empty>
            )}
          </Panel>
        </>
      )}
    </>
  );
}
function Review({ incident, mutate, busy, history }) {
  const [state, setState] = useState(incident.status);
  const [action, setAction] = useState(incident.action || "");
  const [result, setResult] = useState(incident.result || "");
  const [matches, setMatches] = useState(null);
  useEffect(() => {
    let active = true;
    api("incidents/" + incident.id + "/similar")
      .then((x) => {
        if (active) setMatches(x.cases);
      })
      .catch((e) => {
        if (active) setMatches({ error: e.message });
      });
    return () => {
      active = false;
    };
  }, [
    incident.id,
    incident.action,
    incident.result,
    incident.status,
    incident.observation_count,
    incident.last_seen,
  ]);
  return (
    <>
      <div className="grid-2 ix-case-workspace">
        <Panel title={"Review incident #" + incident.id} icon={Stethoscope}>
          <form
            className="fields ix-review-fields"
            data-protect-draft
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.currentTarget;
              const saved = await mutate(
                "incidents/" + incident.id + "/review",
                "POST",
                { status: state, action, result },
                "Review saved.",
              );
              if (saved) savedDraft(form);
            }}
          >
            <div className="record-meta">
              Observation #{incident.observation_id} ·{" "}
              {fmtDate(incident.timestamp)} · {incident.service_id}
            </div>
            <Badge value={incident.classification} />
            <KeyValue name="Correlated observations">
              {measure(incident.observation_count || 1)} ·{" "}
              {titleCase(incident.pattern || "isolated")}
            </KeyValue>
            <KeyValue name="Last seen">
              {fmtDate(incident.last_seen || incident.timestamp)}
            </KeyValue>
            {Number.isFinite(incident.priority_score) && (
              <KeyValue name="Operational priority">
                {titleCase(incident.priority_level)} ·{" "}
                {measure(incident.priority_score)}
              </KeyValue>
            )}
            <label>
              Resolution status
              <select value={state} onChange={(e) => setState(e.target.value)}>
                {["open", "investigating", "resolved"].map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </label>
            <label>
              Administrator action
              <textarea
                value={action}
                onChange={(e) => setAction(e.target.value)}
                placeholder="Record the check or action taken"
                required
                maxLength={1000}
              />
            </label>
            <label>
              Recovery result
              <textarea
                value={result}
                onChange={(e) => setResult(e.target.value)}
                placeholder="Record the observed outcome"
                required={state === "resolved"}
                maxLength={1000}
              />
            </label>
            <button className="primary" disabled={busy}>
              <Save size={16} />
              Save review
            </button>
          </form>
        </Panel>
        <Panel title="Similar historical cases" icon={History}>
          {matches === null ? (
            <Empty>Loading historical cases…</Empty>
          ) : matches.error ? (
            <p className="error">{matches.error}</p>
          ) : matches.length ? (
            <div className="rows">
              {matches.map((m) => (
                <div className="event-item" key={m.id}>
                  <div className="record-row">
                    <strong>Incident #{m.id}</strong>
                    <Badge value={m.status} />
                  </div>
                  <p>{m.reasons.join(" · ")}</p>
                  <p className="record-meta">
                    Similarity {measure(m.score, 2)} · Action{" "}
                    {m.action || "unrecorded"} · Result{" "}
                    {m.result || "unrecorded"}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <Empty>No similar earlier cases in this history.</Empty>
          )}
        </Panel>
      </div>
      <Panel title="Administrator action history" icon={Clock3} className="ix-audit-trail">
        {!history ? (
          <Empty>Loading action history…</Empty>
        ) : history.error ? (
          <p className="error">{history.error}</p>
        ) : history.actions.length ? (
          <ol className="ix-audit-list">
            {history.actions.map((h, i) => (
              <li key={h.id ?? i}>
                <div className="record-row">
                  <time dateTime={h.timestamp}>{fmtDate(h.timestamp)}</time>
                  <Badge value={h.status} />
                </div>
                <p>{h.action}</p>
                <small>{h.result || "Outcome pending"}</small>
              </li>
            ))}
          </ol>
        ) : (
          <Empty>No administrator decisions recorded for this incident.</Empty>
        )}
      </Panel>
      {history?.evidence?.length > 0 && (
        <Panel title="Correlated evidence" icon={Database}>
          <div className="rows">
            {history.evidence.map((e) => {
              const id = e.observation_id ?? e.id;
              const disposition = e.incident_disposition || e.classification;
              return (
                <div key={id} className="record-row">
                  <div>
                    <strong>Observation #{id}</strong>
                    <small>
                      {fmtDate(e.timestamp)} · {titleCase(disposition)}
                      {e.classification && e.classification !== disposition
                        ? " · Original assessment: " +
                          titleCase(e.classification)
                        : ""}
                    </small>
                  </div>
                  <a
                    className="text-link"
                    href={"#diagnosis?observation=" + id}
                  >
                    Inspect
                  </a>
                </div>
              );
            })}
          </div>
        </Panel>
      )}
      <Panel title="Recovery outcomes" icon={History}>
        <RecoveryHistory runs={history?.recoveries} />
      </Panel>
    </>
  );
}
function LinkedIncident({ caseNumber, mutate, busy, data }) {
  const number = Number(caseNumber);
  const valid = Number.isSafeInteger(number) && number > 0 && String(number) === caseNumber;
  const [revision, setRevision] = useState(0);
  const updated = data.incidents.find((row) => row.id === number);
  const version = JSON.stringify([revision, updated?.last_observation_id, updated?.status, updated?.action, updated?.result]);
  const resource = useResource(valid ? "incidents/" + number + "/history" : null, version);
  const [lastLoaded, setLastLoaded] = useState(null);
  useEffect(() => {
    if (resource.data) setLastLoaded(resource.data);
  }, [resource.data]);
  const record = resource.data || lastLoaded;
  async function save(...args) {
    const saved = await mutate(...args);
    if (saved) setRevision((value) => value + 1);
    return saved;
  }
  return (
    <>
      <div className="operations-strip">
        <a href="#incidents">All incidents</a>
        {record && <a href={"#diagnosis?observation=" + record.observation.id}>Inspect latest evidence</a>}
      </div>
      {valid ? (
        record ? <>
          {resource.error && <p role="alert" className="notice error">Could not refresh this case: {resource.error}</p>}
          <Review incident={record.incident} history={record} mutate={save} busy={busy} />
        </> : <LoadState resource={resource} />
      ) : <p role="alert" className="notice error">Invalid incident number.</p>}
    </>
  );
}
export function Incidents({ data, mutate, busy, caseNumber }) {
  const [query, setQuery] = useState(""),
    [state, setState] = useState(""),
    [severity, setSeverity] = useState("");
  const levels = [...new Set(data.incidents.map((item) => item.severity).filter(Boolean))].sort();
  const rows = filterIncidents(data.incidents, query, state).filter((item) => !severity || item.severity === severity);
  const filtering = Boolean(query || state || severity);
  if (caseNumber !== null)
    return <LinkedIncident key={caseNumber} caseNumber={caseNumber} data={data} mutate={mutate} busy={busy} />;
  return (
    <>
      <Panel
        title="Incident timeline"
        icon={History}
        className="ix-queue"
        aside={<span className="small" aria-live="polite">{rows.length} of {data.incidents.length} loaded cases</span>}
      >
      <div className="filters ix-queue-filters">
        <label className="search">
          <Search size={16} />
          <input
            aria-label="Search incidents"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search incidents"
          />
        </label>
        <select
          aria-label="Filter incident status"
          value={state}
          onChange={(e) => setState(e.target.value)}
        >
          <option value="">All statuses</option>
          {["open", "investigating", "resolved"].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <select aria-label="Filter incident severity" value={severity} onChange={(e) => setSeverity(e.target.value)}>
          <option value="">All severities</option>
          {levels.map((item) => <option key={item} value={item}>{titleCase(item)}</option>)}
        </select>
        {filtering && <button className="text-link" type="button" onClick={() => { setQuery(""); setState(""); setSeverity(""); }}>Clear filters</button>}
      </div>
        {rows.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Case</th>
                  <th>Recorded</th>
                  <th>Classification</th>
                  <th>Severity</th>
                  <th>Operational priority</th>
                  <th>Evidence</th>
                  <th>Review status</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((i) => (
                  <tr key={i.id}>
                    <td>#{i.id}</td>
                    <td>{fmtDate(i.timestamp)}</td>
                    <td>{titleCase(i.classification)}</td>
                    <td>
                      <Badge value={i.severity} />
                    </td>
                    <td>
                      {Number.isFinite(i.priority_score)
                        ? titleCase(i.priority_level) +
                          " · " +
                          measure(i.priority_score)
                        : "—"}
                    </td>
                    <td>
                      {i.observation_count || 1} ·{" "}
                      {titleCase(i.pattern || "isolated")}
                    </td>
                    <td>
                      <Badge value={i.status} />
                    </td>
                    <td>
                      <a className="text-link" href={"#incidents?case=" + i.id} aria-label={"Review incident #" + i.id}>Review <ArrowUpRight size={14} /></a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty icon={History}>{filtering ? "No incidents match these filters." : <>No incidents recorded. <a href="#overview">Run a campus scenario</a> to collect evidence.</>}</Empty>
        )}
        {data.incident_total > data.incidents.length && <p className="ix-policy-note">Showing the latest {data.incidents.length} of {data.incident_total} saved cases.</p>}
      </Panel>
    </>
  );
}
