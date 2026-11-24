import React, { useEffect, useState } from "react";
import {
  Activity,
  Archive,
  Download,
  Fingerprint,
  History,
  Link,
  Radio,
  Send,
  ShieldCheck,
  Unplug,
  Upload,
} from "lucide-react";
import { api, fmtDate, measure, titleCase } from "./data.js";
import { Badge, Empty, KeyValue, Panel, Stat } from "./visuals.jsx";
import { pendingCount, recordAttempt, syncJournal } from "./receipt-journal.js";
import {
  EvidencePicker,
  EvidenceTable,
  LoadState,
  RawEvidence,
  downloadEvidence,
  useEvidenceSelection,
  useResource,
  valueText,
} from "./edition-tools.jsx";

export function GhostPage({ data }) {
  const [service, setService] = useState(""),
    [delivery, setDelivery] = useState("connected"),
    [pending, setPending] = useState(null);
  const [category, setCategory] = useState("");
  const [busy, setBusy] = useState(false),
    [message, setMessage] = useState(null),
    [revision, setRevision] = useState(0);
  const selected = service || data.services[0]?.id;
  const path = selected
    ? "ghost/summary?service_id=" + encodeURIComponent(selected)
    : "ghost/summary";
  const resource = useResource(path, revision),
    summary = resource.data;
  const attempts = (summary?.latest || []).filter((entry) => !category || entry.category === category);
  useEffect(() => {
    let valid = true;
    pendingCount()
      .then((n) => {
        if (valid) setPending(n);
      })
      .catch(() => {
        if (valid) setPending(null);
      });
    return () => {
      valid = false;
    };
  }, [revision]);
  async function run(kind) {
    setBusy(true);
    setMessage(null);
    try {
      if (kind === "attempt") {
        const r = await recordAttempt(selected, delivery === "connected");
        setMessage({
          text: r.delivered
            ? "Client attempt saved and local endpoint acknowledged receipt."
            : "Client attempt saved in this browser. " +
              (r.reason || "No matching server receipt observed."),
        });
      } else {
        const r = await syncJournal();
        setMessage({
          text:
            "Journal entries synchronized · " +
            r.synced +
            ". Remaining · " +
            r.pending +
            ".",
        });
      }
    } catch (e) {
      setMessage({ text: e.message, error: true });
    } finally {
      setBusy(false);
      setRevision((n) => n + 1);
    }
  }
  return (
    <>
      <Panel title="Local request recorder" icon={Radio}>
        <div className="fields">
          <p>
            Record a voluntary test attempt from this browser to a campus lab
            endpoint. The journal retains the attempt identifier, time and
            service until synchronization.
          </p>
          <div className="edition-filters">
            <label>
              Test service
              <select
                value={selected || ""}
                disabled={busy}
                onChange={(e) => setService(e.target.value)}
              >
                {data.services.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Connection condition
              <select
                value={delivery}
                disabled={busy}
                onChange={(e) => setDelivery(e.target.value)}
              >
                <option value="connected">Reachable local endpoint</option>
                <option value="disconnected">
                  Simulated disconnection · journal only
                </option>
              </select>
            </label>
            <button
              className="primary"
              disabled={busy || !selected}
              onClick={() => run("attempt")}
            >
              <Send size={15} />
              Record test attempt
            </button>
          </div>
          <div className="record-row">
            <div>
              <strong>Browser journal</strong>
              <small>
                {pending == null
                  ? "Pending count unavailable"
                  : pending + " pending synchronization"}
              </small>
            </div>
            <button
              className="secondary"
              disabled={busy}
              onClick={() => run("sync")}
            >
              <Upload size={14} />
              Synchronize receipts
            </button>
          </div>
          {message && (
            <p
              role={message.error ? "alert" : "status"}
              className={"notice " + (message.error ? "error" : "success")}
            >
              {message.text}
            </p>
          )}
        </div>
      </Panel>
      <LoadState resource={resource}>
        {summary && (
          <>
            <div className="edition-stat-grid">
              <Stat
                name="Matched receipts"
                value={measure(summary.counts?.matched)}
                icon={Link}
                detail="Client and server recorded"
              />
              <Stat
                name="Client only"
                value={measure(summary.counts?.client_only)}
                icon={Unplug}
                detail="No matching server receipt"
                color="amber"
              />
              <Stat
                name="Server only"
                value={measure(summary.counts?.server_only)}
                icon={Radio}
                detail="Client record unavailable"
                color="blue"
              />
              <Stat
                name="Intent debt"
                value={measure(summary.intent_debt)}
                icon={Activity}
                detail="Criticality-weighted unresolved attempts"
              />
            </div>
            <Panel
              title="Reconciliation results"
              icon={Archive}
              aside={
                <span className="small">
                  {summary.retention_days}-day retention
                </span>
              }
            >
              <div className="receipt-filter">
                <label>Receipt category
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="">All categories</option>
                    {["matched", "client_only", "server_only", "incomplete"].map((key) =>
                      <option key={key} value={key}>{titleCase(key)}</option>)}
                  </select>
                </label>
                <small>{attempts.length} of {summary.latest?.length || 0} recent records</small>
              </div>
              {attempts.length ? (
                <EvidenceTable
                  headers={[
                    "Attempt ID",
                    "Category",
                    "Client time",
                    "Server time",
                    "Evidence quality",
                  ]}
                  rows={attempts.map((a) => [
                    <span className="edition-scroll-id">{a.attempt_id}</span>,
                    <Badge value={a.category} />,
                    fmtDate(a.client_at),
                    fmtDate(a.server_at),
                    a.quality_note,
                  ])}
                />
              ) : (
                <Empty>{category ? "No recent receipts match this category." : "No reconciled records for this service."}</Empty>
              )}
              <div className="pad">
                <KeyValue name="Incomplete evidence">
                  {measure(summary.counts?.incomplete)}
                </KeyValue>
                <KeyValue name="Statistically estimated demand">
                  {summary.estimated_invisible_demand == null
                    ? "Unestimated"
                    : measure(summary.estimated_invisible_demand)}
                </KeyValue>
                <p>{summary.interpretation}</p>
                <button
                  className="secondary"
                  onClick={() =>
                    downloadEvidence(
                      "sentravyon-reconciliation-" + selected,
                      summary,
                    )
                  }
                >
                  <Download size={15} />
                  Export reconciliation
                </button>
              </div>
            </Panel>
          </>
        )}
      </LoadState>
    </>
  );
}

const transforms = {
  topology_relabel: "Relabel equivalent topology nodes",
  row_order: "Reorder inventory rows",
  display_alias: "Change display aliases",
};
export function MirrorPage({ data, mutate, busy }) {
  const selection = useEvidenceSelection(data.observations);
  const [transform, setTransform] = useState("topology_relabel"),
    [seed, setSeed] = useState("17");
  const [selected, setSelected] = useState(null),
    [revision, setRevision] = useState(0),
    [inspectError, setInspectError] = useState("");
  const [inspecting, setInspecting] = useState(false);
  const [replay, setReplay] = useState(null);
  const history = useResource("same-net/history", revision);
  const cert = selected;
  async function audit(e) {
    e.preventDefault();
    setInspectError("");
    setReplay(null);
    const c = await mutate(
      "same-net/audit",
      "POST",
      {
        observation_id: selection.selected.id,
        transformation: transform,
        seed: Number(seed),
      },
      "Semantic audit recorded.",
      false,
    );
    if (c) {
      setSelected(c);
      setRevision((n) => n + 1);
    }
  }
  async function inspect(id) {
    setInspecting(true);
    setInspectError("");
    setReplay(null);
    try {
      setSelected(await api("same-net/certificates/" + encodeURIComponent(id)));
    } catch (e) {
      setInspectError(e.message);
    } finally {
      setInspecting(false);
    }
  }
  async function replayCertificate() {
    setInspecting(true);
    setInspectError("");
    setReplay(null);
    try {
      const result = await api("same-net/certificates/" + encodeURIComponent(cert.certificate_id) + "/replay", "POST");
      setReplay(result);
      setRevision((n) => n + 1);
    } catch (error) {
      setInspectError(error.message);
    } finally {
      setInspecting(false);
    }
  }
  return (
    <>
      <Panel title="Semantic mirror experiment" icon={Fingerprint}>
        <form className="fields" onSubmit={audit}>
          <div className="edition-filters">
            <EvidencePicker selection={selection} disabled={busy} />
            <label>
              Transformation
              <select
                value={transform}
                onChange={(e) => setTransform(e.target.value)}
              >
                {Object.entries(transforms).map(([id, name]) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Mirror seed
              <input
                type="number"
                min="0"
                max="2147483647"
                required
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
              />
            </label>
            <button
              className="primary"
              disabled={busy || inspecting || !selection.selected}
            >
              <Fingerprint size={15} />
              Run semantic audit
            </button>
          </div>
        </form>
      </Panel>
      {inspectError && (
        <p role="alert" className="notice error">
          {inspectError}
        </p>
      )}
      {cert && (
        <Panel
          title="Decision certificate"
          icon={ShieldCheck}
          aside={<Badge value={cert.outcome} />}
        >
          <div className="pad">
            <KeyValue name="Certificate">{cert.certificate_id}</KeyValue>
            <KeyValue name="Observation">#{cert.observation_id}</KeyValue>
            <KeyValue name="Transformation">
              {transforms[cert.transformation] ||
                titleCase(cert.transformation)}
            </KeyValue>
            <KeyValue name="Model version">
              {valueText(cert.model_version)}
            </KeyValue>
            <KeyValue name="Policy version">
              {valueText(cert.policy_version)}
            </KeyValue>
            <p>{cert.reason}</p>
            <RawEvidence
              value={cert.contract}
              label="View equivalence contract"
            />
            {cert.discrepancies?.length > 0 && (
              <EvidenceTable
                headers={["Field", "Original", "Mirrored"]}
                rows={cert.discrepancies.map((d) => [
                  d.field,
                  valueText(d.original),
                  valueText(d.mirrored),
                ])}
              />
            )}
            <div className="grid-2">
              <RawEvidence
                value={cert.original_output}
                label="Original decision"
              />
              <RawEvidence
                value={cert.mirrored_output}
                label="Aligned mirror decision"
              />
            </div>
            <div className="action-group">
              <button className="primary" disabled={busy || inspecting} onClick={replayCertificate}>
                <Fingerprint size={15} /> Replay certificate
              </button>
              <button
                className="secondary"
                onClick={() =>
                  downloadEvidence(
                    "sentravyon-certificate-" + cert.certificate_id,
                    cert,
                  )
                }
              >
                <Download size={15} />
                Export certificate
              </button>
            </div>
            {replay && <div className="inset spaced" role="status">
              <strong>{replay.identical ? "Replay matches the saved certificate" : "Replay produced a different certificate"}</strong>
              <p>{replay.certificate?.reason}</p>
              {!replay.identical && replay.certificate &&
                <button className="text-link" onClick={() => inspect(replay.certificate.certificate_id)}>Inspect replay result</button>}
            </div>}
          </div>
        </Panel>
      )}
      <Panel title="Audit history" icon={History}>
        <LoadState resource={history}>
          {history.data?.certificates?.length ? (
            <EvidenceTable
              headers={[
                "Certificate",
                "Observation",
                "Transformation",
                "Outcome",
                "Details",
              ]}
              rows={history.data.certificates.map((c) => [
                <span className="edition-scroll-id">{c.certificate_id}</span>,
                "#" + c.observation_id,
                titleCase(c.transformation),
                <Badge value={c.outcome} />,
                <button
                  className="text-link"
                  disabled={busy || inspecting}
                  onClick={() => inspect(c.certificate_id)}
                >
                  Inspect certificate
                </button>,
              ])}
            />
          ) : (
            <Empty>No semantic audits saved yet.</Empty>
          )}
        </LoadState>
      </Panel>
    </>
  );
}
