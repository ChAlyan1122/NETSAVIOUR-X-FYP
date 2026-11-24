import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  BarChart3,
  CalendarDays,
  CheckCircle2,
  ChevronRight,
  ChevronDown,
  ChevronsUp,
  CircleAlert,
  CircuitBoard,
  Cpu,
  Eye,
  EyeOff,
  GitBranch,
  History,
  LayoutDashboard,
  LockKeyhole,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  LogOut,
  Network,
  RefreshCw,
  Server,
  Settings2,
  ShieldHalf,
  Fingerprint,
  Radio,
  HeartPulse,
  Stethoscope,
  UserRound,
  X,
} from "lucide-react";
import "@fontsource/barlow/latin-400.css";
import "@fontsource/barlow/latin-500.css";
import "@fontsource/barlow/latin-600.css";
import "@fontsource/barlow/latin-700.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import { api, fmtTime, pages, scenarios } from "./data.js";
import {
  EvidencePage,
  Monitoring,
  Overview,
  TopologyPage,
} from "./workspace.jsx";
import { Events, Incidents, Predictions, Services } from "./intelligence.jsx";
import { Reports, Settings, Twin } from "./research.jsx";
import { AssurancePage } from "./assurance-view.jsx";
import { GhostPage, MirrorPage } from "./evidence-view.jsx";
import { ReliabilityPage } from "./edition-report.jsx";
import "./style.css";
import "./edition.css";
import "./shell.css";

const icons = {
  overview: LayoutDashboard,
  topology: Network,
  monitoring: Activity,
  security: ShieldHalf,
  predictions: Cpu,
  events: CalendarDays,
  services: Server,
  diagnosis: Stethoscope,
  incidents: History,
  twin: GitBranch,
  reports: BarChart3,
  assurance: GitBranch,
  receipts: Radio,
  mirrors: Fingerprint,
  reliability: HeartPulse,
  settings: Settings2,
};
const titles = {
  overview: "Network overview",
  topology: "Virtual network topology",
  monitoring: "Network health",
  security: "Security analysis",
  predictions: "Machine learning predictions",
  events: "Event-aware intelligence",
  services: "Critical services",
  diagnosis: "Fault diagnosis",
  incidents: "Incident memory",
  twin: "Digital twin simulation",
  reports: "Reports and analytics",
  assurance: "Decision assurance",
  receipts: "GHOST-SIGNAL",
  mirrors: "SAME-NET audit lab",
  reliability: "Model reliability",
  settings: "Administrator settings",
};
const descriptions = {
  overview: "Campus connectivity, service health and incident activity.",
  topology: "Inspect devices and connections in the simulated campus.",
  monitoring: "Inspect traffic, latency and packet loss across stored windows.",
  security:
    "Review suspicious patterns and the observations that support them.",
  predictions:
    "Forecast service faults and inspect the evidence behind model scores.",
  events: "Define when elevated traffic is expected for a campus service.",
  services: "Set the recovery order for campus services.",
  diagnosis: "Trace each assessment back to its symptoms and evidence.",
  incidents:
    "Review incident history, administrator actions and recovery outcomes.",
  twin: "Compare recovery strategies, approve a virtual change and verify its outcome.",
  reports:
    "Compare rules, context-free ML with health checks, and event-aware assessments.",
  assurance: "Challenge a diagnosis, select a diagnostic experiment and assess recovery after a second failure.",
  receipts: "Reconcile a local browser’s request attempts with receipts from the campus application.",
  mirrors: "Replay a decision under a permitted transformation and inspect its equivalence certificate.",
  reliability: "Review feature drift, evidence quality and the reliability of campus decisions.",
  settings: "Manage local console preferences and your session.",
};
function pageFromHash(hash) {
  const id = hash.slice(1).split("?")[0];
  return pages.some(([p]) => p === id) ? id : "overview";
}
function readPreference(name) {
  try { return localStorage.getItem(name); } catch { return null; }
}
function savePreference(name, value) {
  try { localStorage.setItem(name,value); } catch { /* Keep the preference for this tab. */ }
}
function Wordmark() {
  return (
    <span className="nsx-brand">
      <svg aria-hidden="true" viewBox="0 0 44 44" fill="none">
        <path d="M22 2 39.4 12v20L22 42 4.6 32V12Z" stroke="currentColor" strokeWidth="1.5"/>
        <path d="m11.5 28 5-14 11 14 4.5-14" stroke="currentColor" strokeWidth="3.3" strokeLinejoin="miter"/>
        <path d="M5 12 12 16M32 28l7 4" stroke="currentColor" opacity=".52"/>
      </svg>
      <span className="nsx-brand-type"><strong>NETSAVIOUR <b>X</b></strong><small>SENTRAVYON EDITION</small></span>
    </span>
  );
}

function CampusSchematic() {
  // A static architectural illustration. No marks encode measurements or device health.
  const nodes = [[72,146],[126,112],[180,146],[235,112],[290,146],[182,79],[236,45]];
  return (
    <svg className="nsx-schematic" viewBox="0 0 370 205" fill="none" aria-hidden="true">
      <defs>
        <pattern id="nsx-grid" width="36" height="22" patternUnits="userSpaceOnUse">
          <path d="M0 11 18 0l18 11-18 11Z" stroke="#416084" strokeWidth=".6"/>
        </pattern>
      </defs>
      <path fill="url(#nsx-grid)" d="m2 128 202-121 162 98-180 105Z" opacity=".42"/>
      <g stroke="#6a9cb6" strokeWidth="1.35">
        <path d="m72 146 54-34 54 34 55-34 55 34M126 112l56-33 53 33M182 79l54-34"/>
        <path d="m32 170 40-24m218 0 49 30" strokeDasharray="3 5"/>
      </g>
      {nodes.map(([x,y],i)=>(
        <g key={x + '-' + y} transform={'translate('+x+' '+y+')'}>
          <path d="m-14-2 14-8 14 8v10l-14 8-14-8Z" fill={i === 3 ? "#204d63" : "#172e49"} stroke={i === 3 ? "#72e3d3" : "#637b9d"}/>
          <path d="m-14-2 14 8 14-8M0 6v10" stroke={i === 3 ? "#72e3d3" : "#637b9d"}/>
          <path d="m-4-2 4-2.4L4-2 .1.5Z" fill={i===3?"#72e3d3":"#93afc6"}/>
        </g>
      ))}
    </svg>
  );
}

function Auth({ setup, onSuccess }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [show, setShow] = useState(false);
  const [caps, setCaps] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const submitting = useRef(false);
  async function submit(event) {
    event.preventDefault();
    if (submitting.current) return;
    const form = event.currentTarget;
    const { username, password } = Object.fromEntries(new FormData(form));
    const issues = {};
    if (!/^[a-zA-Z0-9_.-]{3,64}$/.test(username))
      issues.username = "Use 3–64 letters, numbers, periods, underscores or hyphens.";
    if (!password || (setup && password.length < 12) || password.length > 128)
      issues.password = setup ? "Use 12–128 characters for this password." : "Enter your password.";
    setFieldErrors(issues);
    setError("");
    const first = Object.keys(issues)[0];
    if (first) { form.elements.namedItem(first)?.focus(); return; }
    submitting.current = true;
    setBusy(true);
    try {
      await api(setup ? "setup" : "login", "POST", { username, password });
      await onSuccess();
    } catch (e) {
      setError(e.message);
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }
  function clearError(event) {
    const name = event.target.name;
    if (fieldErrors[name]) setFieldErrors(previous => ({...previous, [name]: undefined}));
    if (error) setError("");
  }
  const checkCaps = event => setCaps(event.getModifierState?.("CapsLock") === true);
  return (
    <main className="nsx-entry">
      <div className="nsx-entry-frame">
        <section className="nsx-entry-identity" aria-label="NETSAVIOUR X campus research console">
          <Wordmark/>
          <div className="nsx-entry-headline">
            <span className="nsx-kicker">Campus operations</span>
            <h1>Network<br/><em>intelligence.</em></h1>
            <p>Investigate observations, assess service health and verify recovery in the campus simulator.</p>
          </div>
          <CampusSchematic/>
        </section>
        <section className="nsx-entry-form" aria-labelledby="access-title">
          <div className="nsx-entry-icon"><LockKeyhole size={21}/></div>
          <div>
            <span className="nsx-kicker">Administrator access</span>
            <h2 id="access-title">{setup ? "Set up your console" : "Welcome back"}</h2>
            <p>{setup ? "Create the administrator account for this installation." : "Sign in to your local campus workspace."}</p>
          </div>
          <form onSubmit={submit} onChange={clearError} noValidate aria-busy={busy}>
            <div className="nsx-field">
              <label htmlFor="auth-username">Username</label>
              <input id="auth-username" name="username" autoComplete="username" autoCapitalize="none" spellCheck="false"
                placeholder="Username" minLength={3} maxLength={64} required
                aria-invalid={Boolean(fieldErrors.username)} aria-describedby={fieldErrors.username ? "name-error" : undefined}/>
              {fieldErrors.username && <small id="name-error" role="alert">{fieldErrors.username}</small>}
            </div>
            <div className="nsx-field">
              <label htmlFor="auth-password">Password</label>
              <div className="password">
                <input id="auth-password" name="password" type={show ? "text" : "password"} autoComplete={setup ? "new-password" : "current-password"}
                  placeholder="Password" required maxLength={128} minLength={setup ? 12 : 1}
                  onKeyDown={checkCaps} onKeyUp={checkCaps} onBlur={() => setCaps(false)}
                  aria-invalid={Boolean(fieldErrors.password)} aria-describedby={fieldErrors.password ? "password-error" : setup ? "password-help" : undefined}/>
                <button type="button" aria-label={show ? "Hide password" : "Show password"} aria-pressed={show} onClick={() => setShow(!show)}>
                  {show ? <EyeOff size={17}/> : <Eye size={17}/>}
                </button>
              </div>
              {fieldErrors.password ? <small id="password-error" role="alert">{fieldErrors.password}</small> :
                setup && <small id="password-help">Choose a password of 12–128 characters.</small>}
              {caps && <small className="nsx-caps" role="status"><ChevronsUp size={13}/> Caps Lock is on</small>}
            </div>
            {error && <div className="notice error" role="alert"><CircleAlert size={16}/>{error}</div>}
            <button className="primary nsx-enter" disabled={busy}>
              {busy ? "Connecting…" : setup ? "Create administrator" : "Sign in"}
              {busy ? <RefreshCw size={16} className="spin"/> : <ArrowRight size={16}/>}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}

function WorkspaceDialog({ title, close, children, className = "" }) {
  const dialog = useRef(null);
  useEffect(() => {
    const el = dialog.current;
    const trigger = document.activeElement;
    el.showModal();
    el.querySelector("[data-dialog-start]")?.focus();
    return () => {
      el.close();
      if (trigger instanceof HTMLElement && trigger.isConnected) trigger.focus({preventScroll:true});
    };
  }, []);
  return (
    <dialog className={"nsx-dialog " + className} aria-label={title} ref={dialog}
      onCancel={event => { event.preventDefault(); close(); }}
      onClick={event => { if (event.target === event.currentTarget) close(); }}>
      <div className="nsx-dialog-body">
        <div className="nsx-dialog-head"><h2>{title}</h2><button type="button" className="icon-btn" aria-label="Close dialog" onClick={close}><X size={17}/></button></div>
        {children}
      </div>
    </dialog>
  );
}

function WorkspaceSearch({ close, select }) {
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);
  const results = pages.filter(([,name,group]) => (name+" "+group).toLowerCase().includes(query.trim().toLowerCase()));
  return (
    <WorkspaceDialog title="Find a workspace" close={close} className="nsx-finder">
      <label className="nsx-finder-field"><Search size={17}/><input data-dialog-start type="search" aria-label="Search workspaces"
        placeholder="Search pages or groups" value={query} onChange={e => { setQuery(e.target.value); setIndex(0); }}
        role="combobox" aria-expanded="true" aria-controls="workspace-options" aria-autocomplete="list"
        aria-activedescendant={results[index] ? "workspace-result-"+results[index][0] : undefined}
        onKeyDown={e => {
          if (!results.length) return;
          if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            const next = (index + (e.key === "ArrowDown" ? 1 : -1) + results.length) % results.length;
            setIndex(next);
            document.getElementById("workspace-result-"+results[next][0])?.scrollIntoView({block:"nearest"});
          }
          if (e.key === "Enter") { e.preventDefault(); select(results[index][0]); }
        }}/></label>
      <div role="listbox" aria-label="Matching workspaces" id="workspace-options" className="nsx-results">
        {results.map(([id,name,group],i) => { const Icon=icons[id]; return (
          <button role="option" aria-selected={i===index} tabIndex={-1} key={id} id={"workspace-result-"+id} onClick={() => select(id)}>
            <Icon size={16}/><span>{name}</span><small>{group}</small>
          </button>
        ); })}
      </div>
      {!results.length && <p role="status">No matching workspaces.</p>}
    </WorkspaceDialog>
  );
}

function Shell() {
  const [status, setStatus] = useState(null),
    [initError, setInitError] = useState("");
  const [data, setData] = useState(null),
    [hash, setHash] = useState(() => location.hash),
    [busy, setBusy] = useState(false),
    [nav, setNav] = useState(false);
  const [feedback, setFeedback] = useState(null),
    [last, setLast] = useState(null),
    [auto, setAutoState] = useState(
      () => readPreference("nsx-refresh") !== "off",
    );
  const [compact, setCompact] = useState(() => readPreference("nsx-compact-nav") === "on");
  const [finder, setFinder] = useState(false);
  const [account, setAccount] = useState(false);
  const [leave, setLeave] = useState(null);
  const [syncing, setSyncing] = useState(false);
  const drafts = useRef(new Set());
  const route = useRef(hash);
  const menuTrigger = useRef(null);
  const rail = useRef(null);
  const accountBox = useRef(null);
  const mutationPending = useRef(false);
  const requestId = useRef(0),
    content = useRef(null);
  const page = pageFromHash(hash);
  const loadStatus = useCallback(async () => {
    setInitError("");
    try {
      setStatus(await api("status"));
    } catch (e) {
      setInitError(e.message);
    }
  }, []);
  const reset = useCallback(() => {
    requestId.current++;
    setStatus({ authenticated: false, setup_required: false });
    setData(null);
    setFeedback(null);
    drafts.current.clear();
    setNav(false);
    setAccount(false);
    setFinder(false);
    setLeave(null);
    setLast(null);
    setSyncing(false);
  }, []);
  const refresh = useCallback(async () => {
    const seq = ++requestId.current;
    setSyncing(true);
    try {
      const d = await api("dashboard");
      if (seq === requestId.current) {
        setData(d);
        setLast(new Date().toISOString());
        setInitError("");
      }
    } catch (e) {
      if (seq !== requestId.current) return;
      if (e.status === 401) reset();
      else setInitError(e.message);
    } finally {
      if (seq === requestId.current) setSyncing(false);
    }
  }, [reset]);
  useEffect(() => {
    loadStatus();
  }, [loadStatus]);
  useEffect(() => {
    if (!status?.authenticated) return;
    refresh();
    if (!auto) return;
    const timer = setInterval(refresh, 15000);
    return () => clearInterval(timer);
  }, [status?.authenticated, auto, refresh]);
  useEffect(() => {
    const change = () => {
      if (hasDrafts() && location.hash !== route.current) {
        const destination = location.hash;
        history.replaceState(history.state, "", location.pathname + location.search + route.current);
        setLeave({destination});
        return;
      }
      route.current = location.hash;
      setHash(route.current);
      setNav(false);
      setAccount(false);
      setFeedback(null);
      window.scrollTo(0, 0);
      requestAnimationFrame(() => content.current?.focus({ preventScroll: true }));
    };
    const saved = e => drafts.current.delete(e.target);
    const beforeUnload = e => {
      if (hasDrafts()) { e.preventDefault(); e.returnValue = ""; }
    };
    window.addEventListener("hashchange", change);
    window.addEventListener("beforeunload", beforeUnload);
    document.addEventListener("nsx:draft-saved", saved);
    return () => {
      window.removeEventListener("hashchange", change);
      window.removeEventListener("beforeunload", beforeUnload);
      document.removeEventListener("nsx:draft-saved", saved);
    };
  }, []);
  useEffect(() => {
    document.title = (status?.authenticated ? titles[page] : status?.setup_required ? "Administrator setup" : "Administrator access") + " · NETSAVIOUR X";
  }, [page, status]);
  useEffect(() => {
    if (!status?.authenticated) return;
    const shortcut = event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && !leave) {
        event.preventDefault();
        setAccount(false);
        setNav(false);
        setFinder(value => !value);
      }
    };
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, [status?.authenticated, leave]);
  useEffect(() => {
    if (!account) return;
    const outside = e => { if (!accountBox.current?.contains(e.target)) setAccount(false); };
    const escape = e => {
      if (e.key === "Escape") {
        setAccount(false);
        accountBox.current?.querySelector("button")?.focus();
      }
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [account]);
  useEffect(() => {
    if (!nav) return;
    const media = matchMedia("(max-width: 880px)");
    const resize = () => { if (!media.matches) setNav(false); };
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    rail.current?.querySelector(".nsx-drawer-close")?.focus();
    const keys = (e) => {
      if (e.key === "Escape") closeNav();
      if (e.key !== "Tab") return;
      const items = [...rail.current.querySelectorAll("a[href],button")].filter(el => el.getClientRects().length);
      const lastItem = items.at(-1), firstItem = items[0];
      if (e.shiftKey && document.activeElement === firstItem) { e.preventDefault(); lastItem?.focus(); }
      if (!e.shiftKey && document.activeElement === lastItem) { e.preventDefault(); firstItem?.focus(); }
    };
    media.addEventListener("change", resize);
    document.addEventListener("keydown", keys);
    return () => {
      document.body.style.overflow = previous;
      media.removeEventListener("change", resize);
      document.removeEventListener("keydown", keys);
    };
  }, [nav]);
  function closeNav() {
    setNav(false);
    requestAnimationFrame(() => menuTrigger.current?.focus());
  }
  function hasDrafts() {
    for (const form of drafts.current) if (!form.isConnected) drafts.current.delete(form);
    return drafts.current.size > 0;
  }
  useEffect(() => {
    if (!leave) return;
    // A navigation click can arrive after the server saved a form but before
    // the refreshed dashboard and form acknowledge that save in the browser.
    const finishSavedNavigation = () => {
      if (hasDrafts()) return;
      setLeave(null);
      if (leave.signOut) logout();
      else follow(leave.destination);
    };
    finishSavedNavigation();
    document.addEventListener("nsx:draft-saved", finishSavedNavigation);
    return () => document.removeEventListener("nsx:draft-saved", finishSavedNavigation);
  }, [leave]);
  function recordDraft(e) {
    const form = e.target.closest("form[data-protect-draft]");
    if (form) drafts.current.add(form);
  }
  function follow(destination) {
    setFinder(false);
    setAccount(false);
    if (destination !== location.hash && hasDrafts()) { setLeave({destination}); return; }
    setNav(false);
    if (location.hash !== destination) location.hash = destination;
    else requestAnimationFrame(() => content.current?.focus());
  }
  function guardLink(e) {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.altKey || e.shiftKey || e.metaKey) return;
    const link = e.target.closest('a[href^="#"]');
    if (!link || link.hash === "#main-content") return;
    if (hasDrafts() && link.hash !== location.hash) {
      e.preventDefault();
      e.stopPropagation();
      setLeave({destination:link.hash});
    }
  }
  async function mutate(path, method, body, message, reload = true) {
    if (mutationPending.current) return null;
    mutationPending.current = true;
    setBusy(true);
    setFeedback(null);
    try {
      const result = await api(path, method, body);
      if (reload) await refresh();
      setFeedback({ text: message, ok: true });
      return result;
    } catch (e) {
      if (e.status === 401) reset();
      else setFeedback({ text: e.message, ok: false });
      return null;
    } finally {
      mutationPending.current = false;
      setBusy(false);
    }
  }
  async function logout() {
    setBusy(true);
    try {
      await api("logout", "POST", {});
      reset();
      location.hash = "overview";
    } catch (e) {
      setFeedback({ ok: false, text: e.message });
    } finally {
      setBusy(false);
    }
  }
  const setAuto = (value) => {
    setAutoState(value);
    savePreference("nsx-refresh", value ? "on" : "off");
  };
  const run = (scenario) =>
    mutate(
      "simulate",
      "POST",
      { scenario },
      scenarios[scenario] + " observation saved.",
    );
  if (!status || (status.authenticated && !data))
    return (
      <main className="boot">
        <Wordmark />
        {initError ? (
          <>
            <p role="alert">Cannot reach the local API. {initError}</p>
            <button
              className="secondary"
              onClick={status?.authenticated ? refresh : loadStatus}
            >
              Try again
            </button>
          </>
        ) : (
          <div className="record-meta">
            <RefreshCw size={15} className="spin" /> Opening local console…
          </div>
        )}
      </main>
    );
  if (!status.authenticated)
    return <Auth setup={status.setup_required} onSuccess={loadStatus} />;
  const shared = { data, mutate, busy, run };
  const screens = {
    overview: <Overview {...shared} />,
    topology: <TopologyPage {...shared} />,
    monitoring: <Monitoring {...shared} />,
    security: <EvidencePage key="security" {...shared} security />,
    predictions: <Predictions {...shared} />,
    events: <Events {...shared} />,
    services: <Services {...shared} />,
    diagnosis: <EvidencePage key="diagnosis" {...shared} />,
    incidents: <Incidents {...shared} caseNumber={new URLSearchParams(hash.split("?")[1]).get("case")} />,
    twin: <Twin {...shared} />,
    reports: <Reports />,
    assurance: <AssurancePage {...shared} />,
    receipts: <GhostPage data={data} />,
    mirrors: <MirrorPage {...shared} />,
    reliability: <ReliabilityPage data={data} />,
    settings: (
      <Settings auto={auto} setAuto={setAuto} busy={busy} logout={logout} />
    ),
  };
  const current = pages.find(([id]) => id === page);
  const sourceLabel = page === "receipts" ? "Local attempt records" : page === "reliability" ? "Model evidence" : "Simulated telemetry";
  function requestLogout() {
    setAccount(false);
    if (hasDrafts()) setLeave({signOut:true});
    else logout();
  }
  return (
    <div className={"shell nsx-shell" + (compact ? " nsx-condensed" : "")}
      onClickCapture={guardLink} onChangeCapture={recordDraft}>
      <a href="#main-content" className="skip-link" onClick={e => { e.preventDefault(); content.current?.focus(); }}>Skip to content</a>
      {nav && <div className="scrim" aria-hidden="true" onClick={closeNav}/>}
      <aside id="nsx-navigation" className={"sidebar nsx-rail" + (nav ? " shown" : "")} ref={rail}
        role={nav ? "dialog" : undefined} aria-modal={nav || undefined} aria-label={nav ? "Workspace navigation" : undefined}>
        <div className="brand-wrap nsx-brand-wrap">
          <a href="#overview" aria-label="NETSAVIOUR X overview" title="NETSAVIOUR X overview"><Wordmark/></a>
          <button type="button" className="icon-btn nsx-drawer-close" aria-label="Close navigation" onClick={closeNav}><X size={18}/></button>
        </div>
        <nav aria-label="Console navigation" className="nsx-navigation">
          {[...new Set(pages.map((p) => p[2]))].map(group => (
            <div className="nav-group" key={group}>
              <div className="nav-label">{group}</div>
              {pages.filter(([, , g]) => g === group).map(([id, name]) => {
                const Icon = icons[id];
                return <a key={id} aria-current={id === page ? "page" : undefined}
                  aria-label={name} title={name} className={id === page ? "active" : ""} href={"#" + id}
                  onClick={e => { if (nav && !e.ctrlKey && !e.metaKey) { e.preventDefault(); follow("#"+id); } }}>
                  <Icon size={17} strokeWidth={1.7}/><span>{name}</span>
                </a>;
              })}
            </div>
          ))}
        </nav>
        <div className="nsx-sidebar-bottom">
          <button type="button" className="nsx-collapse" aria-expanded={!compact}
            aria-label={compact ? "Expand sidebar" : "Collapse sidebar"} title={compact ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => { savePreference("nsx-compact-nav", compact ? "off" : "on"); setCompact(!compact); }}>
            {compact ? <PanelLeftOpen size={17}/> : <PanelLeftClose size={17}/>}<span>Collapse sidebar</span>
          </button>
        </div>
      </aside>
      <div className="main-wrap" inert={nav || undefined}>
        <header className="topbar nsx-topbar">
          <div className="breadcrumbs nsx-crumb">
            <button className="mobile-menu" aria-label="Open navigation" aria-controls="nsx-navigation"
              ref={menuTrigger} aria-expanded={nav} onClick={() => setNav(true)}><Menu size={21}/></button>
            <CircuitBoard size={17} aria-hidden="true"/>
            <span className="nsx-crumb-root">Campus lab</span>
            <ChevronRight className="nsx-crumb-arrow" size={13} aria-hidden="true"/><b>{current[1]}</b>
          </div>
          <div className="nsx-top-actions">
            <button type="button" className="nsx-find" aria-label="Find a workspace" aria-haspopup="dialog" title="Find a workspace (Ctrl+K)"
              onClick={() => setFinder(true)}><Search size={16}/><span>Find workspace</span><kbd>⌘ / Ctrl K</kbd></button>
            <div className="source nsx-source"><span className="nsx-source-dot" aria-hidden="true"/>{sourceLabel}</div>
            <div className="nsx-account-box" ref={accountBox}>
              <button className="nsx-account-toggle" aria-label="Administrator session" title="Administrator session"
                aria-expanded={account} aria-controls="account-actions" onClick={() => setAccount(!account)}>
                <UserRound size={16}/><ChevronDown size={12} aria-hidden="true"/>
              </button>
              {account && <div id="account-actions" className="nsx-account-menu">
                <strong>Administrator</strong><small>Local workspace</small>
                <a href="#settings" onClick={() => setAccount(false)}><Settings2 size={15}/> Settings</a>
                <button type="button" disabled={busy} onClick={requestLogout}><LogOut size={15}/> Sign out</button>
              </div>}
            </div>
          </div>
        </header>
        <main className="content" id="main-content" tabIndex="-1" ref={content}>
          <header className="page-head nsx-page-head">
            <div><div className="nsx-kicker">{current[2]}</div><h1>{titles[page]}</h1><p>{descriptions[page]}</p></div>
            <div className="refresh nsx-sync"><span>Last synced<strong>{fmtTime(last)}</strong></span>
              <button type="button" className="icon-btn" aria-label="Refresh dashboard" title="Refresh dashboard" disabled={syncing} aria-busy={syncing} onClick={refresh}>
                <RefreshCw size={16} className={syncing ? "spin" : undefined}/></button>
            </div>
          </header>
          {initError && <div role="alert" className="notice error"><CircleAlert size={17}/> Refresh failed. Showing the last loaded records. {initError}</div>}
          {feedback && (
            <div role={feedback.ok ? "status" : "alert"} className={"notice " + (feedback.ok ? "success" : "error")}>
              {feedback.ok ? <CheckCircle2 size={17}/> : <CircleAlert size={17}/>}
              <span>{feedback.text}</span>
              <button aria-label="Dismiss message" onClick={() => setFeedback(null)}><X size={15}/></button>
            </div>
          )}
          <div key={page} className="nsx-route">{screens[page]}</div>
        </main>
      </div>
      {finder && <WorkspaceSearch close={() => setFinder(false)} select={id => follow("#" + id)}/>}
      {leave && <WorkspaceDialog title="Leave unsaved changes?" close={() => setLeave(null)}>
        <p>Your edits have not been saved. You can finish them here or discard them to continue.</p>
        <div className="nsx-dialog-actions">
          <button type="button" className="secondary" data-dialog-start onClick={() => setLeave(null)}>Keep editing</button>
          <button type="button" className="primary" onClick={() => {
            const request = leave;
            setLeave(null);
            drafts.current.clear();
            if (request.signOut) logout();
            else follow(request.destination);
          }}>Discard changes</button>
        </div>
      </WorkspaceDialog>}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<Shell />);
