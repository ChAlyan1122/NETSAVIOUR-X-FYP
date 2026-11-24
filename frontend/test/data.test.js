import { test } from "node:test";
import assert from "node:assert/strict";
import { forecastSeries, rankedContributions } from "../src/advanced-data.js";
import {
  eventState,
  sortedReadings,
  filterIncidents,
  triageIncidents,
  rate,
  api,
} from "../src/data.js";

test("fault trend isolates the selected run and preserves abstention gaps", () => {
  const records = [
    {
      id: 4,
      lab_run_id: 9,
      lab_step: 1,
      fault_forecast: { status: "scored", probability: 0.6 },
    },
    {
      id: 3,
      lab_run_id: 8,
      lab_step: 2,
      fault_forecast: { status: "already_down", probability: null },
    },
    {
      id: 2,
      lab_run_id: 8,
      lab_step: 1,
      fault_forecast: { status: "scored", probability: 0 },
    },
    { id: 1 },
  ];
  assert.deepEqual(
    forecastSeries(records, 8).map((r) => [r.seconds, r.probability]),
    [
      [10, 0],
      [20, null],
    ],
  );
  assert.deepEqual(forecastSeries(records, null), []);
  assert.equal(records[0].id, 4);
});

test("XAI bars retain signed model effects and skip unavailable scores", () => {
  const contributions = [
    { feature: "a", contribution: 0.1 },
    { feature: "b", contribution: -0.3 },
    { feature: "c", contribution: null },
  ];
  assert.deepEqual(
    rankedContributions({ contributions }).map((r) => r.contribution),
    [-0.3, 0.1],
  );
  assert.equal(contributions[0].feature, "a");
  assert.deepEqual(rankedContributions(null), []);
});

test("event bounds include the start and exclude the end", () => {
  const e = { start_at: "2026-01-01T09:00Z", end_at: "2026-01-01T12:00Z" };
  assert.equal(eventState(e, Date.parse(e.start_at)), "active");
  assert.equal(eventState(e, Date.parse(e.end_at)), "ended");
});
test("chart reorders latest windows and keeps missing observations missing", () => {
  const rows = [
    { id: 3, latency_ms: null },
    { id: 2, latency_ms: 3 },
    { id: 1, latency_ms: 10 },
  ];
  assert.deepEqual(
    sortedReadings(rows, 2).map((r) => r.id),
    [2, 3],
  );
  assert.equal(rows[0].latency_ms, null);
  assert.equal(rate(null), "—");
  assert.equal(rate(0), "0.0%");
});
test("incident search and state filter work together", () => {
  const rows = [
    { id: 1, status: "open", classification: "security_review" },
    { id: 2, status: "resolved", classification: "security_review" },
  ];
  assert.deepEqual(filterIncidents(rows, "Security review", "resolved"), [
    rows[1],
  ]);
});
test("the worklist ranks active cases by recorded impact and breaks ties with the latest observation", () => {
  const cases = [
    { id: 11, status: "open", priority_score: null, observation_id: 80 },
    { id: 7, status: "investigating", priority_score: 72, last_observation_id: 70 },
    { id: 5, status: "open", priority_score: 72, last_observation_id: 81 },
    { id: 9, status: "resolved", priority_score: 90 },
    { id: 3, status: "open", priority_score: 0 },
  ];
  assert.deepEqual(triageIncidents(cases).map((row) => row.id), [5, 7, 3, 11]);
  assert.deepEqual(triageIncidents(cases, "investigating").map((row) => row.id), [7]);
  assert.deepEqual(cases.map((row) => row.id), [11, 7, 5, 9, 3]);
});
test("API sends same-origin JSON and surfaces server validation errors", async (t) => {
  t.mock.method(globalThis, "fetch", async (path, request) => {
    assert.equal(path, "/api/events");
    assert.equal(request.credentials, "same-origin");
    assert.equal(request.method, "POST");
    return new Response(
      JSON.stringify({ detail: [{ msg: "Invalid end time" }] }),
      { status: 422 },
    );
  });
  await assert.rejects(api("events", "POST", {}), /Invalid end time/);
});
