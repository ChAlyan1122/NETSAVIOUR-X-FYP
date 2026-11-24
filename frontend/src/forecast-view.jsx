import React, { useEffect, useState } from "react";
import {
  Activity,
  CalendarClock,
  ChartNoAxesCombined,
  Cpu,
  FlaskConical,
  GitBranch,
  ListOrdered,
  Play,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, fmtDate, measure, rate, titleCase } from "./data.js";
import { Badge, Empty, KeyValue, Panel } from "./visuals.jsx";
import {
  forecastSeries,
  labProfiles,
  rankedContributions,
} from "./advanced-data.js";

function nextCheck(forecast) {
  if (!forecast) return "Collect the next ordered telemetry window.";
  return forecast.recommended_check || forecast.reason;
}

export function Explanation({ value, title = "Feature contributions" }) {
  const rows = rankedContributions(value);
  const peak = Math.max(
    0.001,
    ...rows.map((row) => Math.abs(row.contribution)),
  );
  return (
    <Panel title={title} icon={Cpu}>
      {!rows.length ? (
        <Empty>
          {value?.reason ||
            "An explanation is available for a scored observation."}
        </Empty>
      ) : (
        <div className="pad">
          <p>
            Each bar shows one feature’s signed effect on the model’s log-odds
            score. Positive values increase predicted risk.
          </p>
          <div className="contribution-legend">
            <span>Lower risk</span>
            <span>Higher risk</span>
          </div>
          <ul className="contribution-list">
            {rows.map((row) => (
              <li key={row.feature}>
                <div className="contribution-caption">
                  <span>
                    {titleCase(row.feature)}{" "}
                    <small>
                      · {measure(row.value, 3)} {row.unit}
                    </small>
                  </span>
                  <strong className="mono">
                    {row.contribution >= 0 ? "+" : ""}
                    {measure(row.contribution, 3)}
                  </strong>
                </div>
                <div className="contribution-axis" aria-hidden="true">
                  <i
                    className={row.contribution < 0 ? "down" : "up"}
                    style={{
                      width: (50 * Math.abs(row.contribution)) / peak + "%",
                    }}
                  />
                </div>
              </li>
            ))}
          </ul>
          <KeyValue name="Reference log-odds">
            {measure(value.baseline_log_odds, 3)}
          </KeyValue>
          {value.model_version && (
            <KeyValue name="Model">{value.model_version}</KeyValue>
          )}
          {value.method && <p className="small">{titleCase(value.method)}</p>}
        </div>
      )}
    </Panel>
  );
}

function RiskTrend({ series, horizon }) {
  return (
    <Panel
      title="Failure risk over virtual time"
      icon={ChartNoAxesCombined}
      aside={<span className="small">{horizon} s horizon</span>}
    >
      {series.some((row) => row.probability != null) ? (
        <div className="pad">
          <div className="risk-trend">
            <ResponsiveContainer width="100%" height={170} minWidth={0}>
              <LineChart
                data={series}
                margin={{ left: -7, top: 9, right: 12, bottom: 4 }}
              >
                <CartesianGrid
                  stroke="#30403c"
                  strokeDasharray="3 5"
                  vertical={false}
                />
                <XAxis
                  dataKey="seconds"
                  unit="s"
                  stroke="var(--muted)"
                  tick={{ fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 1]}
                  ticks={[0, 0.5, 1]}
                  tickFormatter={(x) => Math.round(x * 100) + "%"}
                  stroke="var(--muted)"
                  tick={{ fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  labelFormatter={(x) => x + " s virtual time"}
                  formatter={(x) => [rate(x), "Failure probability"]}
                  contentStyle={{
                    background: "var(--panel, #162238)",
                    border: "1px solid var(--border)",
                    color: "var(--text)",
                  }}
                />
                <Line
                  type="linear"
                  dataKey="probability"
                  stroke="#8aafff"
                  strokeWidth={2}
                  dot={{ r: 2 }}
                  isAnimationActive={false}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <small>
            One step is ten simulated seconds. Missing scores leave gaps.
          </small>
        </div>
      ) : (
        <Empty>
          Advance the lab until sufficient history is available for a forecast.
        </Empty>
      )}
    </Panel>
  );
}

export function ForecastLab({ data, mutate, busy }) {
  const [profile, setProfile] = useState("link_failure");
  const [seed, setSeed] = useState("42");
  const [horizon, setHorizon] = useState("30");
  const [steps, setSteps] = useState("1");
  const [runId, setRunId] = useState("");
  const [readingId, setReadingId] = useState("");
  const [archived, setArchived] = useState(null);
  const runs = data.lab_runs || [];
  const run = runs.find((r) => String(r.id) === runId) || runs[0];
  const recent = data.observations.filter((r) => r.lab_run_id === run?.id);
  const archivedRunId = run && recent.length < run.step ? run.id : null;
  const runStep = run?.step;
  useEffect(() => {
    if (archivedRunId == null) return;
    let active = true;
    api("lab/runs/" + archivedRunId + "/observations")
      .then((result) => {
        if (active)
          setArchived({ id: archivedRunId, rows: result.observations });
      })
      .catch((error) => {
        if (active) setArchived({ id: archivedRunId, error: error.message });
      });
    return () => {
      active = false;
    };
  }, [archivedRunId, runStep]);
  const stored =
    archivedRunId != null && archived?.id === archivedRunId ? archived : null;
  const rows = stored?.rows
    ? [...new Map([...stored.rows, ...recent].map((r) => [r.id, r])).values()]
    : recent;
  const series = forecastSeries(rows, run?.id);
  const observation =
    rows.find((r) => String(r.id) === readingId) ||
    (series.length ? rows.find((r) => r.id === series.at(-1).id) : null);
  const forecast = observation?.fault_forecast;
  const remaining = run ? Math.max(0, run.total_steps - run.step) : 0;
  async function create(e) {
    e.preventDefault();
    setReadingId("");
    const result = await mutate(
      "lab/runs",
      "POST",
      { profile, seed: Number(seed), horizon_seconds: Number(horizon) },
      "Virtual timeline created.",
    );
    if (result) setRunId(String((result.run || result).id));
  }
  async function advance() {
    setReadingId("");
    await mutate(
      "lab/runs/" + run.id + "/advance",
      "POST",
      { steps: Math.min(Number(steps), remaining), expected_step: run.step },
      "Lab telemetry collected.",
    );
  }
  return (
    <>
      <div className="grid-2">
        <Panel title="Predictive fault lab" icon={FlaskConical}>
          <form className="fields" onSubmit={create}>
            <p>
              Start a repeatable timeline for the Examination Portal. The
              simulator advances when you collect windows.
            </p>
            <label>
              Lab profile
              <select
                value={profile}
                onChange={(e) => setProfile(e.target.value)}
              >
                {Object.entries(labProfiles).map(([id, n]) => (
                  <option key={id} value={id}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
            <div className="form-pair">
              <label>
                Random seed
                <input
                  type="number"
                  min="0"
                  max="2147483647"
                  step="1"
                  value={seed}
                  onChange={(e) => setSeed(e.target.value)}
                  required
                />
              </label>
              <label>
                Prediction horizon
                <select
                  value={horizon}
                  onChange={(e) => setHorizon(e.target.value)}
                >
                  <option value="30">30 seconds</option>
                  <option value="60">60 seconds</option>
                </select>
              </label>
            </div>
            <button className="primary" disabled={busy}>
              <Play size={16} />
              Start lab run
            </button>
          </form>
        </Panel>
        <Panel title="Collect telemetry" icon={CalendarClock}>
          {run ? (
            <div className="fields">
              <label>
                Lab run
                <select
                  disabled={busy}
                  value={run.id}
                  onChange={(e) => {
                    setRunId(e.target.value);
                    setReadingId("");
                  }}
                >
                  {runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      #{r.id} · {labProfiles[r.profile] || titleCase(r.profile)}{" "}
                      · seed {r.seed}
                    </option>
                  ))}
                </select>
              </label>
              <KeyValue name="Progress">
                Step {run.step} of {run.total_steps}
              </KeyValue>
              <progress className="ix-forecast-progress" aria-label="Collected windows" value={run.step} max={run.total_steps} />
              <KeyValue name="Forecast horizon">
                {run.horizon_seconds} simulated seconds
              </KeyValue>
              <label>
                Windows to collect
                <select
                  disabled={!remaining || busy}
                  value={steps}
                  onChange={(e) => setSteps(e.target.value)}
                >
                  {[1, 3, 6, 12, 24].map((n) => (
                    <option key={n} value={n}>
                      {n} {n === 1 ? "window" : "windows"} · {n * 10} s
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="primary"
                onClick={advance}
                disabled={!remaining || busy}
              >
                <Activity size={16} />
                {remaining ? "Collect telemetry" : "Timeline complete"}
              </button>
            </div>
          ) : (
            <Empty>Start a lab run to collect ordered observations.</Empty>
          )}
        </Panel>
      </div>
      {run && (
        <>
          {archivedRunId != null && !stored?.rows && (
            <p className="notice" role="status">
              {stored?.error
                ? "Full timeline unavailable. " + stored.error
                : "Loading stored windows for this run…"}
            </p>
          )}
          <RiskTrend series={series} horizon={run.horizon_seconds} />
          {observation && (
            <>
              <div className="filters">
                <label>
                  Forecast window{" "}
                  <select
                    disabled={busy}
                    value={observation.id}
                    onChange={(e) => setReadingId(e.target.value)}
                  >
                    {series
                      .slice()
                      .reverse()
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          Step {r.step} · {r.seconds} s · observation #{r.id}
                        </option>
                      ))}
                  </select>
                </label>
              </div>
              <div className="grid-2">
                <Panel
                  title="Service failure forecast"
                  icon={Activity}
                  aside={<Badge value={forecast?.risk_level || "unknown"} />}
                >
                  <div className="pad">
                    <div className="record-meta">
                      {observation.service_id} ·{" "}
                      {fmtDate(observation.timestamp)} · #{observation.id}
                    </div>
                    <h3 className="risk-value">
                      {forecast?.status === "scored"
                        ? rate(forecast.probability)
                        : titleCase(forecast?.status || "unknown")}
                    </h3>
                    <p>
                      {forecast?.reason ||
                        "A sequence of simulated readings is required."}
                    </p>
                    <KeyValue name="Window latency">
                      {measure(observation.latency_ms, 1)} ms
                    </KeyValue>
                    <KeyValue name="Window loss">
                      {measure(observation.packet_loss_pct, 1)}%
                    </KeyValue>
                    <KeyValue name="Model">
                      {forecast?.model_version || "Unavailable"}
                    </KeyValue>
                    {forecast?.status === "scored" && (
                      <KeyValue name="High-risk warning threshold">
                        {rate(forecast.warning_threshold)}
                      </KeyValue>
                    )}
                    {typeof forecast?.uncertainty === "string" && (
                      <p className="small">{forecast.uncertainty}</p>
                    )}
                    <p className="spaced">{nextCheck(forecast)}</p>
                    <a
                      className="text-link"
                      href={"#diagnosis?observation=" + observation.id}
                    >
                      Inspect diagnostic evidence
                    </a>
                  </div>
                </Panel>
                <Explanation title="Fault model explanation" value={forecast} />
              </div>
            </>
          )}
        </>
      )}
    </>
  );
}

export function Diagnosis({ observation }) {
  const diagnosis = observation?.diagnosis;
  if (!diagnosis)
    return (
      <Panel title="Root-cause ranking" icon={ListOrdered}>
        <Empty>This observation has no saved ranked diagnosis.</Empty>
      </Panel>
    );
  return (
    <Panel
      title="Root-cause ranking"
      icon={ListOrdered}
      className="ix-diagnosis"
      aside={<Badge value={diagnosis.priority?.level || "unknown"} />}
    >
      <div className="pad">
        <p>
          Ranked hypotheses use simulated component and service evidence. The
          model explanation describes how a score was calculated.
        </p>
        <KeyValue name="Affected devices">
          {diagnosis.affected_devices == null ? "Unknown" : diagnosis.affected_devices.join(", ") || "None observed"}
        </KeyValue>
        <KeyValue name="Affected services">
          {diagnosis.affected_services == null ? "Unknown" : diagnosis.affected_services.join(", ") || "None observed"}
        </KeyValue>
        <KeyValue name="Incident">
          {observation.incident_id
            ? "#" + observation.incident_id
            : "No incident"}
        </KeyValue>
        <KeyValue name="Operational priority">
          {titleCase(diagnosis.priority?.level)} ·{" "}
          {measure(diagnosis.priority?.score)}
        </KeyValue>
        {!!diagnosis.priority?.factors?.length && (
          <ul className="evidence-list">
            {diagnosis.priority.factors.map((x, i) => (
              <li key={i}>{x}</li>
            ))}
          </ul>
        )}
        <ol className="cause-list">
          {(diagnosis.causes || []).map((row, i) => (
            <li key={i}>
              <div className="record-row">
                <div className="ix-cause-title"><span className="ix-cause-rank">Rank {i + 1}</span><strong>{row.cause}</strong></div>
                <span className="mono">Score {measure(row.score, 2)}</span>
              </div>
              <small>{titleCase(row.component)}</small>
              {!!row.evidence?.length && <details open={i === 0}>
                <summary>Supporting evidence ({row.evidence.length})</summary>
                <ul className="evidence-list">
                  {row.evidence.map((x, j) => <li key={j}>{x}</li>)}
                </ul>
              </details>}
              {row.check && <p className="ix-check"><b>Suggested check</b> · {row.check}</p>}
              {!!row.actions?.length && (
                <small>
                  Recovery options · {row.actions.map(titleCase).join(", ")}
                </small>
              )}
            </li>
          ))}
        </ol>
        {!diagnosis.causes?.length && (
          <p>
            Available observations do not identify a component to investigate.
          </p>
        )}
        <a className="text-link" href={"#twin?observation=" + observation.id}>
          <GitBranch size={14} /> Compare recovery strategies
        </a>
      </div>
    </Panel>
  );
}
