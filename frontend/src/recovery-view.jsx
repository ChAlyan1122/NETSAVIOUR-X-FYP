import React, { useEffect, useState } from "react";
import {
  ChevronRight,
  FlaskConical,
  GitBranch,
  History,
  Play,
  Undo2,
} from "lucide-react";
import { api, fmtDate, measure, rate, titleCase } from "./data.js";
import { Badge, Empty, KeyValue, Panel, Topology } from "./visuals.jsx";
import { RecoveryApproval } from "./recovery-approval.jsx";

export function RecoveryHistory({ runs, inspect }) {
  if (!runs?.length)
    return (
      <Empty>
        No ranked recovery trials have been recorded for this selection.
      </Empty>
    );
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Trial</th>
            <th>Observation</th>
            <th>Selected action</th>
            <th>Status</th>
            <th>Verification compute</th>
            {inspect && <th>Details</th>}
          </tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr key={r.id}>
              <td>#{r.id}</td>
              <td>#{r.observation_id}</td>
              <td>
                {r.selected_action
                  ? titleCase(r.selected_action)
                  : "Awaiting selection"}
              </td>
              <td>
                <Badge value={r.status} />
              </td>
              <td>
                {r.duration_ms == null
                  ? "—"
                  : measure(r.duration_ms, 3) + " ms"}
              </td>
              {inspect && (
                <td>
                  <button className="text-link" onClick={() => inspect(r)}>
                    Inspect <ChevronRight size={14} />
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TrialComparison({ run, action, onAction, busy }) {
  const canSelect = run.status === "evaluated";
  return (
    <>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Candidate</th>
              <th>Score</th>
              <th>Reachable paths</th>
              <th>Critical availability</th>
              <th>Restored / lost</th>
              <th>Cost units</th>
            </tr>
          </thead>
          <tbody>
            {run.candidates.map((c) => (
              <tr
                key={c.action}
                className={c.action === action ? "picked" : ""}
              >
                <td>
                  {c.label}
                  {c.action === run.recommended_action && (
                    <small className="table-note">Recommended</small>
                  )}
                </td>
                <td>{measure(c.score, 2)}</td>
                <td>
                  {measure(c.after?.reachable_pairs)} /{" "}
                  {measure(c.after?.total_pairs)}
                </td>
                <td>{rate(c.after?.critical_availability)}</td>
                <td>
                  {Array.isArray(c.restored_pairs)
                    ? c.restored_pairs.length
                    : measure(c.restored_pairs)}{" "}
                  /{" "}
                  {Array.isArray(c.lost_pairs)
                    ? c.lost_pairs.length
                    : measure(c.lost_pairs)}
                </td>
                <td>{measure(c.cost, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="fields">
        <label>
          Candidate strategy
          <select
            value={action || ""}
            disabled={!canSelect || busy}
            onChange={(e) => onAction(e.target.value)}
          >
            {run.candidates.map((c) => (
              <option key={c.action} value={c.action}>
                {c.label}
                {!c.eligible && c.action !== "defer"
                  ? " · ineffective or unavailable"
                  : ""}
              </option>
            ))}
          </select>
        </label>
      </div>
    </>
  );
}

function ServiceImpact({ before, after, label }) {
  if (!before) return null;
  const pairs = (metrics) =>
    metrics
      ? measure(metrics.reachable_pairs) + " / " + measure(metrics.total_pairs)
      : "—";
  return (
    <>
    <div className="path-comparison" aria-label="Reachable client to service paths">
      {[[before, "Recorded baseline"], [after, label]].map(([metrics, name]) => (
        <div key={name}>
          <span>{name}</span>
          <strong>{metrics ? pairs(metrics) : "Unavailable"}</strong>
          {Number.isFinite(metrics?.reachable_pairs) && metrics.total_pairs > 0 &&
            <progress aria-label={name + " reachable paths"} max={metrics.total_pairs} value={metrics.reachable_pairs} />}
          <small>Reachable client–service paths</small>
        </div>
      ))}
    </div>
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Graph measurement</th>
            <th>Baseline</th>
            <th>{label}</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Critical service reachability</td>
            <td>{rate(before.critical_availability)}</td>
            <td>{rate(after?.critical_availability)}</td>
          </tr>
          <tr>
            <td>Weighted service availability</td>
            <td>{rate(before.weighted_availability)}</td>
            <td>{rate(after?.weighted_availability)}</td>
          </tr>
          {Object.entries(before.service_status || {}).map(
            ([service, status]) => (
              <tr key={service}>
                <td>{titleCase(service)}</td>
                <td>
                  <Badge value={status} />
                </td>
                <td>
                  {after?.service_status?.[service] ? (
                    <Badge value={after.service_status[service]} />
                  ) : (
                    "—"
                  )}
                </td>
              </tr>
            ),
          )}
        </tbody>
      </table>
    </div>
    </>
  );
}

export function RecoveryControl({ data, reference, mutate, busy }) {
  const [history, setHistory] = useState({ runs: [], error: "" });
  const [selectedId, setSelectedId] = useState(null);
  const [chosen, setChosen] = useState("");
  const [refresh, setRefresh] = useState(0);
  const refId = reference?.id;
  useEffect(() => {
    let valid = true;
    api("recovery/history")
      .then((res) => {
        if (valid) setHistory({ runs: res.runs, error: "" });
      })
      .catch((e) => {
        if (valid) setHistory((prev) => ({ ...prev, error: e.message }));
      });
    return () => {
      valid = false;
    };
  }, [data, refresh]);
  const relevantHistory = history.runs.filter(
    (r) => r.observation_id === refId,
  );
  const run =
    relevantHistory.find((r) => r.id === selectedId) || relevantHistory[0];
  const action =
    run?.selected_action ||
    (run?.id === selectedId ? chosen : "") ||
    run?.recommended_action;
  const candidate = run?.candidates?.find((c) => c.action === action);
  async function change(path, body, message, selectedAction) {
    const result = await mutate(path, "POST", body, message);
    if (result) {
      setHistory((prev) => ({
        runs: [result, ...prev.runs.filter((r) => r.id !== result.id)],
        error: "",
      }));
      setSelectedId(result.id);
      setChosen(
        selectedAction || result.selected_action || result.recommended_action,
      );
      setRefresh((n) => n + 1);
    }
  }
  const evaluate = () =>
    change(
      "recovery/evaluate",
      { observation_id: refId },
      "Recovery alternatives evaluated.",
    );
  const command = (verb, body, message) =>
    change("recovery/" + run.id + "/" + verb, body, message, action);
  const topology = run?.current_topology;
  return (
    <>
      <Panel
        title="Recovery control center"
        icon={GitBranch}
        aside={run && <Badge value={run.status} />}
      >
        <div className="pad recovery-toolbar">
          <p>
            Compare the allowlisted actions on independent copies of observation{" "}
            {reference ? "#" + reference.id : "—"}. Approve a candidate before
            executing it in the isolated twin.
          </p>
          <button
            className="primary"
            disabled={busy || !reference}
            onClick={evaluate}
          >
            <FlaskConical size={16} />
            Evaluate strategies
          </button>
        </div>
        {run ? (
          <>
            <TrialComparison
              run={run}
              action={action}
              busy={busy}
              onAction={(v) => {
                setSelectedId(run.id);
                setChosen(v);
              }}
            />
            <div className="pad">
              {candidate?.reason && <p>{candidate.reason}</p>}
              {candidate?.history && (
                <p className="small">
                  Prior trials · {measure(candidate.history.verified)} verified,{" "}
                  {measure(candidate.history.failed)} failed,{" "}
                  {measure(candidate.history.rolled_back)} rolled back.
                </p>
              )}
              {run.reason && <p>{run.reason}</p>}
              <div className="action-group">
                {run.status === "evaluated" && (
                  <RecoveryApproval
                    key={run.id + "-" + action}
                    label="Approve selected strategy"
                    record={"Trial #" + run.id + " · observation #" + run.observation_id}
                    action={candidate?.label || titleCase(action)}
                    disabled={
                      busy || !candidate?.eligible || action === "defer" ||
                      (run.assurance && !run.assurance.decision?.admissible_actions?.includes(action))
                    }
                    onConfirm={() =>
                      command(
                        "approve",
                        { action },
                        "Recovery selection approved.",
                      )
                    }
                  />
                )}
                {run.status === "approved" && (
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() =>
                      command("execute", {}, "Simulated execution recorded.")
                    }
                  >
                    <Play size={16} />
                    Execute in twin
                  </button>
                )}
                {["executed", "failed"].includes(run.status) && (
                  <button
                    className="secondary"
                    disabled={busy}
                    onClick={() =>
                      command("rollback", {}, "Virtual baseline restored.")
                    }
                  >
                    <Undo2 size={16} />
                    Roll back trial
                  </button>
                )}
              </div>
            </div>
          </>
        ) : (
          <Empty>
            Evaluate the selected observation to compare service impact, safety
            and action cost.
          </Empty>
        )}
      </Panel>
      {run && (
        <div className="grid-2">
          <Panel
            title="Service impact"
            icon={FlaskConical}
            aside={<span className="small">Trial #{run.id}</span>}
          >
            <ServiceImpact
              before={run.before}
              after={
                run.rollback_metrics ||
                run.after ||
                (run.status === "evaluated" || run.status === "approved"
                  ? candidate?.after
                  : null)
              }
              label={
                run.rollback_metrics
                  ? "After rollback"
                  : run.after || run.status === "failed"
                    ? "After execution"
                    : "Proposed after"
              }
            />
            <div className="pad">
              <KeyValue name="Execution verification">
                {run.verified === true
                  ? "Verified"
                  : run.verified === false
                    ? "Unverified"
                    : "Pending"}
              </KeyValue>
              <KeyValue name="Graph verification compute">
                {run.duration_ms == null
                  ? "—"
                  : measure(run.duration_ms, 3) + " ms"}
              </KeyValue>
              {run.incident_id && (
                <KeyValue name="Linked incident">
                  #{run.incident_id}
                  {run.case_closed ? " · resolved by this trial" : ""}
                </KeyValue>
              )}
              {run.rollback_metrics && (
                <KeyValue name="Restored baseline">
                  {run.rollback_metrics.reachable_pairs} /{" "}
                  {run.rollback_metrics.total_pairs} reachable paths
                </KeyValue>
              )}
              <p className="small">
                Path reachability is measured in the virtual graph. Compute
                duration measures the software trial.
              </p>
            </div>
          </Panel>
          <Panel title="Decision and execution history" icon={History}>
            <div className="rows">
              {(run.audit || []).map((event, i) => (
                <div className="event-item" key={i}>
                  <div className="record-row">
                    <strong>{titleCase(event.stage)}</strong>
                    <small>{fmtDate(event.at)}</small>
                  </div>
                  <p>{event.detail}</p>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}
      {topology?.devices && topology?.links && (
        <details className="detail-box">
          <summary>Inspect trial topology</summary>
          <Topology devices={topology.devices} links={topology.links} full />
        </details>
      )}
      <Panel title="Ranked trial history" icon={History}>
        {history.error && (
          <p role="alert" className="notice error">
            {history.error}
          </p>
        )}
        <RecoveryHistory
          runs={relevantHistory}
          inspect={(r) => {
            setSelectedId(r.id);
            setChosen(r.selected_action || r.recommended_action);
          }}
        />
      </Panel>
    </>
  );
}
