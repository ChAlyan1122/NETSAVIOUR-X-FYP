import React, { useEffect, useState } from "react";
import {
  BarChart3,
  Download,
  FlaskConical,
  GitBranch,
  Layers3,
  LogOut,
  Microscope,
  Route,
  Settings2,
  ShieldCheck,
} from "lucide-react";
import { api, fmtDate, measure, rate, scenarios, titleCase } from "./data.js";
import { Badge, Empty, KeyValue, Panel, Stat } from "./visuals.jsx";
import { useObservation } from "./use-observation.js";
import { RecoveryControl } from "./recovery-view.jsx";
import { AdvancedReports } from "./advanced-reports.jsx";
import { EditionStudies } from "./edition-report.jsx";
import { downloadEvidence } from "./edition-tools.jsx";
import { RecoveryApproval } from "./recovery-approval.jsx";

export function Twin({ data, mutate, busy }) {
  const {
    id: record,
    setId: setRecord,
    rows,
    message,
  } = useObservation(data.observations);
  const [test, setTest] = useState(null);
  const reference = record
    ? rows.find((r) => String(r.id) === record)
    : rows[0];
  const selected = data.experiments?.find((x) => x.id === test?.id) || test;
  async function preview(e) {
    e.preventDefault();
    const r = await mutate(
      "twin/preview",
      "POST",
      { observation_id: reference.id, action: "backup_path" },
      "Preview saved.",
    );
    if (r) setTest(r);
  }
  async function approve() {
    const r = await mutate(
      "twin/" + selected.id + "/approve",
      "POST",
      {},
      "Virtual recovery approved.",
    );
    if (r) setTest(r);
  }
  return (
    <>
      <div className="filters">
        <label>
          Starting observation{" "}
          <select
            disabled={!rows.length}
            value={reference?.id || ""}
            onChange={(e) => {
              setRecord(e.target.value);
              setTest(null);
            }}
          >
            {!reference && (
              <option value="">{message || "No observations"}</option>
            )}
            {rows.map((r) => (
              <option key={r.id} value={r.id}>
                #{r.id} · {scenarios[r.scenario] || titleCase(r.scenario)} ·{" "}
                {fmtDate(r.timestamp)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <RecoveryControl
        key={reference?.id}
        data={data}
        reference={reference}
        mutate={mutate}
        busy={busy}
      />
      {reference && <a className="text-link" href={"#assurance?observation="+reference.id}>Challenge recovery for observation #{reference.id}</a>}
      <div className="grid-2">
        <Panel title="Recovery experiment" icon={GitBranch}>
          <form className="fields" onSubmit={preview}>
            <p>
              Test the backup path against a stored observation. Approval
              records the change inside that experiment.
            </p>
            <label>
              Recovery action
              <select aria-label="Recovery action">
                <option>Activate simulated backup path</option>
              </select>
            </label>
            <button disabled={!reference || busy} className="primary">
              <FlaskConical size={16} />
              Preview recovery
            </button>
          </form>
        </Panel>
        <Panel
          title="Simulation result"
          icon={Route}
          aside={selected && <Badge value={selected.status} />}
        >
          {selected ? (
            <div className="pad">
              <p>{selected.reason}</p>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Service</th>
                      <th>Before</th>
                      <th>Projected</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(selected.before).map(([id, value]) => (
                      <tr key={id}>
                        <td>
                          {data.services.find((s) => s.id === id)?.name || id}
                        </td>
                        <td>
                          <Badge value={value} />
                        </td>
                        <td>
                          <Badge value={selected.after[id]} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="spaced">
                <RecoveryApproval
                  key={selected.id}
                  label={selected.status === "approved" ? "Approved" : "Approve virtual recovery"}
                  record={"Experiment #" + selected.id + " · observation #" + selected.observation_id}
                  action="Activate simulated backup path"
                  disabled={
                    busy || !selected.feasible || selected.status === "approved"
                  }
                  onConfirm={approve}
                />
              </div>
            </div>
          ) : (
            <Empty icon={FlaskConical}>
              Preview a recovery to compare service states.
            </Empty>
          )}
        </Panel>
      </div>
      <Panel title="Experiment history" icon={Layers3}>
        {data.experiments?.length ? (
          <div className="rows">
            {data.experiments.map((x) => (
              <div className="record-row" key={x.id}>
                <div>
                  <strong>Experiment #{x.id}</strong>
                  <small>{x.reason}</small>
                </div>
                <Badge value={x.status} />
                <button className="text-link" onClick={() => setTest(x)}>
                  Inspect
                </button>
              </div>
            ))}
          </div>
        ) : (
          <Empty>Saved previews and approvals appear here.</Empty>
        )}
      </Panel>
    </>
  );
}
export function Reports() {
  const [report, setReport] = useState(null),
    [error, setError] = useState(""),
    [retry, setRetry] = useState(0);
  const [selectedMetric, setMetric] = useState("f1");
  useEffect(() => {
    let active = true;
    setError("");
    setReport(null);
    api("reports")
      .then((r) => {
        if (!active) return;
        if (!r?.models?.length) {
          setError(
            "No evaluation report is available. Run the offline evaluation from the project guide.",
          );
          return;
        }
        setReport(r);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [retry]);
  if (error)
    return (
      <Panel title="Research reports" icon={BarChart3}>
        <div className="pad">
          <p role="alert">{error}</p>
          <button className="secondary" onClick={() => setRetry((x) => x + 1)}>
            Reload report
          </button>
        </div>
      </Panel>
    );
  if (!report)
    return (
      <Panel title="Research reports" icon={BarChart3}>
        <Empty>Loading saved evaluation…</Empty>
      </Panel>
    );
  const metrics = [
    ["accuracy", "Security accuracy"],
    ["precision", "Precision"],
    ["recall", "Recall"],
    ["f1", "F1"],
    ["false_positive_rate", "Security false positive rate"],
    ["unnecessary_alert_rate", "Unnecessary alert rate"],
    ["unplanned_load_identification_rate", "Unplanned load identified"],
    ["incident_accuracy", "Incident accuracy"],
  ];
  const interval = report.paired_context_interval;
  const metricHelp = {
    accuracy: "Correct security classifications divided by all evaluated windows.",
    precision: "True positives divided by all windows classified as suspicious.",
    recall: "Detected positives divided by all labeled positive windows.",
    f1: "Harmonic mean of security precision and recall.",
    false_positive_rate: "Ordinary windows flagged as suspicious divided by all ordinary windows.",
    unnecessary_alert_rate: "Unnecessary escalations divided by quiet windows in the evaluation.",
    unplanned_load_identification_rate: "Correct unplanned-load classifications divided by labeled unplanned-load windows.",
    incident_accuracy: "Correct incident categories divided by all evaluated windows.",
  };
  const b = report.models.find((model) => model.name === "B");
  const c = report.models.find((model) => model.name === "C");
  return (
    <>
      <div className="stats report-stats">
        <Stat
          icon={FlaskConical}
          name="Test groups"
          value={measure(report.test_groups)}
          detail="Held out from training"
        />
        <Stat
          icon={Layers3}
          name="Test windows"
          value={measure(report.test_windows)}
          detail={titleCase(report.source) + " records"}
        />
        <Stat
          icon={Microscope}
          name="Compared approaches"
          value={report.models.length}
          detail="On the same held-out records"
        />
      </div>
      <Panel title="Baseline comparison" icon={BarChart3}
        aside={<button className="text-link" onClick={() => downloadEvidence("netsaviour-held-out-evaluation", report)}>
          <Download size={15} aria-hidden="true" /> Export evaluation
        </button>}>
        <div className="pad">
          <div className="metric-comparator">
            <div className="compare-controls">
              <div><h3>Held-out model comparison</h3><p>{report.model_name} · {titleCase(report.source)} data</p></div>
              <label>Comparison metric
                <select value={selectedMetric} onChange={(e) => setMetric(e.target.value)}>
                  {metrics.map(([key, name]) => <option key={key} value={key}>{name}</option>)}
                </select>
              </label>
            </div>
            <ul className="metric-series" aria-label="Comparison across the same held-out windows">
              {report.models.map((model) => (
                <li key={model.name} data-series={model.name}>
                  <span>Model {model.name}</span>
                  {Number.isFinite(model[selectedMetric]) ?
                    <progress max={1} value={model[selectedMetric]} aria-label={"Model " + model.name + " " + selectedMetric} /> :
                    <span className="metric-missing">Unavailable</span>}
                  <b>{rate(model[selectedMetric])}</b>
                </li>
              ))}
            </ul>
            <p className="metric-definition">{metricHelp[selectedMetric]}</p>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Metric</th>
                  {report.models.map((m) => (
                    <th key={m.name}>Model {m.name}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {metrics.map(([k, n]) => (
                  <tr key={k}>
                    <td>{n}</td>
                    {report.models.map((m) => (
                      <td className="mono" key={m.name}>
                        {rate(m[k])}
                      </td>
                    ))}
                  </tr>
                ))}
                <tr>
                  <td>Unnecessary alerts / quiet windows</td>
                  {report.models.map((m) => (
                    <td className="mono" key={m.name}>
                      {measure(m.unnecessary_alerts)} /{" "}
                      {measure(m.quiet_windows)}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td>Unplanned load windows tested</td>
                  {report.models.map((m) => (
                    <td className="mono" key={m.name}>
                      {measure(m.unplanned_windows)}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td>Median inference time</td>
                  {report.models.map((m) => (
                    <td className="mono" key={m.name}>
                      {measure(m.median_inference_ms, 3)} ms
                    </td>
                  ))}
                </tr>
                <tr>
                  <td>Median alert detection time</td>
                  {report.models.map((m) => (
                    <td className="mono" key={m.name}>
                      {m.median_detection_seconds == null
                        ? "—"
                        : measure(m.median_detection_seconds, 2) + " s"}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td>Detected / positive episodes</td>
                  {report.models.map((m) => (
                    <td className="mono" key={m.name}>
                      {measure(m.detected_episodes)} /{" "}
                      {measure(m.positive_episodes)}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
          {interval &&
            Number.isFinite(interval.lower_95) &&
            Number.isFinite(interval.upper_95) &&
            b &&
            c && (
              <div className="inset spaced">
                <h4>Effect of adding event context</h4>
                <p>
                  Model C minus model B changed the unnecessary alert rate by{" "}
                  {measure(
                    100 * (c.unnecessary_alert_rate - b.unnecessary_alert_rate),
                    1,
                  )}{" "}
                  percentage points. The paired 95% bootstrap interval runs from{" "}
                  {measure(100 * interval.lower_95, 1)} to{" "}
                  {measure(100 * interval.upper_95, 1)} percentage points across{" "}
                  {measure(interval.resamples)} resamples by{" "}
                  {interval.sampling_unit}.
                </p>
                <p>
                  Across {measure(b.unplanned_windows)} simulated unplanned load
                  windows, B identified{" "}
                  {rate(b.unplanned_load_identification_rate)} and C identified{" "}
                  {rate(c.unplanned_load_identification_rate)}.
                </p>
              </div>
            )}
        </div>
      </Panel>
      <div className="report-cards">
        {report.models.map((m) => (
          <Panel key={m.name} title={"Model " + m.name}>
            <div className="pad">
              <p>{m.description}</p>
              <h4>Security confusion matrix</h4>
              <div className="matrix">
                {[
                  "True negative",
                  "False positive",
                  "False negative",
                  "True positive",
                ].map((n, i) => (
                  <div key={n}>
                    <small>{n}</small>
                    <b>{measure(m.confusion_matrix?.[i >> 1]?.[i % 2])}</b>
                  </div>
                ))}
              </div>
            </div>
          </Panel>
        ))}
      </div>
      <Panel title="Scenario outcomes" icon={FlaskConical}>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Held-out scenario</th>
                <th>Windows</th>
                <th>Critical service availability</th>
                {report.models.map((m) => (
                  <th key={m.name}>Incident accuracy {m.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.scenarios.map((s) => (
                <tr key={s.scenario}>
                  <td>
                    {s.scenario} · {s.name}
                  </td>
                  <td>{s.count}</td>
                  <td>{rate(s.critical_service_availability)}</td>
                  {report.models.map((m) => (
                    <td key={m.name}>{rate(s.by_model[m.name])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <AdvancedReports />
      <EditionStudies />
      <Panel title="Experimental limits" icon={Microscope}>
        <ul className="report-notes">
          {report.limitations.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      </Panel>
    </>
  );
}
export function Settings({ auto, setAuto, logout, busy }) {
  return (
    <div className="grid-2 ix-settings">
      <Panel title="Display preferences" icon={Settings2} aside={<span className="ix-setting-state">This browser</span>}>
        <div className="pad">
          <label className="toggle">
            <span>
              <strong>Refresh observations</strong>
              <small>Reload saved observations from the local database every 15 seconds.</small>
            </span>
            <input
              type="checkbox"
              role="switch"
              aria-label="Refresh observations"
              aria-describedby="settings-refresh-help"
              checked={auto}
              onChange={(e) => setAuto(e.target.checked)}
            />
          </label>
          <p className="ix-settings-note" id="settings-refresh-help">This browser remembers your refresh preference. Generating a new observation requires running a scenario or collecting a lab window.</p>
          <KeyValue name="Display timezone">
            {Intl.DateTimeFormat().resolvedOptions().timeZone}
          </KeyValue>
          <KeyValue name="Telemetry source">Campus simulator</KeyValue>
          <KeyValue name="Storage">Local SQLite database</KeyValue>
        </div>
      </Panel>
      <Panel title="Administrator session" icon={ShieldCheck} aside={<Badge value="active">Signed in</Badge>}>
        <div className="pad">
          <KeyValue name="Account role">Administrator</KeyValue>
          <KeyValue name="Session location">This local console</KeyValue>
          <p className="ix-settings-note">Sign out to end access from this browser. Saved incidents and reviews stay in the local database.</p>
          <button disabled={busy} className="secondary" onClick={logout}>
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </Panel>
    </div>
  );
}
