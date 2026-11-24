# SENTRAVYON technical report

**An Explainable, Self-Auditing, Predictive Network Intelligence Framework with Digital-Twin-Assisted Recovery and Resilience Assurance**

SENTRAVYON, NETSAVIOUR X ki research edition hai. Is upgrade mein observation se diagnosis, diagnostic experiment, recovery comparison, semantic audit, administrator approval aur verified virtual repair aik hi application mein jure hain. Yeh report implemented behavior, reproducible experiments aur supported research claims samjhati hai. Final release ke executed test counts aur packaging checks [verification report](VERIFICATION.md) mein hain.

## A · Repository audit aur research problem

Checkpoint `c3dad3e` par Python FastAPI backend, React/Vite frontend, SQLite migrations 001–003, local cookie authentication, campus graph, incident history, time-based event matching, criticality, flow classifier, timed fault forecasting aur virtual recovery pehle se available thay. Security model four flow features par standardized logistic regression tha. Fault model ke independently trained 30/60-second calibrated forests, XAI aur Windows offline launcher bhi maujood thay. [Pre-implementation inventory](SENTRAVYON-INVENTORY.md)

Advance warning ya high diagnostic score apne aap recovery ki validity establish nahin karta. Observation purani ho sakti hai, flags topology se conflict kar sakte hain, aur foran successful action aglay fault ke liye kam options chhor sakta hai. SENTRAVYON ka research sawal yeh hai ke explicitly recorded evidence checks aur bounded experiments se in decisions ko kis had tak improve kiya ja sakta hai.

Upgrade ke liye tag `checkpoint-before-sentravyon` aur consistent database backup banaye gaye. Existing module names, identifiers, original endpoints aur saved evidence ko source of record rakha gaya. Naya frontend branding research edition dikhata hai. Independent external traffic feed, Mininet deployment aur independent campus ground-truth dataset repository mein available nahin thay.

## B · Implemented features aur requirements

Application saved observation ki topology par multiple hypotheses compare karti hai. APRE measured virtual probe outcomes se uncertainty update karta hai. ContraMind supporting aur conflicting evidence ke saath diagnosis accept, revise ya withhold karta hai. RISE har candidate ke baad defined additional failures aur available follow-up repairs calculate karta hai. SAME-NET declared transformations ke baad real decision pipeline dobara chalata hai. GHOST-SIGNAL voluntary client attempts aur separately stamped local server receipts reconcile karta hai. SVRDP approval aur execution par evidence dependencies dobara check karta hai.

Functional requirements mein protected read/write APIs, immutable observation references, consistent identifiers, repeatable seeded trials, allowlisted recovery, explicit administrator approval, persistence aur failed-operation reporting shamil hain. Runtime loops bounded hain. Five graph actions, maximum five diagnostic probes, bounded second-failure scenarios, maximum 100 receipts per synchronization request aur asynchronous research jobs resource use control karte hain. Loading, error aur unavailable-evidence states dashboard par dikhte hain.

Technology existing stack ke mutabiq hai. FastAPI aur Pydantic request validation aur authentication reuse karte hain. SQLite local transactions aur portable setup deta hai. Existing graph traversal campus connectivity measure karta hai. React ki existing design aur hash routes mein panels add huay. Runtime JSON estimators aur standard-library calculations use karta hai. Research training scikit-learn, NumPy aur SciPy use karti hai. Model attribution, hypothesis testing aur decision validity ke methods aur prior art ki dated comparison [research review](SENTRAVYON-PRIOR-ART.md) mein hai.

```mermaid
flowchart TD
    L[Simulated windows and ordered lab runs] --> O[Validated observation and saved topology]
    F[Voluntary aggregate flow summaries] --> R[Model reliability and metadata analysis]
    O --> M[Security model, fault forecast and XAI]
    M --> I[Event context, incident and priority]
    I --> C[ContraMind competing explanations]
    C --> A[APRE measured diagnostic probes]
    A --> D[Independent recovery candidate trials]
    D --> S[RISE second-failure evaluation]
    O --> N[SAME-NET decision certificate]
    J[Browser attempt journal and local server receipts] --> G[GHOST-SIGNAL reconciliation]
    S --> V[SVRDP admissibility and evidence expiry]
    N --> V
    G --> V
    V --> H[Administrator approval]
    H --> E[Execute and verify in the isolated graph]
    E --> B[Audited rollback]
    E --> DB[(Incident, recovery and certificate history)]
    DB --> UI[Existing dashboard and research export]
    R --> UI
```

## C · Modified source files

| Files | Implemented responsibility |
|---|---|
| `backend/main.py`, `campus.py`, `recovery.py` | New routers, wall-clock collection time, shared assurance on existing recovery endpoints and linked history |
| `backend/http_security.py`, `backend/main.py`, `tests/test_http_security.py` | Bounded API requests, browser-origin and host checks, local endpoint documentation, private validation errors and seven dedicated security regressions |
| `backend/assurance.py`, `assurance_routes.py` | Stored decisions, dependency fingerprints, expiry, administrator gate and research APIs |
| `backend/assurance_graph.py`, `assurance_policy.json`, `assurance_graph_study.py` | ContraMind, APRE, RISE and paired B/C/D experiments |
| `backend/mirror.py`, `receipts.py`, `receipts_routes.py` | Semantic contracts, replay certificates, receipt retention, reconciliation and protected endpoints |
| `backend/evidence_study.py`, `evidence_report.json` | Reproducible E/F experiments and measured results |
| `backend/reliability.py`, `reliability_study.py`, `reliability_reference.json`, `monitoring_policy.json` | Submitted flow evidence, robust-distance anomaly reference, drift, performance, device evidence and EdgeMind study |
| `backend/model_registry.py`, `backend/ml/engine.py` | Validated security-model selection, atomic release history, rollback and active artifact loading |
| `backend/edition_study.py`, `sentravyon_results.json` | A–G and EdgeMind study assembly, background execution, cancellation and results |
| `backend/migrations/004_assurance.sql`, `005_receipts.sql`, `006_research_jobs.sql` | Additive relational records for the research edition |
| `frontend/src/assurance-view.jsx`, `evidence-view.jsx`, `edition-report.jsx`, `edition-tools.jsx`, `edition.css` | Decision, receipt, audit, reliability and study interfaces |
| `frontend/src/receipt-journal.js` | IndexedDB journal, local HMAC integrity check, retryable synchronization |
| Existing frontend shell, `frontend/src/workspace.jsx`, visual components, source metadata and compiled `frontend/dist` | Edition branding, incident worklist, navigation, recovery connections and shipped browser assets |
| `tests/test_assurance_graph.py`, `test_receipts_mirror.py`, `test_model_registry.py`, `test_sentravyon_workflow.py` | Added algorithm, authorization, persistence, lifecycle and integration checks |
| `frontend/e2e/assurance.cjs` and existing browser regression | Edition workflow and preservation checks against the real local server |
| README and `docs/SENTRAVYON-*.md` | Installation, requirements, algorithm specifications, results, prior art and viva material |

## D · Database and shared data contracts

Har observation ka apna saved record aur topology snapshot hai. Naye records usi observation aur recovery run se link hotay hain, is liye dashboard ka faisla aur us ka audit aik doosray se milaya ja sakta hai.

Migration 004 adds `assurance_decisions`, keyed to an existing recovery run and observation. It records dependency fingerprint, expiry, stage, reason and full report. `flow_evidence` stores source, service, observed/submitted times, exact four-feature summaries, prediction, anomaly assessment and optional administrator label. Unique service/source/time keys make repeated identical submissions idempotent.

Migration 005 adds `ghost_attempts` with UUID, service, actor and minimal receipt times. Client and server sides can arrive in either order. It also adds `same_net_certificates`, with original observation, actor, transformation, outcome and replayable JSON. Migration 006 adds persisted research-job status, phase, cancellation and result. Returning to the research page retrieves the administrator's latest saved job and restores its displayed mode, status and completed result. Existing incident/recovery/audit tables provide the shared history. The model registry maintains a separate operator-local SQLite artifact store and transition history. [Model registry contract](SENTRAVYON-MODEL-REGISTRY.md)

Observation `timestamp` is the measured or virtual timeline time. New `collected_at` is wall-clock collection time, used when checking freshness. Existing observations fall back to their saved timestamp. UTC offsets, service references, schema bounds and JSON structure are validated. A recommendation records security and fault model identity, source observation, topology/inventory and policy/code fingerprints. GHOST-SIGNAL evidence is contextual when present. Missing receipt evidence does not independently block an otherwise supported graph repair.

For an upgrade, stop the local app and copy the entire `runtime` directory to a new backup directory before first start. Startup applies numbered migrations in order under a database write transaction. To return to the prior release, stop the app, archive the new runtime, and restore the complete pre-upgrade database with its matching source checkpoint. Running old code against a newer schema is rejected. Keep the backup's database and any WAL companions together. An SQLite backup API snapshot is also suitable for a live consistent copy. The release archive excludes personal runtime data.

## E · Models, training and reliability

Security model poochta hai ke is waqt flow suspicious hai ya nahin. Forecast model poochta hai ke aglay 30 ya 60 simulated seconds mein defined outage ka imkaan kitna hai. Dono ke targets aur test sets alag hain; aik ka score doosray ki accuracy nahin samjha ja sakta.

The shipped threat classifier uses flows per second, failed-connection fraction, distinct destination count and mean bytes per flow. Existing transforms, supported bounds, model hash and separate training/validation/test day groups remain part of the model contract. Held-out synthetic test data contains 864 windows. B and event-aware C have security recall 88.19% and F1 0.9088. Context reduces unnecessary alerts in 268 quiet/expected-load windows from 144 to 40, while unplanned-load identification falls from 19/20 to 15/20. [Security model card](../backend/ml/README.md)

The fault models use four consecutive 10-second windows. Mean latency, mean loss and their trends predict an actual future portal link/server outage within 30 or 60 simulated seconds. Independent run groups separate training, model selection, calibration, warning threshold choice and testing. Thirty-second precision/recall are 24.87%/71.01%, and 60-second precision/recall are 36.51%/63.77%. Both warn on 17 of 23 outage runs and miss six. Median correct-warning lead times are 30 and 60 seconds. Calibration and threshold semantics are visible in the UI. [Forecast methodology and full metrics](../backend/ml/forecast/README.md)

Behavioral anomaly scoring is a separately fitted robust-distance reference. The largest transformed-feature deviation from an ordinary-flow median, normalized by interquartile range, is compared with threshold 3.0992. Its artifact records 604 reference-training windows and a held-out 864-window test. It flags 191 windows overall and one of 268 reference-like windows. This detector measures unusual metadata relative to that reference. Its output remains distinct from the supervised security label.

DriftShield computes population stability index on comparable windows from the latest source/service pair. Default minimum is 30 windows and the review threshold is 0.25. Performance monitoring requires administrator labels, both classes, matching active model and at least 30 windows before declaring a reference comparison. It reports confusion counts, F1 and Brier score. Collector evidence becomes stale after 300 seconds. Empty submitted evidence reports unavailable. TrustMesh uses current and recent simulated availability over eight readings to produce a transparent review score.

ShadowSense accepts authorized encrypted-flow metadata using the same explicit four-feature contract. Content inspection, decryption, packet capture and continuous sensors require additional integrations. The included voluntary form submits an aggregate observation. Its source labels retain the distinction between authorized general summaries and encrypted-flow summaries.

EdgeMind trains three simulated organizations with non-identical class distributions and aggregates logistic parameters over eight rounds with three local epochs. The held-out F1 is 0.9117 for federation and 0.9104 for the pooled control. Local-only F1 values range from 0.7027 to 0.9130. It runs in one process and supplies no differential-privacy or secure-aggregation guarantees.

The security-model registry validates JSON/schema, paired hashes and disjoint group declarations, then compares a candidate and active reference on 384 reserved synthetic windows. Explicit promotion is allowed only after acceptance. Model rollback restores the previous selected pair. Restart the server after a model selection change. Repeatedly tuning against the same reserved sample introduces selection bias. Follow the [registry procedures and tests](SENTRAVYON-MODEL-REGISTRY.md).

## F · Research algorithms and decision logic

Is pipeline mein pehle saboot aur mukhtalif wajahen compare hoti hain, phir mehdood diagnostic tests chaltay hain. Repair select karne se pehle aglay fault ka asar aur decision ki semantic consistency check hoti hai. Aakhir mein administrator ki approval aur execution ke waqt dobara validation hoti hai.

**ContraMind.** Structural hypotheses cover primary link, application server, student-client outage and absence of those faults. Evidence includes recorded component availability, conflicting flags and actual diagnostic probe outcomes. Each hypothesis retains support, contradiction, relevance and source. An inconsistent sensor/topology pair, multiple unsupported failures, missing data or an unresolved hypothesis can withhold action. A revised leading hypothesis records the change explicitly.

**APRE.** A normalized prior includes a configurable vote for the earlier leading hypothesis. Five supported probes measure service reachability, primary-link state, host state, student state or all client/service paths. Hypothetical graph worlds give possible outcomes. Utility equals expected entropy reduction in bits minus `0.08 × configured cost`. Each selected probe runs against the recorded graph, updates hypothesis weights and reduces remaining uncertainty. Stopping reasons include sufficient evidence, exhausted budget, insufficient utility and an observation outside the modeled fault family. Default budget is three. [Full graph specification](SENTRAVYON-GRAPH.md)

**RISE.** Each eligible immediate repair receives the same applicable additional failures, chosen from backup, primary, uplink, server, student, WAN and access components that were initially available. Equal configured scenario weights express test importance. Each second fault receives up to one follow-up action within two cost units. A scenario succeeds when critical paths can be restored under that bound. RISE averages weighted scenario success and compares it with the administrator's floor. Defaults use 0.5. Research comparison D uses 0.65. Measured initial availability, remaining options, action cost and scenario outcomes accompany the recommendation.

**UAR / GHOST-SIGNAL.** A voluntary browser journal stores a UUID, service and claimed time before dispatching a local test request. The server stamps its own receipt. Synchronization joins by UUID/service, accepts identical retries and rejects conflicting scope or changed synchronized claims. Seven-day retention, clock-envelope checks, capacity bounds and HMAC-protected local entries support evidence quality. Output categories are matched, client-only, server-only and incomplete. Intent debt sums current criticality weights for client-only claims. Estimated invisible demand remains null. [Receipt contract](SENTRAVYON-EVIDENCE.md)

**SEDC / SAME-NET.** Permitted transforms reorder graph rows, change device display names or consistently relabel irrelevant topology identifiers. Reserved action identifiers, service identities, features, roles, policies and adjacency keep their meaning. The engine validates inverse equivalence, reruns the installed classifier, event assessment, diagnosis and candidate ranking, aligns outputs and records differences. Certificates pin input, topology, model, history and policy/code fingerprints. Reproduction reuses captured history. Greedy alias deletion can reduce a detected counterexample. Temporal forecasts remain fixed saved context in this single-observation contract.

**SVRDP.** Observation validation and incident linkage feed ContraMind/APRE, independent candidate trials, RISE and the applicable mirror contract. Evidence from GHOST-SIGNAL accompanies the decision. Supported admissible actions are ranked using the existing recovery scores. The administrator chooses, approves and separately executes an action. Execution recomputes graph outcomes and verifies improvement. Latest qualifying technical incidents can close, and rollback restores the saved graph and applicable previous case state. Expiry and dependency checks run atomically with approval/execution. New collection uses a fifteen-minute source-age bound and tickets have a fifteen-minute approval interval. Newer same-stream evidence or changed inventory, model or policy invalidates a ticket.

## G · Simulation scope and experimental design

Digital twin is project ka virtual campus graph hai. Kisi action ka nateeja graph ki asal reachability calculation se nikalta hai. Is nateeje ko real campus ki speed, packet loss ya recovery time ka measurement nahin kehna chahiye.

The digital twin represents three client roles, access/core switches, application server, Internet endpoint, service dependencies and a standby path. Outcomes are graph reachability and weighted service/path availability. It measures five allowlisted alternatives on independent copies of one baseline. Restoring a link, enabling the standby route, restoring the application host and reconnecting a client are supported graph changes. Deferral preserves the baseline.

B/C/D use the first reading from each held-out episode, 216 observations across synthetic days 54–71. There are 33 single structural faults and 183 other cases. Using one reading per episode limits repeated-window duplication in this study. Comparisons share initial graphs and failures. E specifies missing receipt patterns before evaluation. F uses nine scenarios, three seeds and three contracts, plus separately labeled planted-dependence controls. G pairs fresh and superseded evidence across the immediate baseline and integrated gate. The saved report records runtime/platform, seeds, source and elapsed processing time. [Machine-readable results](../backend/sentravyon_results.json)

The graph has no packet queue, real restart process, routing convergence or application login transaction model. Post-repair RTT, loss, throughput and production MTTR are unavailable. Computation duration is the local graph calculation time. Linux Mininet is a possible later emulator adapter with explicit mapping of units, dependencies and fault semantics.

## H · Measured research results

Neechay sirf saved experiments ke measured counts hain. Jahan do methods barabar aaye, woh barabari bhi report ki gayi hai. Faida aur us ki cost dono dekhna zaroori hai, khas taur par RISE mein zyada survivability ke saath action cost bhi barhi.

| Experiment | Executed result | Interpretation |
|---|---|---|
| A · Prediction | Security and forecast metrics in section E | Synthetic generalization and calibrated score behavior require independent data |
| B · Contradiction | Both clean rankers top-1 33/33. Deliberately wrong initial leads improve from 0/33 to 33/33 after challenge. All 33 contradictory-flag trials withhold change | Corrects constructed errors when graph state supplies discriminating evidence |
| C · APRE | Adaptive and fixed each identify 216/216 with 242 probes and 458 cost units. Random identifies 215/216 with 429 probes. Exhaustive identifies 216/216 with 1,080 probes | Adaptive matches the chosen fixed order on this topology |
| D · RISE | Initial repairs 33/33 for all policies. Complete second-stage recovery increases from 124/198 to 141/198. Initial cost increases from 58 to 92 | Both second-failure-aware and thresholded escrow choose the same actions here |
| E · UAR | Server sees 144/256 attempts. Receipt union sees 224/256, including 16 incomplete. Both sources miss 32 | Coverage depends on the specified receipt-availability pattern |
| F · SEDC | Clean mirrors 81/81 consistent. It detects 27/27 planted score dependencies and 27/27 planted recovery dependencies. Same-input repeat tests detect 0/54 | Deliberate controls establish sensitivity to those inserted dependencies |
| G · Integrated | Both repair 12/12 fresh structural cases. Baseline executes 12 repairs on superseded evidence, SVRDP executes zero. Total attempts are 32 per method | The gate changes stale-trial handling while preserving these fresh outcomes |
| EdgeMind | Federated F1 0.9117 and pooled-control F1 0.9104 across 864 held-out windows | Single-process non-IID demonstration with modest metric differences |

The saved JSON records its measurement time in `measured_at` and each applicable method's processing duration in `elapsed_ms`. Consult those fields in the exported run being evaluated. Hardware load changes wall time. Counts and deterministic outcomes can be compared separately from timing. The report exposes unsuccessful, blocked and deferred cases. There is no measured claim of universal superiority, deployment accuracy or worldwide novelty. [Detailed B/C/D](SENTRAVYON-GRAPH.md) · [Detailed E/F](SENTRAVYON-EVIDENCE.md) · [Prior art](SENTRAVYON-PRIOR-ART.md)

## I · Dashboard, APIs and operator controls

Naye panels existing application ke login, selected observations aur recovery history ko reuse kartay hain. Administrator aik observation se assurance report tak ja sakta hai, usi saved run par approval de sakta hai aur baad mein execution ya rollback ka record dekh sakta hai.

| Interface / API | Working use |
|---|---|
| Existing overview, topology, network health, security, ML predictions, event and critical-service pages | Stored simulator observations, forecasts, XAI, schedules and editable priorities |
| Overview incident worklist | Ranks loaded active incidents by priority, filters open/investigating cases, pages three rows at a time and opens the selected incident history |
| Decision assurance / `POST /api/assurance/evaluate` | Body contains observation ID, budget and minimum survivability. Tabs show ContraMind, APRE, RISE, certificate and receipt context |
| Existing `/api/recovery/{id}/approve`, `/execute`, `/rollback` | Same saved run and administrator workflow with assurance gates |
| GHOST-SIGNAL / `/api/ghost/probe`, `/sync`, `/summary` | Voluntary connected or locally withheld request attempt, synchronization and categories |
| SAME-NET / `/api/same-net/audit`, `/history`, `/certificates/{id}`, `/certificates/{id}/replay` | Choose observation/transform, compare decisions, inspect stored certificate and replay |
| Model reliability / `/api/assurance/reliability`, `/flows`, `/flows/{id}/label` | Source freshness, input submission, anomaly, drift, empirical labeled performance and TrustMesh evidence |
| Research reports / `GET /api/assurance/studies`, `POST /api/assurance/study-jobs` | Saved A–G outcomes, new background study and JSON export |
| Retained jobs / `GET /api/assurance/study-jobs/latest`, `GET /api/assurance/study-jobs/{id}`, `POST /api/assurance/study-jobs/{id}/cancel` | Restore the latest saved job on return, read progress/results and request cancellation |
| Incident memory and `/api/assurance/history` | Stored observation relationships, administrator history and past assurance records |
| Optional PhishSathi / `POST /api/assurance/message-review` | Voluntarily entered text receives local phrase-cue analysis when explicitly enabled |

`/docs` and `/redoc` serve an offline HTML method/path reference. `/openapi.json` provides exact request schemas. These public descriptions contain interface metadata; private operations require the local administrator's session. The HTTP boundary limits API write bodies to 128 KiB, validates supported record identifiers, rejects other browser origins and restricts script loading to the application's own origin. Validation failures omit arbitrary submitted keys and values. The [security audit](SECURITY-AUDIT.md) records the reviewed findings, fixes, checks and deployment scope.

Research jobs persist progress and allow cancellation at phase boundaries. Repeated start requests return the existing active job. A stalled job's heartbeat eventually marks it failed. Returning to the page restores the latest persisted job; it does not restart an interrupted worker. Lower-resource mode reduces the integrated comparison sample and keeps the same named methods. A completed job remains a saved historical result with its own mode and input fingerprint.

The shipped report fingerprint covers active security and forecast model identities, saved evaluations and anomaly reference, relevant study source files, decision implementation and graph/monitoring/recovery policies. `/api/assurance/studies` rejects a mismatched shipped report and requests regeneration plus restart. This comparison prevents a previous report from silently representing changed inputs. It is a reproducibility check within the local installation; an operator with write access can replace both source and evidence.

## J · Test summary and reproducibility

Unit tests chhoti logic verify kartay hain; integration tests database aur APIs ka mil kar kaam karna check kartay hain; browser checks user ke asal buttons aur screens chalate hain. Final release ki executed counts linked verification record mein di jati hain.

Algorithm tests cover hypothesis family, contradictions, APRE stops, information gain and RISE trial isolation. Receipt/mirror tests cover clock differences, duplicate synchronization, conflicting claims, retention, authentication, valid/invalid equivalence, planted dependencies, persistence and replay. Model registry tests cover empirically rejected candidates, malformed artifacts, disjoint groups, concurrent selection and rollback. Integration tests exercise the normal authenticated recovery entry points, freshness, model/policy changes, history, job lifecycle and old database compatibility.

Browser checks use the compiled application and a disposable SQLite database. They exercise administrator setup, forecast selection, receipt synchronization and integrity feedback, semantic audit, recovery approval, rollback, data history and mobile layouts. Final counts, actual failures corrected during verification, package installation and remaining warnings belong to the release [verification record](VERIFICATION.md). An upstream Starlette/HTTPX TestClient deprecation has appeared during test execution.

Seven dedicated tests in `tests/test_http_security.py` cover every private operation's authentication, local-script and framing policy, host/origin rejection, fixed-length and streamed body limits, private validation output, record-ID bounds, and session expiry/revocation/throttling. The focused security/API run recorded 15 passing tests. Its scope, the reviewed endpoint inventory, dependency checks and findings are documented in the [security audit](SECURITY-AUDIT.md). Consult the final verification record for the complete release suite and browser checks of the worklist and retained jobs.

## K · Known limitations and implementation status

Yeh local research implementation chalti hai, lekin real campus deployment ki independent validation abhi baqi hai. Missing collector, unavailable external labels ya unsupported fault ko dashboard par evidence ki kami ke taur par samjha jata hai. In cheezon ko measured success mein shamil nahin kiya gaya.

The runnable research features are bounded by their declared observation and simulator contracts. Structural proof covers three fault families. Other causes can retain hypotheses while the gate requests more evidence. Graph survival excludes real routing/process semantics. Client claims establish recorded intent, and the recorder's receipt establishes arrival at that local endpoint. SAME-NET certifies specified relations and fields. External collectors, independent ground truth and broad metamorphic contracts require follow-up integration and evaluation.

Drift labels are administrator supplied. Models remain trained on synthetic campus examples. The implemented registry requires explicit operator promotion. PhishSathi is an optional local rule-based cue analyzer, with no language-model benchmark. Secure aggregation, differential privacy, production isolation, field recovery latency and multiple-organization deployment remain future research work.

The supported security boundary is a trusted laptop and one local administrator. First setup creates that administrator. Host file permissions protect the database and backups; separate database encryption and multi-user isolation are unavailable. Loopback HTTP uses a non-Secure session cookie for local sign-in. Public HTTPS deployment requires a separate infrastructure review and secure-cookie configuration. The audit does not establish protection against a compromised operating-system account or browser extension. Dependency advisory results apply to the exact versions and review date. The incident worklist ranks the currently loaded history and discloses when older cases are outside that subset; research cancellation is cooperative between phases.

Implementation and remaining dependency details appear in the appendix. Source reports, raw JSON and reproducible commands support inspection of every claimed measured outcome.

## L · Exact Windows execution and user manual

Rozmarrah demo ke liye Windows kit aur launcher kafi hain. Research training dobara chalana optional hai aur us ke dependencies pehli martaba download hotay hain. Viva ke liye alag database use karein taa ke purana kaam apni jagah mehfooz rahe.

Extract the Windows kit into a writable folder. Install 64-bit Python 3.12, then double-click `Start NETSAVIOUR X.cmd`. The launcher prepares its local environment with bundled wheels and serves the compiled dashboard. Default address is `http://127.0.0.1:8000`. First startup asks for a local administrator username and password of at least 12 characters.

PowerShell commands below run from the extracted project root.

```powershell
python launcher.py --port 8766 --no-browser
```

For a disposable viva database, set a new path before launching.

```powershell
$env:NETSAVIOUR_DB_PATH = Join-Path $PWD 'runtime\sentravyon-viva.sqlite3'
python launcher.py --port 8766
```

Optional message analysis can be enabled before startup with `$env:SENTRAVYON_MESSAGE_REVIEW = '1'`. Restart after changing environment configuration. Model promotion/rollback uses the operator CLI documented in [DriftShield procedures](SENTRAVYON-MODEL-REGISTRY.md).

The source/research setup requires dependency downloads the first time. Existing frozen models already support normal offline inference.

```powershell
python -m venv .research-env
.\.research-env\Scripts\python.exe -m pip install -r requirements-research.txt
.\.research-env\Scripts\python.exe -m backend.ml.train
.\.research-env\Scripts\python.exe -m backend.ml.forecast.train
.\.research-env\Scripts\python.exe -m backend.reliability_study
.\.research-env\Scripts\python.exe -m backend.recovery_study
.\.research-env\Scripts\python.exe -m backend.edition_study
.\.research-env\Scripts\python.exe -m pytest -q
```

Training updates saved artifacts. Preserve a source/artifact checkpoint before research comparisons, then restart the API after replacement. A shorter combined study uses `python -m backend.edition_study --reduced`, which writes `backend/sentravyon_results_reduced.json` by default. The full command writes `backend/sentravyon_results.json`. An explicit `--output` chooses another destination. Both reports record their modes, fingerprints and measurements. Regenerate the full report after changing a fingerprinted model, reference, study source or policy, then restart the application.

```powershell
cd frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
```

For live frontend development, run the API at port 8000 and `npm.cmd run dev` in the frontend directory. Vite proxies the API to the local backend. Browser test setup and commands are in [verification](VERIFICATION.md). Stop the launcher with Ctrl+C. Starting it again restores the selected database's saved history.

## M · Twenty-step FYP demonstration and presentation

Demo mein pehle normal behavior, phir forecast, actual virtual fault aur us ki evidence-based recovery dikhayein. Har screen par batayein ke input kahan se aaya, calculation kya thi aur kis surat mein system action rok deta hai.

1. Start the app with a disposable viva database and create its administrator.
2. Open Overview and identify the displayed simulation source. Inspect the incident worklist, its status filters, priority order and selected-case link.
3. Open Network topology and point to student, teacher, administrator, application host and standby path.
4. Run Normal activity, then Examination load. Explain the stored measurement and event context.
5. Add a matching elevated Examination Portal event and repeat Examination load.
6. Run Suspicious exam traffic and show its retained security-review outcome.
7. Open ML predictions, choose Primary link interruption, seed 42 and 30-second horizon.
8. Collect 24 windows, then three. At step 27, inspect the calculated risk, cutoff and signed contributions.
9. Collect one more window. Step 28 records the actual primary-link outage.
10. Follow the observation to Fault diagnosis and inspect affected services and competing causes.
11. Open Decision assurance, select that fresh observation, keep budget three and choose the survivability floor.
12. Click Evaluate decision and read ContraMind's evidence, contradictions and conclusion.
13. Open APRE and explain the selected probe, expected information gain, measured outcome and stop reason.
14. Open RISE and compare immediate gain, second-failure outcomes, remaining repair options and cost assumptions.
15. Open Certificate and receipts. Inspect the attached SAME-NET outcome and any available receipt context.
16. In GHOST-SIGNAL, record a connected test attempt, synchronize it, then record a simulated disconnected attempt and synchronize again. Explain matched and client-only evidence.
17. Return to the fresh supported assurance decision. Choose an admissible strategy and approve it.
18. Execute the approved twin action. Inspect verified path restoration, audit trail and incident outcome. Demonstrate rollback and restored baseline.
19. Open SAME-NET audits, evaluate a stored observation under a selected permitted transform and inspect its certificate. Model reliability shows freshness and optional aggregate-flow submission independently.
20. Open Research reports, inspect the saved comparative results and limitations, run a reduced study if needed, then leave and return to verify its retained status/result. Export its JSON for the evaluator.

Keep the fresh-recovery portion within the review interval. If it expires, collect a new observation and evaluate again. An expired or insufficient-evidence decision is an intended outcome worth showing. For a lower-resource laptop, use manual scenarios, the saved study results and one assurance run, then demonstrate research-job progress separately.

A presentation can follow the research problem, existing approaches, project contribution, architecture, models, evidence algorithms, practical demo, paired results and limitations. The strongest measured claims concern repeatable behavior on declared protocols, preserved fresh recoveries, handling superseded evidence, receipt coverage and detection of planted semantic discrepancies. The [prior-art matrix](SENTRAVYON-PRIOR-ART.md) provides dated sources and research-gap questions for viva discussion.

## Appendix · Final feature inventory and documentation map

| Requested capability | Implemented status | Verification or remaining scope |
|---|---|---|
| Monitoring, history, topology, event correlation, criticality | Existing and extended | Simulator and protected aggregate input, source freshness and archived history |
| Threat detection, predictive fault models and XAI | Existing and verified under synthetic protocols | Independent campus labels and external calibration remain pending |
| ContraMind, APRE and RISE | Implemented and studied | Finite structural family, configured probe costs and bounded secondary failures |
| GHOST-SIGNAL / UAR | Implemented and studied | Voluntary browser claims and local recorder. Both-source-missing demand remains unknown |
| SAME-NET / SEDC | Implemented and studied | Three supported contracts, deterministic pipeline replay and saved certificates |
| SVRDP, approval, execution, verification and rollback | Implemented and integrated | Current source, fingerprint and administrator gates on existing recovery routes |
| Historical memory | Existing and extended | Retrieval and evidence-based score adjustment. Retraining is explicit |
| DriftShield | Implemented for supported flow/model contract | PSI, labeled performance, validated operator model selection and rollback |
| ShadowSense | Implemented metadata input and assessment | Authorized aggregate summaries, with no automated encrypted-content collection |
| TrustMesh | Implemented availability-based review | Current and recent simulated device evidence, advisory policy |
| EdgeMind | Implemented optional local experiment | Three non-IID simulated sites. Additional privacy mechanisms remain pending |
| PhishSathi | Implemented optional phrase-cue analysis | Explicit enablement, voluntary text, no evaluated multilingual ML classifier |
| NetDoctor | Existing diagnosis reused | Ranked cause, observation evidence and checks shown in the original fault page |
| Incident worklist | Implemented | Priority ordering, status filters, paging and selected-case links over the loaded history |
| Research export and job control | Implemented | Fingerprinted reports, retained latest job/results, background phases, cancellation and repeat-start protection |
| Local HTTP and session security | Reviewed and hardened | Bounded bodies, local API reference, browser-origin checks, private errors, identifier bounds and dedicated security tests; trusted-laptop scope |
| Mininet, continuous authorized sensors, field validation | Blocked by external environment/data | Requires provisioned emulator or permissioned sensor/data integration |
| Additional operating systems and deployments | Partially implemented source portability | Windows x64 offline workflow is the release target |

| Required documentation deliverable | Location |
|---|---|
| 1 Architecture, 2 feature inventory, 3 requirements, 4 technology | Sections A/B and this appendix, pre-implementation inventory |
| 5 database schema, 6 APIs | Sections D/I and numbered SQL migrations |
| 7 ML methodology, 8 model evaluation | Sections E/H and the existing model cards |
| 9 Digital Twin | Section G and recovery experiment guide |
| 10 ContraMind, 11 APRE, 12 RISE | Section F and SENTRAVYON-GRAPH.md |
| 13 GHOST-SIGNAL, 14 SAME-NET | Section F and SENTRAVYON-EVIDENCE.md |
| 15 SVRDP | Section F, dependency gates and existing recovery lifecycle |
| 16 prior art, 17 experiment design | SENTRAVYON-PRIOR-ART.md and sections G/H |
| 18 tests | Section J, VERIFICATION.md and [security audit](SECURITY-AUDIT.md) |
| 19 user manual, 20 installation, 21 FYP demo | Sections L/M |
| 22 limitations/future work, 23 implementation status | Section K and final inventory above |
| 24 research results summary | Section H and backend/sentravyon_results.json |
