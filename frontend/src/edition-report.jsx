import React, { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  Download,
  Fingerprint,
  FlaskConical,
  HeartPulse,
  MessageSquare,
  Play,
  Radio,
  ShieldCheck,
  Square,
  Upload,
} from "lucide-react";
import {
  api,
  features,
  fmtDate,
  localInput,
  measure,
  rate,
  titleCase,
} from "./data.js";
import { Badge, Empty, KeyValue, Panel, Stat } from "./visuals.jsx";
import {
  EvidenceTable,
  LoadState,
  RawEvidence,
  downloadEvidence,
  useResource,
  valueText,
} from "./edition-tools.jsx";

function StudyMetrics({ metrics }) {
  if (!metrics) return null;
  return (
    <dl className="edition-pairs">
      {Object.entries(metrics).map(([k, v]) => (
        <div key={k}>
          <dt>{titleCase(k)}</dt>
          <dd>
            {v !== null && typeof v === "object" ? (
              <RawEvidence value={v} label="Inspect measures" />
            ) : (
              valueText(v)
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}
export function EditionStudies() {
  const [revision, setRevision] = useState(0),
    [job, setJob] = useState(null),
    [mode, setMode] = useState("reduced"),
    [restoring, setRestoring] = useState(true),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const resource = useResource("assurance/studies", revision);
  const report =
    job?.status === "complete" && job.result ? job.result : resource.data;
  const visible = report ? { data: report } : resource;
  const active =
    job &&
    ["queued", "running", "cancel_requested", "cancelling"].includes(
      job.status,
    );
  useEffect(() => {
    let valid = true;
    api("assurance/study-jobs/latest")
      .then(({ job: latest }) => {
        if (valid && latest) {
          setJob(latest);
          setMode(latest.reduced ? "reduced" : "full");
        }
      })
      .catch((e) => { if (valid) setError(e.message); })
      .finally(() => { if (valid) setRestoring(false); });
    return () => { valid = false; };
  }, []);
  useEffect(() => {
    if (!active) return;
    let valid = true;
    const tick = async () => {
      try {
        const j = await api("assurance/study-jobs/" + job.id);
        if (!valid) return;
        setJob(j);
        setError("");
        if (["completed", "complete", "succeeded"].includes(j.status))
          setRevision((n) => n + 1);
      } catch (e) {
        if (valid) setError(e.message);
      }
    };
    let t;
    const poll = async () => {
      await tick();
      if (valid) t = setTimeout(poll, 1800);
    };
    t = setTimeout(poll, 1800);
    return () => {
      valid = false;
      clearTimeout(t);
    };
  }, [active, job?.id, job?.status]);
  async function command(path, body = {}) {
    setBusy(true);
    setError("");
    try {
      const saved = await api(path, "POST", body);
      setJob(saved);
      setMode(saved.reduced ? "reduced" : "full");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Panel title="SENTRAVYON research experiments" icon={BookOpen}>
      <div className="pad">
        <div className="edition-filters">
          <label>
            Study mode
            <select value={mode} disabled={restoring || busy || active} onChange={(e) => setMode(e.target.value)}>
              <option value="reduced">Reduced · laptop demonstration</option>
              <option value="full">Full · all evaluation scenarios</option>
            </select>
          </label>
          <button
            className="primary"
            disabled={restoring || busy || active}
            onClick={() => command("assurance/study-jobs", { reduced: mode === "reduced" })}
          >
            <Play size={15} />
            Run research studies
          </button>
          {active && (
            <button
              className="secondary"
              disabled={busy || job.status === "cancel_requested"}
              onClick={() =>
                command("assurance/study-jobs/" + job.id + "/cancel")
              }
            >
              <Square size={14} />
              Cancel research run
            </button>
          )}
          {report && (
            <button
              className="secondary"
              onClick={() =>
                downloadEvidence("sentravyon-research-studies", report)
              }
            >
              <Download size={14} />
              Export research results
            </button>
          )}
        </div>
        {job && (
          <p role="status" className="edition-note">
            Research run #{job.id} · {job.reduced ? "Reduced" : "Full"} · {titleCase(job.status)}
            {job.phase && job.phase !== job.status && " · " + titleCase(job.phase)}
          </p>
        )}
        {error && (
          <p className="notice error" role="alert">
            {error}
          </p>
        )}
      </div>
      <LoadState resource={visible}>
        {report?.studies?.length ? (
          <div className="pad">
            <p className="small">
              {job?.status === "complete" && job.result
                ? "Results from run #" + job.id
                : "Bundled evaluation results"} · {titleCase(report.mode)} study
            </p>
            {report.studies.map((s) => (
              <details className="study-block" key={s.id}>
                <summary>
                  {s.id} · {s.title}
                </summary>
                <p className="edition-note">{valueText(s.design)}</p>
                <StudyMetrics metrics={s.metrics} />
                <p className="small">
                  {Array.isArray(s.limitations)
                    ? s.limitations.join(" ")
                    : valueText(s.limitations)}
                </p>
              </details>
            ))}
          </div>
        ) : (
          <Empty>Run the studies to generate experimental results.</Empty>
        )}
      </LoadState>
    </Panel>
  );
}
function FlowForm({ services, onSave, busy }) {
  const [service, setService] = useState(""),
    [source, setSource] = useState("authorized_flow_summary"),
    [stamp, setStamp] = useState(() => localInput(new Date()));
  return (
    <details className="detail-box">
      <summary>Submit an authorized flow summary</summary>
      <form
        data-protect-draft
        className="fields"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget;
          const values = new FormData(form);
          const measured = Object.fromEntries(
            features.map(([key]) => [key, Number(values.get(key))]),
          );
          const saved = await onSave(
            "assurance/flows",
            {
              service_id: service || services[0]?.id,
              observed_at: new Date(stamp).toISOString(),
              source,
              features: measured,
            },
            "Flow summary scored and recorded.",
          );
          if (saved) form.dispatchEvent(new Event("nsx:draft-saved", { bubbles: true }));
        }}
      >
        <p>
          Enter measured aggregate values from an authorized source.
          Encrypted-flow scoring uses connection metadata. The form accepts no
          packet contents or addresses.
        </p>
        <div className="edition-filters">
          <label>
            Monitored service
            <select
              aria-label="Monitored service"
              value={service || services[0]?.id || ""}
              onChange={(e) => setService(e.target.value)}
            >
              {services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Metadata source
            <select value={source} onChange={(e) => setSource(e.target.value)}>
              <option value="authorized_flow_summary">
                Authorized flow summary
              </option>
              <option value="encrypted_flow_summary">
                Encrypted-flow metadata
              </option>
            </select>
          </label>
          <label>
            Observed at
            <input
              type="datetime-local"
              value={stamp}
              onChange={(e) => setStamp(e.target.value)}
              required
            />
          </label>
        </div>
        <div className="edition-filters">
          {features.map(([key, name, min, max, step]) => (
            <label key={key}>
              {name}
              <input
                name={key}
                type="number"
                min={min}
                max={max}
                step={step}
                required
              />
            </label>
          ))}
        </div>
        <div>
          <button className="primary" disabled={busy || !services.length}>
            <Upload size={15} />
            Save flow summary
          </button>
        </div>
      </form>
    </details>
  );
}
function MessageReview() {
  const [text, setText] = useState(""),
    [result, setResult] = useState(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <Panel title="PhishSathi message review" icon={MessageSquare}>
      <form
        className="fields"
        onSubmit={async (e) => {
          e.preventDefault();
          setBusy(true);
          setError("");
          setResult(null);
          try {
            setResult(await api("assurance/message-review", "POST", { text }));
          } catch (e) {
            setError(e.message);
          } finally {
            setBusy(false);
          }
        }}
      >
        <label>
          Voluntarily supplied message
          <textarea
            required
            maxLength={2000}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setResult(null);
            }}
          />
        </label>
        <div>
          <button className="secondary" disabled={busy || !text.trim()}>
            Review message
          </button>
        </div>
        {error && (
          <p className="notice error" role="alert">
            {error}
          </p>
        )}
        {result && <StudyMetrics metrics={result} />}
      </form>
    </Panel>
  );
}
export function ReliabilityPage({ data }) {
  const [revision, setRevision] = useState(0),
    [message, setMessage] = useState(null),
    [busy, setBusy] = useState(false);
  const resource = useResource("assurance/reliability", revision),
    r = resource.data;
  async function submit(path, body, text) {
    setBusy(true);
    setMessage(null);
    try {
      await api(path, "POST", body);
      setMessage({ text });
      setRevision((n) => n + 1);
      return true;
    } catch (e) {
      setMessage({ error: true, text: e.message });
      return false;
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <FlowForm services={data.services} onSave={submit} busy={busy} />
      {message && (
        <p
          role={message.error ? "alert" : "status"}
          className={"notice " + (message.error ? "error" : "success")}
        >
          {message.text}
        </p>
      )}
      <LoadState resource={resource}>
        {r && (
          <>
            <div className="edition-stat-grid">
              <Stat
                name="Simulator windows"
                value={measure(r.counts?.simulated)}
                icon={FlaskConical}
                detail="Recorded campus lab observations"
              />
              <Stat
                name="Submitted summaries"
                value={measure(r.counts?.submitted)}
                icon={Radio}
                detail="Authorized aggregate metadata"
              />
              <Stat
                name="Independent labels"
                value={measure(r.counts?.labeled)}
                icon={ShieldCheck}
                detail="Administrator-provided outcomes"
              />
            </div>
            <div className="grid-2">
              <Panel
                title="Collector health"
                icon={Radio}
                aside={<Badge value={r.collector?.state} />}
              >
                <div className="pad">
                  <KeyValue name="Telemetry source">
                    {titleCase(r.collector?.source)}
                  </KeyValue>
                  <KeyValue name="Last observation">
                    {fmtDate(r.collector?.observed_at)}
                  </KeyValue>
                  <p>{r.collector?.reason}</p>
                </div>
              </Panel>
              <Panel
                title="Behavioral anomaly"
                icon={Fingerprint}
                aside={<Badge value={r.anomaly?.status} />}
              >
                <div className="pad">
                  <KeyValue name="Anomaly score">
                    {measure(r.anomaly?.score, 3)}
                  </KeyValue>
                  <KeyValue name="Reference threshold">
                    {measure(r.anomaly?.threshold, 3)}
                  </KeyValue>
                  <p>{r.anomaly?.reason}</p>
                </div>
              </Panel>
            </div>
            <Panel
              title="DriftShield feature drift"
              icon={Activity}
              aside={<Badge value={r.drift?.state} />}
            >
              <div className="pad">
                <KeyValue name="Minimum sample size">
                  {measure(r.drift?.minimum_windows)} windows
                </KeyValue>
                <p>{r.drift?.recommendation}</p>
              </div>
              {r.drift?.rows?.length > 0 && (
                <EvidenceTable
                  headers={["Feature", "Population stability index", "State"]}
                  rows={r.drift.rows.map((x) => [
                    titleCase(x.feature),
                    measure(x.psi, 4),
                    <Badge value={x.state} />,
                  ])}
                />
              )}
            </Panel>
            <Panel title="Labeled model performance" icon={BarChart3}>
              <div className="pad">
                <KeyValue name="Evaluation state">
                  {titleCase(r.performance?.state)}
                </KeyValue>
                <KeyValue name="Evaluated labels">
                  {measure(r.performance?.n)}
                </KeyValue>
                <StudyMetrics metrics={r.performance?.metrics} />
                <RawEvidence
                  value={r.performance?.reference}
                  label="Training reference and comparison"
                />
              </div>
            </Panel>
            <Panel title="Submitted flow evidence" icon={Radio}>
              {r.recent_flows?.length ? (
                <EvidenceTable
                  headers={[
                    "Summary",
                    "Service",
                    "Observation",
                    "Source",
                    "Threat model",
                    "Anomaly",
                    "Independent label",
                  ]}
                  rows={r.recent_flows.map((f) => [
                    "#" + f.id,
                    f.service_id,
                    fmtDate(f.observed_at),
                    titleCase(f.source),
                    titleCase(f.prediction?.label),
                    measure(f.anomaly?.score, 3),
                    f.actual_label ? (
                      titleCase(f.actual_label)
                    ) : (
                      <div className="action-group">
                        {["ordinary", "suspicious"].map((l) => (
                          <button
                            key={l}
                            className="text-link"
                            disabled={busy}
                            onClick={() =>
                              submit(
                                "assurance/flows/" + f.id + "/label",
                                { label: l },
                                "Independent label recorded.",
                              )
                            }
                          >
                            Label {l}
                          </button>
                        ))}
                      </div>
                    ),
                  ])}
                />
              ) : (
                <Empty>
                  Submit an authorized flow summary to add independent evidence.
                </Empty>
              )}
            </Panel>
            <Panel title="TrustMesh device evidence" icon={HeartPulse}>
              {r.trust?.length ? (
                <EvidenceTable
                  headers={[
                    "Device",
                    "Role",
                    "Assessment",
                    "Score",
                    "Evidence",
                  ]}
                  rows={r.trust.map((t) => [
                    t.device,
                    titleCase(t.role),
                    titleCase(t.state),
                    measure(t.score, 2),
                    (t.reasons || []).join(" · "),
                  ])}
                />
              ) : (
                <Empty>
                  Record a simulated observation to inspect device trust
                  evidence.
                </Empty>
              )}
            </Panel>
            {r.message_review_enabled && <MessageReview />}
          </>
        )}
      </LoadState>
    </>
  );
}
