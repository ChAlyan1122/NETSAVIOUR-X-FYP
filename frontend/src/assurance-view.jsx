import React, { useState } from "react";
import {
  Activity,
  Check,
  Download,
  FlaskConical,
  GitBranch,
  History,
  Play,
  ShieldCheck,
  Undo2,
} from "lucide-react";
import { fmtDate, measure, rate, titleCase } from "./data.js";
import { Badge, Empty, KeyValue, Panel } from "./visuals.jsx";
import { RecoveryApproval } from "./recovery-approval.jsx";
import {
  EvidencePicker,
  EvidenceTable,
  LoadState,
  RawEvidence,
  downloadEvidence,
  useEvidenceSelection,
  useResource,
} from "./edition-tools.jsx";

function Challenge({ result }) {
  return (
    <Panel
      title="ContraMind decision lab"
      icon={ShieldCheck}
      aside={<Badge value={result.state} />}
    >
      <div className="pad">
        <p>{result.reason}</p>
        <div className="grid-2">
          <KeyValue name="Original hypothesis">
            {titleCase(result.original)}
          </KeyValue>
          <KeyValue name="After challenge">
            {titleCase(result.leading)}
          </KeyValue>
        </div>
        {result.conflicts?.length > 0 && (
          <ul>
            {result.conflicts.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        )}
        {result.missing?.length > 0 && (
          <p>Missing evidence · {result.missing.join(", ")}</p>
        )}
        <div className="edition-graph-rows">
          {(result.hypotheses || []).map((h) => (
            <div key={h.component} className="edition-graph-row">
              <KeyValue name={titleCase(h.component)}>
                {rate(h.posterior)} modelled belief
              </KeyValue>
              <div className="bar-line">
                <i style={{ width: rate(h.posterior) }} />
              </div>
            </div>
          ))}
        </div>
        <RawEvidence
          value={result}
          label="Supporting and contradicting evidence"
        />
      </div>
    </Panel>
  );
}

function Experiments({ result }) {
  return (
    <Panel title="APRE experiment center" icon={FlaskConical}>
      <div className="pad">
        <KeyValue name="Experiment budget used">
          {result.used} / {result.budget}
        </KeyValue>
        <KeyValue name="Remaining uncertainty">
          {measure(result.remaining_entropy_bits, 3)} bits
        </KeyValue>
        <KeyValue name="Configured experiment cost">
          {measure(result.cost_units, 2)} units
        </KeyValue>
        <p className="edition-note">
          Stopping rule · {titleCase(result.stop_reason)}
        </p>
      </div>
      {result.steps?.length ? (
        <EvidenceTable
          headers={[
            "Selected experiment",
            "Expected gain",
            "Cost",
            "Measured result",
            "Remaining uncertainty",
          ]}
          rows={result.steps.map((s) => [
            titleCase(s.experiment),
            measure(s.expected_gain_bits, 3) + " bits",
            measure(s.cost, 2),
            String(s.outcome),
            measure(s.remaining_entropy_bits, 3) + " bits",
          ])}
        />
      ) : (
        <Empty>No diagnostic experiment was selected.</Empty>
      )}
      <div className="pad">
        <RawEvidence
          value={result.options}
          label="Compare available experiments and selection utilities"
        />
      </div>
    </Panel>
  );
}

function Resilience({ result }) {
  const [inspect, setInspect] = useState("");
  const rows = result.rows || [];
  const row =
    rows.find((r) => r.action === inspect) ||
    rows.find((r) => r.action === result.recommended_action) ||
    rows[0];
  return (
    <Panel title="RISE resilience center" icon={GitBranch}>
      <div className="pad">
        <KeyValue name="Minimum survivability">{rate(result.minimum)}</KeyValue>
        <KeyValue name="Immediate choice">
          {titleCase(result.immediate_choice)}
        </KeyValue>
        <KeyValue name="After survivability gate">
          {titleCase(result.recommended_action)}
        </KeyValue>
        <p className="edition-note">
          Second failures run on isolated copies of the campus graph. Weights
          describe this experiment’s scenarios.
        </p>
      </div>
      <EvidenceTable
        headers={[
          "Recovery action",
          "Immediate critical availability",
          "Survivability",
          "Escrow gate",
        ]}
        rows={rows.map((r) => [
          titleCase(r.action),
          rate(r.immediate_critical),
          rate(r.score),
          r.admissible ? "Pass" : r.reason,
        ])}
      />
      {row && (
        <div className="fields">
          <label>
            Inspect second failures
            <select
              value={row.action}
              onChange={(e) => setInspect(e.target.value)}
            >
              {rows.map((r) => (
                <option value={r.action} key={r.action}>
                  {titleCase(r.action)}
                </option>
              ))}
            </select>
          </label>
          <p>
            Follow-up budget · {result.followup_action_limit} action(s),{" "}
            {result.followup_cost_limit} cost units
          </p>
          <EvidenceTable
            headers={[
              "Second failure",
              "After failure",
              "Follow-up",
              "After follow-up",
              "Options left",
            ]}
            rows={(row.scenarios || []).map((s) => [
              titleCase(s.component),
              rate(s.critical_after_failure),
              titleCase(s.followup_action),
              rate(s.critical_after_followup),
              Array.isArray(s.remaining_options)
                ? s.remaining_options.length
                : s.remaining_options,
            ])}
          />
        </div>
      )}
    </Panel>
  );
}

export function AssurancePage({ data, mutate, busy }) {
  const selection = useEvidenceSelection(data.observations);
  const obs = selection.selected;
  const [budget, setBudget] = useState(3),
    [minimum, setMinimum] = useState(0.5),
    [tab, setTab] = useState("ContraMind");
  const [revision, setRevision] = useState(0),
    [trialId, setTrialId] = useState(null),
    [action, setAction] = useState("");
  const history = useResource("assurance/history", revision);
  const runs = (history.data?.runs || []).filter(
    (r) => r.observation_id === obs?.id,
  );
  const run = runs.find((r) => r.id === trialId) || runs[0];
  const result = run?.assurance;
  const decision = result?.decision;
  const allowed = decision?.admissible_actions || [];
  const chosen =
    run?.selected_action ||
    (allowed.includes(action)
      ? action
      : allowed.includes(run?.recommended_action)
        ? run.recommended_action
        : allowed[0]);
  async function update(path, body, message) {
    const value = await mutate(path, "POST", body, message);
    setRevision((x) => x + 1);
    if (value) {
      setTrialId(value.id);
      setAction("");
    }
  }
  return (
    <>
      <Panel title="Evaluate an observation" icon={Activity}>
        <form
          className="fields"
          onSubmit={(e) => {
            e.preventDefault();
            if (obs)
              update(
                "assurance/evaluate",
                {
                  observation_id: obs.id,
                  budget: Number(budget),
                  minimum_survivability: Number(minimum),
                },
                "Decision evidence saved.",
              );
          }}
        >
          <div className="edition-filters">
            <EvidencePicker selection={selection} disabled={busy} />
            <label>
              Experiment budget
              <select
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
              >
                {[0, 1, 2, 3, 4].map((n) => (
                  <option key={n} value={n}>
                    {n} experiments
                  </option>
                ))}
              </select>
            </label>
            <label>
              Minimum survivability
              <select
                value={minimum}
                onChange={(e) => setMinimum(e.target.value)}
              >
                {[0, 0.25, 0.5, 0.75, 1].map((n) => (
                  <option key={n} value={n}>
                    {rate(n)}
                  </option>
                ))}
              </select>
            </label>
            <button className="primary" disabled={busy || !obs}>
              <FlaskConical size={15} />
              Evaluate decision
            </button>
          </div>
          {!obs && (
            <p>
              {selection.message ||
                "Run a campus scenario from Overview to create an observation."}
            </p>
          )}
        </form>
      </Panel>
      <LoadState resource={history}>
        {result ? (
          <>
            <section className="edition-trace">
              <div className="record-row">
                <strong>
                  Decision #{run.id} · observation #{run.observation_id}
                </strong>
                <Badge value={decision?.state} />
              </div>
              <p>{decision?.reason}</p>
            </section>
            <div className="view-switch" aria-label="Decision evidence">
              {["ContraMind", "APRE", "RISE", "Certificate and receipts"].map(
                (t) => (
                  <button
                    type="button"
                    key={t}
                    aria-pressed={tab === t}
                    onClick={() => setTab(t)}
                  >
                    {t}
                  </button>
                ),
              )}
            </div>
            {tab === "ContraMind" && result.contramind && (
              <Challenge result={result.contramind} />
            )}
            {tab === "APRE" && result.apre && (
              <Experiments result={result.apre} />
            )}
            {tab === "RISE" && result.rise && (
              <Resilience key={run.id} result={result.rise} />
            )}
            {tab === "Certificate and receipts" && (
              <div className="grid-2">
                <Panel title="SAME-NET certificate" icon={ShieldCheck}>
                  <div className="pad">
                    <KeyValue name="Outcome">
                      {titleCase(result.mirror?.outcome)}
                    </KeyValue>
                    <p>{result.mirror?.reason}</p>
                    <RawEvidence value={result.mirror} />
                    <a
                      className="text-link"
                      href={"#mirrors?observation=" + run.observation_id}
                    >
                      Open audit lab
                    </a>
                  </div>
                </Panel>
                <Panel title="GHOST-SIGNAL context" icon={Activity}>
                  <div className="pad">
                    <KeyValue name="Weighted unresolved attempts">
                      {measure(result.ghost?.intent_debt)}
                    </KeyValue>
                    <RawEvidence value={result.ghost} />
                    <a className="text-link" href="#receipts">
                      Open receipt records
                    </a>
                  </div>
                </Panel>
              </div>
            )}
            <Panel
              title="Recovery approval"
              icon={Check}
              aside={<Badge value={run.status} />}
            >
              <div className="fields">
                {run.status === "evaluated" && (
                  <label>
                    Admissible action
                    <select
                      value={chosen || ""}
                      disabled={busy || !allowed.length}
                      onChange={(e) => setAction(e.target.value)}
                    >
                      {!allowed.length && (
                        <option value="">No admissible action</option>
                      )}
                      {allowed.map((a) => (
                        <option key={a} value={a}>
                          {titleCase(a)}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                {run.selected_action && (
                  <KeyValue name="Administrator selection">
                    {titleCase(run.selected_action)}
                  </KeyValue>
                )}
                {typeof run.verified === "boolean" && (
                  <KeyValue name="Graph verification">
                    {run.verified ? "Verified" : "Unverified"}
                  </KeyValue>
                )}
                {run.before && (
                  <KeyValue name="Reachable client–service paths">
                    {run.before.reachable_pairs} baseline
                    {(run.rollback_metrics || run.after) &&
                      " → " +
                        (run.rollback_metrics || run.after).reachable_pairs +
                        " current"}
                  </KeyValue>
                )}
                <div className="action-group">
                  {run.status === "evaluated" && (
                    <RecoveryApproval
                      key={run.id + "-" + chosen}
                      label="Approve selected action"
                      record={"Trial #" + run.id + " · observation #" + run.observation_id}
                      action={titleCase(chosen)}
                      disabled={busy || !chosen || !allowed.includes(chosen)}
                      onConfirm={() =>
                        update(
                          "recovery/" + run.id + "/approve",
                          { action: chosen },
                          "Selected action approved.",
                        )
                      }
                    />
                  )}
                  {run.status === "approved" && (
                    <button
                      className="primary"
                      disabled={busy}
                      onClick={() =>
                        update(
                          "recovery/" + run.id + "/execute",
                          {},
                          "Execution result recorded.",
                        )
                      }
                    >
                      <Play size={15} />
                      Execute approved action
                    </button>
                  )}
                  {["executed", "failed"].includes(run.status) && (
                    <button
                      className="secondary"
                      disabled={busy}
                      onClick={() =>
                        update(
                          "recovery/" + run.id + "/rollback",
                          {},
                          "Simulated baseline restored.",
                        )
                      }
                    >
                      <Undo2 size={15} />
                      Roll back action
                    </button>
                  )}
                  <button
                    className="secondary"
                    onClick={() =>
                      downloadEvidence("sentravyon-decision-" + run.id, run)
                    }
                  >
                    <Download size={15} />
                    Export decision
                  </button>
                  <a
                    className="text-link"
                    href={"#twin?observation=" + run.observation_id}
                  >
                    Inspect twin measurements
                  </a>
                </div>
                <RawEvidence
                  value={run.audit}
                  label="Administrator decision and execution log"
                />
              </div>
            </Panel>
          </>
        ) : (
          <Empty>
            Evaluate an observation to inspect diagnostic evidence and recovery
            options.
          </Empty>
        )}
      </LoadState>
      {runs.length > 0 && (
        <Panel title="Assurance history" icon={History}>
          <EvidenceTable
            headers={["Decision", "Recorded", "State", "Inspect"]}
            rows={runs.map((r) => [
              "#" + r.id,
              fmtDate(r.created_at),
              titleCase(r.status),
              <button
                className="text-link"
                onClick={() => {
                  setTrialId(r.id);
                  setAction("");
                }}
              >
                Open #{r.id}
              </button>,
            ])}
          />
        </Panel>
      )}
    </>
  );
}
