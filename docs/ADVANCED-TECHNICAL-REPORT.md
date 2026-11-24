# NETSAVIOUR X • Advanced intelligence integration

**An Explainable, Event-Aware Machine Learning Framework for Predictive Network Security, Intelligent Fault Diagnosis, and Digital-Twin-Assisted Self-Healing**

BSIT FYP ke is phase mein existing application ke andar future outage forecasting, prediction explanations, correlated incidents aur approved virtual recovery integrate huay. Administrator aik hi incident mein measured reading, model ki warning, suspected component, historical evidence aur actual simulated action dekh sakta hai. Tamam measured results is release ki explicitly synthetic campus lab se hain.

## A · Existing project analysis

Upgrade se pehle source checkpoint `e36fabb` aur tag `checkpoint-before-intelligence-v2` tha. SQLite ki consistent backup copy bhi li gayi. Python FastAPI local backend hai, React/Vite existing frontend hai aur Python ka `sqlite3` module SQL migrations chalata hai. Koi ORM ya separate database server install karne ki zaroorat nahin. Campus graph mein student, teacher aur IT clients, access/core switches, application server, Internet gateway aur standby application link hain. Existing cookie-session authentication upgraded endpoints ko bhi protect karti hai.

| Audit status | Checkpoint par evidence | Upgrade mein faisla |
|---|---|---|
| Implemented and tested | Administrator sessions, 9 manual scenarios, persistence, graph, event scheduling, security classifier, A/B/C triage study aur legacy backup-path experiment | Existing routes, dashboard navigation, model, SQL data aur tests extend kiye |
| Implemented but unverified externally | Offline Zeek JSONL reader ki schema handling fixtures par tested thi. Independent campus captures par performance establish karna baqi tha | File-only replay ka scope wazeh rakha |
| Partially implemented | Symptom explanations, service priorities P1–P3 aur similar incidents thay. Har warning ka separate incident aur sirf backup preview available tha | Business criticality, traceable ranking, case membership aur multiple recovery alternatives add kiye |
| Missing | Timed fault labels, future-risk model, local feature contributions, approved action ki independent verification aur rollback | Existing collection, API, UI aur SQLite pipeline mein integrate kiye |
| Requires refactoring | Independent clicks ka clock forecast ke liye munasib nahin tha. Concurrent launch par migration version read aur write ko serialize karna zaroori tha | Separate timed run metadata aur transactional migration lock add kiye |

## B · System aur data pipeline

1. **Observation.** Manual simulator aik independent window deta hai. Timed lab mein aik run ki 48 ordered windows, har aik 10 simulated seconds ki, generate hoti hain. Ek hi campus ingestion function in dono sources ki reading save karta hai. Timed readings ka UTC timestamp run ke virtual clock se nikalta hai.
2. **Inference.** Four flow features existing security classifier ko jati hain. Alag forecast model isi timed run ki aakhri chaar readings se future service outage score karta hai. Unavailable model ya insufficient evidence ka explicit status milta hai.
3. **Context aur diagnosis.** Security score, health, matched event aur current topology ek hi observation ke snapshots mein save hote hain. Component ranking measured availability aur hypothetical graph repairs se nikalti hai. Agar isolated link restore karne par kai clients ki common service wapas mile, shared link ki ranking barhti hai. Latency/loss ke ambiguous case mein shared-path congestion aur application pressure dono investigation options reh sakte hain.
4. **Incident correlation.** Ek hi service/stream mein pichhli observation se linked, unresolved aur compatible alert 90-second default limit ke andar dobara aaye to existing incident mein evidence add hota hai. Repeated observations ko persistent status milta hai. Link/server/device flags mukhtalif hon to technical failures separate ho sakte hain. Timed run ki warning degradation aur phir fault mein evolve ho sakti hai. Historical lookup evidence points aur pehle ke recovery results deta hai.
5. **Priority.** Configured critical, high, medium aur low service weights default mein 8, 4, 2 aur 1 hain. Alert severity, unreachable weighted paths, current impairment, at-risk service, matched event, forecast aur persistence ke points ka breakdown incident par milta hai. Purani numeric priority API bhi supported hai.
6. **Recovery.** Same recorded topology ki alag copies par allowed actions ka asar measure hota hai. Operator evaluate, approve aur execute karta hai. Graph ko dobara measure kar ke outcome, before/after, actor aur time record hote hain. Latest eligible technical case verified full restoration par resolve ho sakta hai. Rollback baseline aur applicable case state restore karta hai.

**Case guard ke acceptance checks.** Recovery ki graph verification aur incident closure alag checks hain. Purane snapshot ka repair sirf us archived trial ke outcome ko establish kar sakta hai. Case close karne se pehle relevant service aur usi manual/identified timed stream ki latest evidence check honi chahiye. Doosra lab run apna case aur cursor rakhta hai. Case history ke har evidence row par us waqt ka effective disposition dikhana chahiye, khaas taur par jab ordinary flow ki future-risk warning baad mein observed network fault ban jaye. In guards ke executed regression results release verification mein dekhein.

## C · Modified files aur ownership

| Files, project root ke mutabiq | Kaam |
|---|---|
| `backend/main.py`, `backend/campus.py`, `backend/db.py` | Authenticated routes and validators, shared observation ingestion, case grouping, migration locking |
| `backend/migrations/002_intelligence.sql`, `003_recovery.sql` | Criticality, lab cursor, evidence membership, recovery snapshots and audit records |
| `backend/ml/forecast/__init__.py`, `trajectory.py`, `train.py`, `inference.py` | Forecast interface, reproducible time series, model selection/calibration/export, runtime scores and SHAP contributions |
| `backend/ml/forecast/artifact.json`, `README.md` | Versioned estimators, preprocessing, calibration, study results aur model card |
| `backend/diagnosis.py`, `backend/policy.py`, `backend/priority_rules.json` | Ranked diagnostic candidates, business-impact calculation aur configurable priority rules |
| `backend/recovery_graph.py`, `recovery.py`, `recovery_policy.json` | Graph validation/trials, approval and execution lifecycle, allowed actions/costs |
| `backend/recovery_study.py`, `recovery_report.json`, `recovery_lab.md` | Reproducible same-window and same-menu comparisons, measured results, lab instructions |
| `frontend/src/forecast-view.jsx`, `recovery-view.jsx`, `advanced-reports.jsx`, `advanced-data.js` | Forecast and explanation displays, recovery controls, advanced study tables, presentation helpers |
| `frontend/src/use-observation.js` | Retrieves the exact requested historical observation for diagnosis and recovery when it has moved outside the recent dashboard feed |
| `frontend/src/main.jsx`, `workspace.jsx`, `intelligence.jsx`, `research.jsx`, `visuals.jsx`, `style.css` | Integrate panels into established pages, priorities and history, shared visual states |
| `frontend/dist/index.html` and generated `frontend/dist/assets/` bundles | Compiled local interface, served by FastAPI |
| `tests/test_forecast.py`, `test_recovery.py`, `test_intelligence_workflow.py`, `frontend/test/data.test.js` | Feature validation, recovery safety, end-to-end service integration, migration, regression and UI helpers |
| `frontend/e2e/campus.cjs` | Windows Edge browser workflow on a disposable database, including recovery, archived observations and mobile navigation |
| `frontend/package.json`, `frontend/package-lock.json` | Frontend release version 2.0.0 |
| `docs/Forecast-evidence.png`, `docs/Recovery-trial.png` | Captured Edge browser results for a scored window and an executed graph repair |
| `README.md`, `docs/DIAGRAMS.md`, `docs/VERIFICATION.md`, this report | Setup, architecture, release verification, research evidence and reproducible demonstration |

## D · Research design, models and findings

**Research question.** Kya operational context unnecessary alerts kam karta hai, aur kya temporal observations aur modelled service dependencies administrator ko timely warning aur suitable virtual recovery de sakti hain? Teen outcomes alag evaluate kiye gaye hain. Security label, future outage aur graph restoration alag targets hain.

### Security triage

Existing scikit-learn classifier standardized logistic regression hai. Four inputs flows per second, failed fraction, distinct destinations aur mean payload bytes per flow hain. 42/12/18 synthetic campus-days training/validation/test groups thay. 864 held-out windows par A fixed rules hai, B ML plus common health/load checks hai, aur C isi B mein matched event context add karta hai.

| Held-out outcome | A | B | C |
|---|---:|---:|---:|
| Suspicious windows detected (recall) | 71.9% | 88.2% | 88.2% |
| Unnecessary alerts among 268 quiet windows | 144 | 144 | 40 |
| Unplanned load identified among 20 windows | 20 | 19 | 15 |

C mein suspicious classification calendar se suppress nahin hoti. B aur C ki security recall barabar rehna decision rule ki property hai. Expected exam load par alerts kam huay, aur kuch real unplanned synthetic load miss hua. Yeh campus generalization ka evidence abhi provide nahin karta. [Security study](../backend/ml/artifacts/report.json)

### Fault forecasting aur XAI

Forecast target available portal ke future **30 ya 60 simulated seconds** mein primary link ya application server ka outage hai. Chaar consecutive ten-second windows se mean RTT, RTT slope, mean packet loss aur loss slope derive hote hain. Label future flags se banta hai. Scenario ID, remaining time to fault aur future measurements predictor inputs se bahar hain. Partial future horizon wali windows censor hoti hain. Aik hi run ke windows aik hi split mein rehte hain.

310 controlled runs mein 140 fit, 35 selection, 40 calibration, 35 warning-threshold aur 60 final test ke liye thay. Seed 68291 hai. Trained models ko chronological run groups mein validate kiya gaya. Class-balanced logistic aur 24-tree depth-4 random forest ka selection average precision par hua. Dono horizons par forest select hua. Independent calibration group par sigmoid fit hua. Operational high-warning thresholds separate threshold group par F1 se choose huay. [Forecast model card aur exact split](../backend/ml/forecast/README.md) · [Scikit-learn calibration guidance](https://scikit-learn.org/stable/modules/calibration.html)

| Unseen synthetic runs | 30-second horizon | 60-second horizon |
|---|---:|---:|
| True future-failure windows / eligible windows | 69 / 2255 | 138 / 2144 |
| Precision / recall | 24.9% / 71.0% | 36.5% / 63.8% |
| F1 / false-positive rate | 0.368 / 6.77% | 0.464 / 7.63% |
| PR average precision / ROC-AUC | 0.209 / 0.833 | 0.303 / 0.806 |
| Brier score, calibrated / uncalibrated | 0.0257 / 0.0857 | 0.0495 / 0.1191 |
| Early warnings among 23 outage runs | 17 / 23 | 17 / 23 |
| Median warning lead among detected runs | 30 s | 60 s |
| Fixed health-rule warnings / lead | 17 of 23 / 30 s | 17 of 23 / 40 s |

High-warning cutoffs 5% aur 10% hain. Admin percentage, alert threshold aur observed evidence saath parhe. Sudden outages aur temporary congestion mein uncertainty rehti hai. Future probability unavailable ho to UI reason dikhati hai. Already-down portal par current outage report hota hai.

Forecast ke four features ke **16 coalitions** directly evaluate kar ke exact single-reference interventional SHAP contributions, calibrated log odds mein, calculate hote hain. Reference training medians hain. Security logistic model ke liye transformed training means aur closed-form linear contribution use hoti hai. Dono mein signed contributions aur baseline ko jorne par displayed score reconstruct hota hai. Physical root cause infer karne ke liye separate graph aur telemetry evidence chahiye. [Original SHAP paper](https://arxiv.org/abs/1705.07874)

## E · Digital twin, recovery aur research comparison

Twin saved campus graph ki isolated copy hai. Har candidate ke liye same baseline se teen clients × teen services ki reachability calculate hoti hai. Allowlisted actions standby link, primary link restore, simulated server restart, student client reconnect aur defer hain. Score weighted availability gain, lost paths, action/risk costs aur bounded prior-outcome adjustment ko combine karta hai. Evaluation sab candidates ke measured graph consequences dikhati hai. Koi feasible candidate na ho to defer available hai.

| Same 864 monitoring windows | Full modeled restoration / 132 impaired | Restored client-service pairs | Critical path availability after policy | Configured action cost |
|---|---:|---:|---:|---:|
| A · rule diagnosis + legacy backup | 41 | 246 | 91.63% | 41 |
| B · context-free ML diagnosis + legacy backup | 35 | 210 | 90.93% | 35 |
| C · ranked full menu | 132 | 708 | 100% | 232 |
| Same full menu, first feasible in fixed order | 132 | 708 | 100% | 368 |

**Interpretation.** A/B ko legacy backup action milta tha. Broader menu se 132 impaired windows recover huin. Jab menu control kiya gaya, ranking aur fixed order dono ne utni hi reachability restore ki. Ranking ne isi configured cost scale par 136 points bachaye. Directly observed simulated flags wale cases mein leading structural cause 68/68 link, 36/36 server aur 28/28 client windows se match hua. Overlapping windows aur visible injected component state yeh diagnostic task asaan banate hain. Experiment mein administrator approval assumed tha. [Recovery study](../backend/recovery_report.json) · [Graph mechanics, equations and limitations](../backend/recovery_lab.md)

## F · Dashboard aur APIs

| Existing dashboard area | Working connection |
|---|---|
| Overview, health, topology | `GET /api/dashboard` se stored observations, virtual graph, services aur incidents |
| ML predictions, forecast lab, explanations | `POST /api/predict` for flow inference. `POST /api/lab/runs` starts timed stream. `POST /api/lab/runs/{id}/advance` saves observations and predictions. `GET /api/lab/runs/{id}/observations` retrieves the full saved timeline, including windows outside the recent dashboard feed |
| Event intelligence, critical services | `POST /api/events` creates scoped schedule. `PATCH /api/services/{id}` accepts numeric priority or one criticality level |
| Fault diagnosis, incident memory | Dashboard snapshot ki ranked causes aur priority evidence. `GET /api/incidents/{id}/history`, `/similar` aur `POST /api/incidents/{id}/review` |
| Digital twin, recovery control | `POST /api/recovery/evaluate`, phir `/{id}/approve`, `/{id}/execute` aur `/{id}/rollback` under `/api/recovery`. `GET /api/recovery/history` optionally filters by incident |
| Research reports | `GET /api/reports` original security comparison deta hai. `GET /api/reports/advanced` mein forecast aur recovery results hain |

Write aur private read endpoints existing authenticated same-origin session use karte hain. Request schemas aur parameter bounds local `/openapi.json` par milte hain. Runtime mein frontend compiled local assets se serve hota hai. Offline training aur research evaluation separate commands hain.

## G · Verification

Project root se installed research environment mein `.\.research-env\Scripts\python.exe -m pytest -q` chalayein. Frontend source directory mein `npm.cmd ci`, `npm.cmd test` aur `npm.cmd run build` chalte hain. Coverage mein old API/auth/session behavior, timed sequence/label boundaries, missing models, explanation-score reconstruction, event correlation, old SQLite evidence ki migration, strategy ranking, authorization, invalid actions, rejected/failed recovery, independent execution verification aur rollback shaamil hain. Forecast suite ke 8 checks research aur packaged test environments dono mein pass huay. Release-wide counts, observed checks, warnings aur reproducibility evidence [verification report](VERIFICATION.md) mein hain.

## H · Windows setup, migration aur reproducibility

Windows x64 par Python 3.12 installed ho. Release ZIP ko writable folder mein extract karke `Start NETSAVIOUR X.cmd` double-click karein. PowerShell mein extracted project root se equivalent command yeh hai.

```powershell
python launcher.py --port 8000
```

Fresh demo ke liye current admin database ko preserve karte hue isi shell mein **naya** database path select kar sakte hain. Browser mein first-run admin banayein.

```powershell
$env:NETSAVIOUR_DB_PATH = "$PWD\runtime\advanced-viva.sqlite3"
python launcher.py --port 8766
```

Existing installation migrate karne se pehle SQLite backup API se consistent copy banayein, ya app band karke poora runtime folder alag jagah copy karein. Local database default `runtime/campus.sqlite3` hai. New backend startup par numbered migrations 002 aur 003 transaction mein apply karta hai. Old observations aur cases retain hote hain. Old charts aur histories apna original evidence dikhati hain. New records mein expanded snapshots milte hain. Purana binary chalane ke liye separate folder mein pre-upgrade source aur matching pre-upgrade database copy use karein. Software release ZIP mein user ka personal database shaamil nahin hota.

Source se training aur studies reproduce karne ke liye:

```powershell
python -m venv .research-env
.\.research-env\Scripts\python.exe -m pip install -r requirements-research.txt
.\.research-env\Scripts\python.exe -m backend.ml.train
.\.research-env\Scripts\python.exe -m backend.ml.forecast.train
.\.research-env\Scripts\python.exe -m backend.recovery_study
.\.research-env\Scripts\python.exe -m pytest -q
```

Training bundled research artifacts update karti hai. Comparative study preserve karne ke liye source revision aur output artifacts pehle version karein. Modeling runs ke baad app restart karein. Local dashboard ka first startup packaged Windows wheels use karta hai. Source rebuild aur research environment ki first dependency installation ko package registry access chahiye.

## I · Reproducible FYP demonstration

1. **Scope establish karein.** Overview mein virtual topology aur simulated source dikhayein. Examination load run karein. Active 150-device, elevated, Examination Portal exam schedule banakar dobara load aur suspicious exam traffic run karein. Event matching aur security review ki separation dikhayein.
2. **Forecast dekhein.** ML predictions mein **Primary link interruption**, seed **42**, horizon **60 s** ka naya run start karein. Pehle 24 aur phir 3 windows collect karein. Dashboard par steps 25, 26 aur 27 high warnings hain. Step 27 par probability taqreeban 33.2% aur cutoff 10% hai. Model version, probability aur signed contributions dikhayein.
3. **Evidence ko compare karein.** Aik aur window collect karein. Dashboard ke step 28 par pehli observed outage aati hai. Current outage flag, affected exam/records services aur recommended diagnostic checks dekhein. Step 27 ki forecast aur step 28 ka observed outage history mein alag records hain.
4. **Repair compare karein.** Digital Twin mein isi outage observation ko choose karein. Recovery Control Center mein candidates evaluate karein. Before/after, critical services, cost aur defer dekhein. Backup strategy approve karke execute karein. Verification aur incident history kholein. Rollback karke baseline aur audit trail dikha sakte hain.
5. **Limit test dikhayein.** Server unavailable par route badalne aur server restore ke results compare karein. Congestion mein agar sab modeled pairs reachable hon to graph repair se improvement establish nahin hoti. Research reports mein missed warnings, false reviews aur same-menu comparator dikhayein.

**API equivalent.** Authenticated same-origin session se following methods/payloads isi order mein use karein. Har `{id}` ko us step ke returned ID se replace karein. Cursor response ka `step` collected windows ki ginti hai.

| Operation | Request body |
|---|---|
| `POST /api/lab/runs` | `{"profile":"link_failure","seed":42,"horizon_seconds":60}` |
| `POST /api/lab/runs/{lab_id}/advance` ×3 | `{"steps":24,"expected_step":0}`, phir `{"steps":3,"expected_step":24}`, phir `{"steps":1,"expected_step":27}` |
| `POST /api/recovery/evaluate` | `{"observation_id":123}` mein 123 ki jagah latest outage observation ID |
| `POST /api/recovery/{recovery_id}/approve` | `{"action":"backup_path"}` |
| `POST /api/recovery/{recovery_id}/execute` | Empty body |
| `GET /api/incidents/{incident_id}/history` | Linked evidence, actor decisions aur recovery results parhein |
| `POST /api/recovery/{recovery_id}/rollback` | Empty body |

## J · Research boundaries aur agla experiment

**Implemented** Windows campus simulator, timed forecasts, XAI, component ranking, service priorities, case correlation, stored evidence, isolated action evaluation aur authenticated rollback hain. **Partial evidence** synthetic discrimination/calibration aur graph-level reachability ki hai. Post-change RTT, packet queues, throughput, application login success, real restart duration aur human response latency measure karna baqi hai. `duration_ms` virtual graph calculation ka elapsed waqt hai. Incident similarity retrieval offline model ko automatically retrain nahin karti.

**Next validation** independent time-stamped campus or authorized virtual-lab sequences aur incident labels par karni hai. Mininet Linux hosts, switches aur virtual links ke saath real networking code chalata hai. Ubuntu VM mein separate adapter se same units aur time schema map karna future extension hai. Current runnable deliverable Windows graph simulator use karta hai. Portable offline sensor replay ka output dashboard ke timed forecast training corpus ka substitute nahin hai. [Mininet Project overview](https://mininet.org/overview/)
