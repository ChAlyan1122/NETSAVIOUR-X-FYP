import React, { useEffect, useState } from "react";
import { BarChart3, FlaskConical } from "lucide-react";
import { api, measure, rate, titleCase } from "./data.js";
import { Empty, Panel } from "./visuals.jsx";

export function AdvancedReports() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let current = true;
    api("reports/advanced")
      .then((result) => {
        if (current) {
          setData(result);
          setError("");
        }
      })
      .catch((e) => {
        if (current) setError(e.message);
      });
    return () => {
      current = false;
    };
  }, [retry]);
  if (error)
    return (
      <Panel title="Advanced research reports" icon={BarChart3}>
        <div className="pad">
          <p role="alert">{error}</p>
          <button className="secondary" onClick={() => setRetry((n) => n + 1)}>
            Reload studies
          </button>
        </div>
      </Panel>
    );
  if (!data)
    return (
      <Panel title="Advanced research reports" icon={BarChart3}>
        <Empty>Loading saved studies…</Empty>
      </Panel>
    );
  const forecast = data.forecast;
  const recovery = data.recovery;
  return (
    <>
      <Panel title="Fault forecast validation" icon={BarChart3}>
        {forecast?.horizons?.length ? (
          <>
            <div className="pad">
              <p>{forecast.target}</p>
              <small>
                {forecast.total_runs} synthetic runs · {forecast.window_seconds}{" "}
                s windows · {forecast.history_windows} history windows
              </small>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Horizon</th>
                    <th>Model</th>
                    <th>Test windows</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1</th>
                    <th>False-positive rate</th>
                    <th>Average precision</th>
                    <th>Brier</th>
                    <th>Warned outages</th>
                    <th>Median lead</th>
                  </tr>
                </thead>
                <tbody>
                  {forecast.horizons.map((h) => (
                    <tr key={h.horizon_seconds}>
                      <td>{h.horizon_seconds} s</td>
                      <td>{h.model_name}</td>
                      <td>{measure(h.test.windows)}</td>
                      <td>{rate(h.test.precision)}</td>
                      <td>{rate(h.test.recall)}</td>
                      <td>{rate(h.test.f1)}</td>
                      <td>{rate(h.test.false_positive_rate)}</td>
                      <td>{measure(h.test.average_precision, 3)}</td>
                      <td>{measure(h.test.brier_score, 4)}</td>
                      <td>
                        {h.test.warned_episodes} / {h.test.failure_episodes}
                      </td>
                      <td>{measure(h.test.median_lead_seconds)} s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pad">
              <small>
                Average precision summarizes the precision–recall curve. Lead
                time uses only outages warned in advance.
              </small>
              <ul className="report-notes">
                {forecast.limitations?.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </div>
          </>
        ) : (
          <Empty>{forecast?.reason || "Forecast study unavailable."}</Empty>
        )}
      </Panel>
      <Panel title="Recovery and diagnosis study" icon={FlaskConical}>
        {recovery?.models?.length ? (
          <>
            <div className="pad">
              <p>
                {recovery.windows} held-out simulated windows from{" "}
                {recovery.days} campus days. Baseline path availability was{" "}
                {rate(recovery.baseline_path_availability)}.
              </p>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Policy</th>
                    <th>Impaired windows restored</th>
                    <th>Critical availability</th>
                    <th>Weighted availability</th>
                    <th>Paths lost</th>
                    <th>Action cost units</th>
                  </tr>
                </thead>
                <tbody>
                  {recovery.models.map((m) => (
                    <tr key={m.name}>
                      <td>{titleCase(m.name)}</td>
                      <td>
                        {m.resolved_windows} / {m.impaired_windows}
                      </td>
                      <td>{rate(m.critical_availability)}</td>
                      <td>{rate(m.weighted_availability)}</td>
                      <td>{m.lost_paths}</td>
                      <td>{m.action_cost_units}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pad">
              <h3>Top-ranked component matches</h3>
              <p>
                {Object.entries(recovery.root_cause_top1 || {})
                  .map(
                    ([k, v]) =>
                      titleCase(k) + " " + v.correct + "/" + v.windows,
                  )
                  .join(" · ")}
              </p>
              <ul className="report-notes">
                {recovery.protocol?.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </div>
          </>
        ) : (
          <Empty>{recovery?.reason || "Recovery study unavailable."}</Empty>
        )}
      </Panel>
    </>
  );
}
