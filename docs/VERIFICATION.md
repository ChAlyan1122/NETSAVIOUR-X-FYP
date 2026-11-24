# Verification report · SENTRAVYON 3.0 and NETSAVIOUR X

## UI redesign

The redesign uses the existing React routes, local fonts and Windows launcher. A byte comparison against the pre-redesign release verified all 55 backend files, the Windows dependency bundle, the launcher and the frontend dependency manifests. The browser tests used disposable databases.

| Workflow | Verified behavior |
|---|---|
| Setup and sign-in | Edge created a first administrator, signed out and signed back in. Password validation and visibility, the keyboard workspace finder, focus trapping, Escape, the remembered sidebar width and reduced-motion rendering worked. The event draft survived choosing **Keep editing**. |
| Overview, topology and health | The seven actual graph nodes could be selected by keyboard or inventory. Zoom, pan and fit worked. Chart selection opened the corresponding observation. A missing latency measurement remained unavailable. Sixteen simulated windows exercised paged history and deep links. |
| Investigation | An event changed the assessment for a matching window. Filtering the agenda, editing service priority, loading the active model ranges, scoring a submitted reading, abstaining on a zero-flow window and saving an incident review were exercised in Edge. |
| Recovery and research | Before-and-after measurements, confirmation, approval, execution and rollback use the existing recovery API. The research chart reads the same saved metrics as the detailed table. Model inference and policies are part of the identical backend comparison. |
| Packaged browser demo | The ZIP installed from its bundled wheels in a fresh folder. Edge completed approval cancellation, verified recovery and rollback (3 → 9 → 3 reachable paths), signed-receipt reconciliation, certificate replay, research export and archived observation retrieval. All 16 routes fitted 390, 768, 1366 and 1920 px viewports. The browser recorded zero warnings, uncaught JavaScript errors or external HTTP requests during the complete route sweep and workflows. |
| Regression fixes | Corrected initial keyboard focus in the workspace finder and the unsaved-draft dialog. Fixed a race when leaving an incident immediately after saving. Updated the browser test to select the reviewed case from the new incident queue before checking its rollback history. |
| Build and automated checks | Used `npm.cmd ci`, `npm.cmd test` and `npm.cmd run build` in the frontend. Seven frontend tests and all 95 Python tests passed. npm reported an install-script advisory for esbuild. The Vite build succeeded. Pytest reported one upstream test-client deprecation. |

Actual screenshots from the local simulator show the [redesigned dashboard](SENTRAVYON-DASHBOARD.png), [first-run form](Administrator-setup.png) and [narrow-width topology](Topology-mobile.png).

## SENTRAVYON 3.0 release checks

The release was exercised on Windows x64 with Python 3.12, SQLite, the compiled React dashboard and Microsoft Edge. Browser demonstrations and background experiments used disposable databases. The upgrade check used a separate consistent backup of the existing workspace database.

| Check | Observed result |
|---|---|
| Backend, database, algorithms and API | **95 tests passed.** Pytest emitted one upstream Starlette/HTTPX test-client deprecation warning. |
| Dashboard | **7 frontend unit tests passed.** Edge opened a priority-ranked case, saved an investigating review, applied the matching status filter and reopened its recorded evidence. Mobile navigation and refresh worked at 390 px. |
| Recovery and history | Edge followed the 48-window forecast run, reopened historical evidence after 240 newer readings, approved a repair, verified the incident and rolled back. The isolated primary-link trial had 3 reachable paths before repair, 9 after execution and 3 after rollback. |
| Receipt and consistency tools | Browser tests recorded and reconciled a local receipt, detected a modified journal entry and displayed a certificate for the same-network comparison. |
| Research jobs | A real reduced job returned all eight studies through the authenticated API and its result could be retrieved again. In Edge, a full job retained its ID and mode across navigation and could be cancelled. A regression test covers recovery after an interrupted worker stops reporting progress. |
| Source and dependency audit | All **39 private API operations** required authentication. The seven dedicated security tests covered the hardening changes. All 14 offline runtime package hashes matched their lock. See the [audit findings, dependency checks and deployment limits](SECURITY-AUDIT.md). |
| Database upgrade | Schema 3 upgraded to schema 6. A comparison with the launch-time backup found all pre-existing column values in all **16 legacy tables**. SQLite integrity and foreign-key checks passed. The existing administrator account remained configured. |
| Windows ZIP | Extracted to a fresh directory and ran the bundled launcher. Offline installation from 14 local wheels succeeded. Edge completed first setup, sign-in, 12 original screens, the new dashboard and research workflows, logout, and desktop/mobile checks with zero uncaught JavaScript errors. The archive excludes local databases, accounts and runtime environments. |
| Research results | The full report contains studies A–G and EdgeMind. In G, both methods repaired 12/12 fresh structural cases. The previous method executed on 12/16 superseded observations. The integrated workflow executed on 0/16. The counts describe controlled campus simulations. See the [research report](SENTRAVYON-TECHNICAL-REPORT.md). |

The [dashboard screenshot](SENTRAVYON-DASHBOARD.png) shows the compiled application during a simulated outage. The sections below retain the results of earlier releases.

## Version 2.0 release checks

Windows x64, Python 3.12, local SQLite aur compiled React UI par neeche diye gaye checks chalaye gaye. Development tests, browser demo aur packaged-install verification alag local databases use karte hain.

| Check | Observed result |
|---|---|
| Backend/API/ML and integration | **48 pytest tests passed**, including 25 original regression checks. Aik upstream Starlette/HTTPX TestClient deprecation warning aayi. |
| Forecast pipeline | Eight targeted tests research aur portable test environments mein pass huay. Missing/mixed windows, censored labels, model loading, scoring, temporal split aur numerical XAI reconstruction check huay. |
| Incident history | Seeded 30-second forecast se observed link failure, correlation, business priority, approved closure aur rollback/reopen verify huay. Aik aur stream ki reading original case ko close hone se nahin rokti. Forecast-only case ki history mein warning aur original assessment dono save hotay hain. |
| Migration | Concurrent startup par SQLite journal lock ka failure mila aur retry add ki gayi. Populated version 1 fixture aur actual project database schema 3 par upgrade huay. Launch-time backup ke muqablay mein 12 legacy tables ke tamam original column values maujood thay. Database integrity aur foreign keys pass huay. |
| Recovery safety | Eleven recovery tests passed, including invalid input, unavailable paths, authorization, cross-origin denial, simulated failure, repeated requests, rollback and manual-review preservation. |
| Frontend | **6 frontend unit tests passed**. Vite production build completed. Desktop Edge ne model contributions, candidates, administrator approval, execution, rollback aur studies parhe. Isolated primary-link experiment mein reachable client/service paths **3 → 9 → 3** huay. |
| Mobile | Edge mein 390-pixel emulation par predictions, diagnosis, recovery, memory aur reports check huay. Browser test ne page-level horizontal overflow aur uncaught JavaScript errors check kiye. |
| Archived observations | 240 new windows ke baad original 48-step run, selected historic diagnosis aur recovery deep links open huay. Forecast selection ko dashboard refresh ke dauran bhi check kiya gaya. |
| Windows ZIP | Clean extraction mein bundled wheels se offline install aur browser setup successful thay. Browser ne 12 dashboard pages, existing calendar/monitoring workflow aur seed 42 ke warning → observed outage → approved recovery → rollback steps verify kiye. |

Test commands aur academic results [technical report](ADVANCED-TECHNICAL-REPORT.md) mein hain. Forecast aur recovery ke reproducible studies respectively [model card](../backend/ml/forecast/README.md) aur [recovery experiment](../backend/recovery_lab.md) mein hain.

Actual browser run ki [forecast explanation](Forecast-evidence.png) mein 30 s horizon ki 7.7% warning aur chaar contributions hain. [Approved digital twin trial](Recovery-trial.png) mein paanch candidate strategies aur restored paths nazar aate hain.

Browser regression dobara chalane ke liye Windows par Edge aur Node installed hon. Project root se pehle `python launcher.py --prepare-only` chalayein. Neeche optional testing tool temporary folder mein install hoga. Dashboard ka normal offline launch is dependency ko use nahin karta.

```powershell
$browserTools = Join-Path $env:TEMP 'netsaviour-browser-tools'
npm.cmd install --prefix $browserTools --no-save --package-lock=false playwright@1.62.1
$env:NSX_PLAYWRIGHT = Join-Path $browserTools 'node_modules\playwright'
node frontend/e2e/campus.cjs
```

Test aik naya local administrator aur disposable SQLite file banata hai. Output mein screenshots ka temporary folder, warning probability, restored paths, audit stages aur archived timeline verification milti hai.

## Original release verification

Windows x64, CPython 3.12.10, FastAPI 0.163.1, Uvicorn 0.54.0, training scikit-learn 1.9.1, frontend Node 24.19.0 aur Vite 7.3.8. Ek research release ka evidence neeche diya gaya hai. Hosted infrastructure istemal nahin hua.

| Check | Actual outcome |
|---|---|
| Windows runtime install | Clean isolated virtual environment mein 14 bundled wheels se pip `--no-index --require-hashes` install successful. |
| Backend, ML aur packaged workflow | **25 pytest cases passed**. API authentication, protected routes, sessions, data validation, event matching, faults, service impact, case history, virtual path approval, replay quality aur export fingerprint check huay. |
| Restart aur persistence | Test ne real local server ko stop/restart kiya, saved admin se login kiya aur complete historic observations, incidents aur event compare kiye. |
| React production build | Vite build successful. HTML, CSS, JS aur fonts local hain. Backend ne compiled HTML aur referenced module serve kiya. |
| Frontend unit tests | **4 passed**. Time boundaries, chart ordering / missing metrics, incident search plus status filter, aur API error feedback. |
| Browser demonstration | Desktop Edge mein first-run administrator, normal traffic, exam se pehle aur during load, suspicious exam traffic, degradation, broken link, twin preview + approval, report aur sign-out verify huay. Sab 12 sections khulay. |
| Mobile layout | 390 × 844 viewport par overview ki page width viewport ke andar rahi. Navigation drawer se topology aur settings khulay. Yeh desktop browser emulation tha. |
| Browser exceptions | Demonstration ke dauran uncaught JavaScript errors ki count zero thi. |
| Training | Candidate tuning execute hui. Export ki probabilities held-out vectors par scikit-learn predictions se numerical tolerance ke andar match huin. |

## Research results

Source **NETSAVIOUR X synthetic campus windows v1**, seed **48127**. 2016 training, 576 validation aur 864 held-out windows. Test mein 18 alag campus-days aur har window 10 seconds ki thi. Selected classifier **Standardized logistic regression C=1.0**. Training aur test ke din alag thay, dono aik hi simulator design se generate huay.

| Approach | Security accuracy | Precision | Recall | F1 | Security FPR | Unnecessary alerts / quiet windows | Exact incident accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 90.2% | 98.1% | 71.9% | 83.0% | 0.7% | 144/268 | 72.1% |
| B | 94.1% | 93.7% | 88.2% | 90.9% | 3.0% | 144/268 | 76.6% |
| C | 94.1% | 93.7% | 88.2% | 90.9% | 3.0% | 40/268 | 88.2% |

| Approach | TN | FP | FN | TP | Detected / positive episodes | Median delay, detected episodes | Median policy compute |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 572 | 4 | 81 | 207 | 58/72 | 10.0 s | 0.0160 ms |
| B | 559 | 17 | 34 | 254 | 69/72 | 10 s | 0.0354 ms |
| C | 559 | 17 | 34 | 254 | 69/72 | 10 s | 0.0340 ms |

**Operational trade-off.** B ka unnecessary alert rate 53.7% aur C ka 14.9% tha. Paired C minus B difference -38.8 percentage points. Day-level bootstrap 95% interval -47.1 se -30.6 points. Unplanned-load identification B ke liye 95.0% aur C ke liye 75.0% tha. Is subset ka denominator 20 windows hai.

Security label par timetable ka asar rokna design ka hissa hai. B aur C ki equal security recall isi rule ka expected result hai. Campus deployment mein recall, incident latency ya false alarm reduction establish karne ke liye independent data chahiye. Policy compute HTTP, SQLite aur sampling delay ko exclude karta hai. Missed episodes ko median detection delay mein shaamil nahin kiya gaya.

[Machine-readable report](../backend/ml/artifacts/report.json) mein six scenarios, availability, candidate scores, groups, seed aur exact metrics hain. [Model card](../backend/ml/README.md) mein training, feature range, abstentions aur Zeek CLI documented hain.

## Milestone record

| Phase | Files aur kaam | Run / check | Agla integration |
|---|---|---|---|
| M1 local app | backend/main.py, db.py, auth.py, campus.py, simulator.py, migrations, frontend/src, launcher aur Windows wheels | Start NETSAVIOUR X.cmd + normal scenario. Reload aur restart persistence test. | Continuous sensor ingestion aur multiple observed services. |
| Research comparison | backend/ml/ training, inference, assessment, generator, saved model aur JSON report | python -m backend.ml.train aur report model SHA-256 check aur held-out comparison. | Independent public capture calibration aur extra calendar baselines. |
| Service continuity | SQLite incidents/actions, graph snapshot aur isolated backup-path experiments | Primary link failure ke baad preview/approve aur historical actions inspect karein. | Mininet/Zeek end-to-end collection, application transaction probes aur real recovery timings. |
| Documentation | README, Roman Urdu FYP guide, Mermaid diagrams aur yeh report | Demo checklist aur viva ke sawaal guide mein hain. | University template aur supervisor ke feedback ke mutabiq final submission. |

Aik dashboard observation manual 10-second simulated sample hai. CLI kisi local Zeek JSONL file ko bounded, passive replay kar sakta hai. Release ki replay verification synthetic fixtures par hui. Live campus capture, independent UNSW-NB15 evaluation, VM integration, production deployment aur physical mobile-device tests baqi hain.

Test run mein Starlette ne HTTPX TestClient ki aik deprecation warning di. Tamam 25 checks complete huay.
