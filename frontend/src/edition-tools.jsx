import React, { useEffect, useState } from "react";
import { api, fmtDate, scenarios, titleCase } from "./data.js";
import { useObservation } from "./use-observation.js";

export function useResource(path, revision = 0) {
  const [state, setState] = useState(null);
  useEffect(() => {
    let active = true;
    if (path) {
      api(path)
        .then((data) => {
          if (active) setState({ path, revision, data });
        })
        .catch((error) => {
          if (active) setState({ path, revision, error: error.message });
        });
    }
    return () => {
      active = false;
    };
  }, [path, revision]);
  return state?.path === path && state?.revision === revision ? state : {};
}

export function LoadState({ resource, children }) {
  if (resource.error)
    return (
      <p role="alert" className="notice error">
        {resource.error}
      </p>
    );
  if (!resource.data)
    return (
      <p role="status" className="resource-loading">
        Loading saved evidence…
        <span className="skeleton" aria-hidden="true" />
      </p>
    );
  return children;
}

export function useEvidenceSelection(observations) {
  const selection = useObservation(observations);
  const selected = selection.id
    ? selection.rows.find((row) => String(row.id) === selection.id)
    : selection.rows[0];
  return { ...selection, selected };
}
export function EvidencePicker({ selection, disabled = false }) {
  return (
    <label>
      Observation
      <select
        aria-label="Research observation"
        disabled={disabled || !selection.rows.length}
        value={selection.selected?.id || ""}
        onChange={(e) => selection.setId(e.target.value)}
      >
        {!selection.selected && (
          <option value="">
            {selection.message || "No recorded observations"}
          </option>
        )}
        {selection.rows.map((r) => (
          <option key={r.id} value={r.id}>
            #{r.id} · {scenarios[r.scenario] || titleCase(r.scenario)} ·{" "}
            {fmtDate(r.timestamp)}
          </option>
        ))}
      </select>
    </label>
  );
}
export function downloadEvidence(filename, data) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = filename + ".json";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function valueText(value) {
  if (value == null) return "Unavailable";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
export function RawEvidence({ value, label = "Inspect recorded fields" }) {
  return (
    <details className="edition-raw">
      <summary>{label}</summary>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}
export function EvidenceTable({ headers, rows }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
