export const labProfiles = {
  link_failure: "Primary link interruption",
  server_down: "Application server outage",
  congestion: "Network congestion",
  healthy: "Healthy campus",
};

export function forecastSeries(observations, runId) {
  if (runId == null) return [];
  return observations
    .filter((row) => row.lab_run_id === runId && Number.isInteger(row.lab_step))
    .sort((a, b) => a.lab_step - b.lab_step)
    .map((row) => ({
      id: row.id,
      step: row.lab_step,
      seconds: row.lab_step * 10,
      probability:
        row.fault_forecast?.status === "scored" &&
        Number.isFinite(row.fault_forecast.probability)
          ? row.fault_forecast.probability
          : null,
    }));
}

export function rankedContributions(explanation) {
  return (explanation?.contributions || [])
    .filter(
      (item) =>
        typeof item.feature === "string" && Number.isFinite(item.contribution),
    )
    .slice()
    .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution));
}

export function selectedObservation() {
  const params = new URLSearchParams(window.location.hash.split("?")[1] || "");
  return params.get("observation") || "";
}
