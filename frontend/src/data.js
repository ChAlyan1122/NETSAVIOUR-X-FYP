export const pages = [
  ["overview", "Overview", "Workspace"],
  ["topology", "Network topology", "Workspace"],
  ["monitoring", "Network health", "Workspace"],
  ["security", "Security analysis", "Intelligence"],
  ["predictions", "ML predictions", "Intelligence"],
  ["events", "Event intelligence", "Intelligence"],
  ["services", "Critical services", "Intelligence"],
  ["diagnosis", "Fault diagnosis", "Intelligence"],
  ["incidents", "Incident memory", "Intelligence"],
  ["twin", "Digital twin", "Research"],
  ["assurance", "Decision assurance", "Research"],
  ["receipts", "GHOST-SIGNAL", "Research"],
  ["mirrors", "SAME-NET audits", "Research"],
  ["reliability", "Model reliability", "Research"],
  ["reports", "Research reports", "Research"],
  ["settings", "Settings", "Administration"],
];

export const scenarios = {
  normal: "Normal activity",
  exam_load: "Examination load",
  suspicious: "Suspicious flow pattern",
  exam_suspicious: "Suspicious exam traffic",
  link_failure: "Primary link failure",
  ambiguous: "Ambiguous degradation",
  server_down: "Server unavailable",
  device_offline: "Device offline",
  congestion: "Network congestion",
};

export const features = [
  ["flows_per_sec", "Flows per second", 0, undefined, "any"],
  ["failed_ratio", "Failed flow ratio", 0, 1, "any"],
  ["unique_destinations", "Distinct destinations", 0, undefined, 1],
  ["mean_bytes_per_flow", "Mean bytes per flow", 0, undefined, "any"],
];

export const titleCase = (value) =>
  (value ?? "unknown").toString().replaceAll("_", " ");
export const rate = (v) =>
  Number.isFinite(v) ? (v * 100).toFixed(1) + "%" : "—";
export const measure = (value, digits = 0) =>
  Number.isFinite(value)
    ? value.toLocaleString(undefined, { maximumFractionDigits: digits })
    : "—";
export const fmtTime = (value) =>
  value
    ? new Date(value).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      })
    : "—";
export const fmtDate = (value) =>
  value
    ? new Date(value).toLocaleString([], {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "—";
export function localInput(date) {
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}
export function eventState(event, at = Date.now()) {
  if (at < Date.parse(event.start_at)) return "scheduled";
  if (at < Date.parse(event.end_at)) return "active";
  return "ended";
}
export function sortedReadings(records, limit = 24) {
  return records
    .slice(0, limit)
    .reverse()
    .map((r) => ({ ...r, timeLabel: fmtTime(r.timestamp) }));
}
export function filterIncidents(records, query, state) {
  const needle = query.trim().toLowerCase();
  return records.filter(
    (i) =>
      (!state || i.status === state) &&
      [
        i.id,
        i.service_id,
        titleCase(i.classification),
        i.action,
        i.result,
      ].some((x) =>
        String(x ?? "")
          .toLowerCase()
          .includes(needle),
      ),
  );
}
export function triageIncidents(records, state = "") {
  const score = (row) =>
    Number.isFinite(row.priority_score) ? row.priority_score : -1;
  return records
    .filter((row) => row.status !== "resolved" && (!state || row.status === state))
    .sort((left, right) =>
      score(right) - score(left) ||
      (right.last_observation_id || right.observation_id || 0) -
        (left.last_observation_id || left.observation_id || 0) ||
      right.id - left.id,
    );
}
export async function api(path, method = "GET", body) {
  const response = await fetch("/api/" + path, {
    method,
    credentials: "same-origin",
    cache: "no-store",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const json = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(json.detail)
      ? json.detail.map((x) => x.msg).join(" · ")
      : json.detail;
    const error = new Error(
      typeof detail === "string"
        ? detail
        : "Request failed (" + response.status + ")",
    );
    error.status = response.status;
    throw error;
  }
  return json;
}
