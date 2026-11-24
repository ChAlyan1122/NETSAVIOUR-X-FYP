# SENTRAVYON 3.0 · NETSAVIOUR X

**An Explainable, Event-Aware Machine Learning Framework for Predictive Network Security, Intelligent Fault Diagnosis, and Digital-Twin-Assisted Self-Healing**

SENTRAVYON aik local campus-network research app hai. Overview par service health aur priority ke mutabiq incidents dekhein, asal recorded evidence kholein aur case review save karein. Digital twin mein fault diagnosis, proposed repair aur us ka rollback aik hi incident ke saath record hotay hain. **Campus examples aur benchmark numbers simulated hain.** Operator apni authorized flow summaries alag se submit kar sakta hai.

![SENTRAVYON Network overview with service health and incident worklist](docs/SENTRAVYON-DASHBOARD.png)

**Nayi interface:** `Ctrl+K` se kisi bhi workspace ka naam dhoondhein. Overview par saved window se us ka evidence kholein. Network topology mein zoom, pan aur fit use karein, ya keyboard se device select karein. Network health mein chart par window select karne se us ki asal reading khulti hai. Digital twin mein proposed result aur verified result alag dikhte hain. **Confirm approval** aap ki selected action ko record karta hai. [Administrator setup](docs/Administrator-setup.png) · [Mobile topology](docs/Topology-mobile.png)

[Technical report aur 20-step FYP demo](docs/SENTRAVYON-TECHNICAL-REPORT.md) · [Security audit](docs/SECURITY-AUDIT.md) · [Release verification](docs/VERIFICATION.md)

## Windows par pehli dafa chalayein

1. ZIP ko **Extract All** karke kisi writable folder mein rakhein. ZIP viewer ke andar launcher chalane se doosri files available nahin hongi.
2. **Start NETSAVIOUR X.cmd** par double-click karein. Is kit ke liye **64-bit Python 3.12** chahiye. Launcher local environment banata hai aur bundled, hash-checked wheels se backend dependencies install karta hai. Local demo ke liye Python ke ilawa Node, VM, API key ya internet connection ki zaroorat nahin.
3. Browser mein `http://127.0.0.1:8000` khulega. Pehli dafa apna administrator username aur kam az kam 12-character password choose karein. Username mein 3–64 letters, digits, dot, underscore ya hyphen istemal karein.
4. Overview par scenario control se **Normal activity** chalayein. Pehli observation ke baad metrics, topology aur timeline bharte hain. Blank history ka matlab hai ke ab tak reading record nahin hui.
5. Kaam ke baad launcher window mein **Ctrl+C** dabayein. Wahi launcher dobara kholne par events, readings aur incident reviews database se wapas milenge.

PowerShell se isi setup ko chalane ke liye project folder mein:

```powershell
python launcher.py
```

Browser automatically kholna skip karne ya doosra port choose karne ke liye:

```powershell
python launcher.py --port 8766 --no-browser
```

## SENTRAVYON dashboard ka quick demo

1. Overview mein **Primary link failure** scenario chalayein. **Incident worklist** se recorded case kholein. **Investigating** review save karne ke baad Overview mein isi status ka filter select karein.
2. **Decision assurance** mein wohi observation choose karein aur evidence evaluate karein. ContraMind alternative causes check karta hai, APRE graph par diagnostic tests chunta hai aur RISE doosri failure ke baad service availability compare karta hai.
3. Supported recommendation par approval dein, twin mein execute karein aur verified reachability dekhein. Rollback ke baad baseline dobara dekhein. Agar is beech isi stream ki nayi reading aa jaye ya evidence expire ho jaye, latest observation par dobara evaluate karein.
4. **GHOST-SIGNAL** mein local test record karein aur sync karein. **SAME-NET audits** mein isi observation ka comparison aur saved certificate dekhein. **Model reliability** par submitted metadata aur simulated evidence ki source dekhein.
5. **Research reports** mein saved full study kholein. Laptop demo ke liye **Reduced** select karke run karein. Doosri screen par ja kar wapas aane par run ki progress milti hai. Complete honay par JSON export karein.

PowerShell mein combined studies dobara chalane ke liye:

```powershell
.\.venv\Scripts\python.exe -m backend.edition_study
.\.venv\Scripts\python.exe -m backend.edition_study --reduced
```

Full study `backend/sentravyon_results.json` mein aur reduced run `backend/sentravyon_results_reduced.json` mein save hota hai. Dashboard jobs apne results local database mein rakhte hain. Manual model selection, evaluation aur rollback ke liye [model registry guide](docs/SENTRAVYON-MODEL-REGISTRY.md) dekhein.

## Forecast aur recovery ka paanch minute ka demo

1. **ML predictions** kholein. Primary link interruption, seed **42** aur **30 s** horizon chun kar **Start lab run** karein. **Collect telemetry** se 27 windows tak pohanchein. Pehli teen windows history jama karti hain. Step 27 par warning, measured probability, threshold aur signed feature contributions dekhein.
2. Step **28** collect karein. Pehli observed outage ab recorded hai. **Inspect diagnostic evidence** par primary link aur exam/records services ke affected paths dekhein.
3. **Compare recovery strategies** se **Digital twin** kholein. **Evaluate strategies** chalayein. Baseline aur har candidate ke reachable paths aur configured cost compare karein.
4. Eligible strategy select karke **Approve selected strategy** aur phir **Execute in twin** karein. Verified recovery, incident closure aur audit history dekhein. **Roll back trial** se baseline wapas aaye ga. Latest applicable closure par incident bhi reopen hota hai.
5. **Incident memory** mein grouped evidence aur action history dekhein. **Research reports** mein model ki false warnings, missed outages aur fixed-order recovery comparison bhi dikhte hain. [Detailed demo aur reproducible commands](docs/ADVANCED-TECHNICAL-REPORT.md)

## Original event-aware demo

| Qadam | Aap kya karein | Kya observe karein |
|---|---|---|
| 1 | **Examination load** chalayein jab koi matching event active na ho. | Elevated volume ka context missing hai. B aur C dono unexplained load dikha sakte hain. |
| 2 | **Event intelligence** mein exam banayein. Start ko ab se 5 minute pehle aur end ko 30 minute baad set karein. Service **Examination Portal**, behavior **elevated**, devices **150** aur priority **1** rakhein. | Event active dikhna chahiye. Browser local date/time ko backend ke liye offset ke saath bhejta hai. |
| 3 | **Examination load** dobara chalayein. | Same policy comparison is nayi reading par B = unexplained load, C = expected load batata hai. Purani readings apna saved decision rakhti hain. |
| 4 | **Suspicious exam traffic** chalayein. | Matched exam ke dauran bhi C security review deta hai. Model score, symptoms aur investigation action dekhein. |
| 5 | **Primary link failure** chalayein. | Exam portal aur student records ka graph path toot jata hai. General internet virtual link available rehta hai. Fault diagnosis aur priority dekhein. |
| 6 | **Digital twin** mein isi failure ka backup path preview aur approve karein. Phir **Server unavailable** ke saath compare karein. | Pehle case mein virtual route restore ho sakta hai. Server off ho to route add karna kaafi nahin. |
| 7 | Do milte-julte incidents banayein. **Incident memory** mein pehle ka admin action aur result save karein, doosre ka similar case dekhein. | Score ki wajah aur purana action milta hai. Admin current incident ke liye alag decision leta hai. |
| 8 | **Research reports** kholein. | Saved held-out experiment ke A/B/C metrics, confusion counts aur scenarios parhein. Yeh report aapke interactive clicks se alag reproduce hoti hai. |

## System kaise kaam karta hai

Har manual scenario aik **independent 10-second simulated window** banata hai. Timestamp generate karne ka waqt hai. Tez clicks continuous 10-second monitoring stream represent nahin karte. Topology ke nodes representative devices ya groups hain. Participant count service ke simulated users ka estimate hai.

**ML predictions** par timed lab alag sequence rakhti hai. Har run mein 48 ordered windows available hain. Har nayi window same incident, telemetry aur history pipeline use karti hai. Model four contiguous windows se 30 ya 60 simulated seconds mein portal link/server outage ka risk nikalta hai. Window thresholds aur evaluation [forecast model card](backend/ml/forecast/README.md) mein hain. Approved recovery isolated graph ki copy par chalti hai. [Recovery experiment guide](backend/recovery_lab.md)

1. `backend/simulator.py` flow rate, failed fraction, distinct destinations, bytes, health aur reachability calculate karta hai. Inputs local numbers aur graph hain.
2. `backend/ml/engine.py` chaar required features ke units aur supported ranges validate karta hai. Valid reading par saved model evaluate hota hai. Invalid ya missing input par probability null aur label unknown milta hai.
3. `backend/campus.py` observed service ke liye active event dekhta hai. Match ke liye start inclusive, end exclusive, expected elevated behavior aur participant count expected devices ke ±30% ke andar hona chahiye.
4. `backend/ml/assessment.py` mein A threshold rules hai. B classifier ke saath health aur volume rules use karta hai. C mein wahi B logic aur matching event hai. Health ko B aur C mein common rakhne se calendar ka alag asar nazar aata hai.
5. `backend/db.py` aur migration relational links aur historical snapshots save karte hain. React backend se wahi records parh kar dashboard dikhata hai. Incident mein observed facts, ML output, suggested explanation aur admin review ke alag fields hain.

Security ki binary evaluation ka positive class **security_review** hai. Operational false alerts ki counting mein healthy routine aur expected-load windows ka alag denominator hai. Reports mein in dono rates ko saath parhein.

## Source se develop, train aur test karein

Neeche commands Windows PowerShell ke liye hain. Source setup aur frontend rebuild ke pehle dependency download ke liye internet chahiye. Local dashboard chalane ke liye prebuilt frontend aur offline launcher kaafi hain.

```powershell
python -m venv .research-env
.\.research-env\Scripts\python.exe -m pip install -r requirements-research.txt
.\.research-env\Scripts\python.exe -m backend.ml.train
.\.research-env\Scripts\python.exe -m backend.ml.forecast.train
.\.research-env\Scripts\python.exe -m backend.recovery_study
.\.research-env\Scripts\python.exe -m pytest -q
.\.research-env\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Training naye model aur report ko `backend/ml/artifacts/` mein likhti hai. Retraining ke baad running server restart karein taake in-memory model bhi naya ho. Research engine ki feature dictionary aur limitations [model card](backend/ml/README.md) mein hain.

```powershell
cd frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
```

React source edit karte waqt backend port 8000 par chala kar doosre terminal mein `npm.cmd run dev` karein. Vite same-origin API proxy karta hai. Production build ke baad FastAPI restart karein. Fully offline demo mein backend hi frontend serve karta hai. Linux par Python 3.12 environment banayein, requirements install karein aur isi uvicorn command mein venv ke `bin/python` ka istemal karein. Linux execution is release ka manual follow-up check hai.

## API aur configuration

| API | Purpose |
|---|---|
| `GET /api/status` • `POST /api/setup` • `POST /api/login` • `POST /api/logout` | First-run setup aur cookie session |
| `GET /api/dashboard` • `GET /api/observations?before_id=100&limit=25` | Latest state aur paginated observation history |
| `POST /api/simulate` • `POST /api/predict` | Scenario generate karna aur manual structured inference |
| `POST /api/events` • `PATCH /api/services/{id}` | Schedule aur service priority |
| `GET /api/incidents/{id}/history` • `GET /api/incidents/{id}/similar` • `POST /api/incidents/{id}/review` | Historical evidence, similarity, decisions |
| `POST /api/twin/preview` • `POST /api/twin/{id}/approve` | Isolated virtual backup trial aur approval |
| `GET /api/reports` • `GET /openapi.json` | Saved benchmark aur machine-readable API schema |
| `POST /api/lab/runs` • `POST /api/lab/runs/{id}/advance` • `GET /api/lab/runs/{id}/observations` | Chronological run, batch collection aur poori saved timeline |
| `POST /api/recovery/evaluate` • `POST /api/recovery/{id}/approve` • `POST /api/recovery/{id}/execute` • `POST /api/recovery/{id}/rollback` | Ranked candidates, admin approval, isolated execution aur reset |
| `GET /api/recovery/history` • `GET /api/reports/advanced` | Persisted actions, forecast aur recovery studies |

Example inference body:

```json
{"features":{"flows_per_sec":60,"failed_ratio":0.04,"unique_destinations":12,"mean_bytes_per_flow":985}}
```

Default database `runtime/campus.sqlite3` first launch par banta hai. Alag demo ya clean experiment ke liye PowerShell mein `$env:NETSAVIOUR_DB_PATH = "$PWD\runtime\demo-02.sqlite3"` set karke launcher chalayein. `NETSAVIOUR_SECURE_COOKIE=1` HTTPS deployments ke liye hai. Local HTTP demo ke liye default istemal karein. Locality boundaries loopback aur single-admin use ke liye design ki gayi hain. Backup ke liye launcher band karke poora runtime folder copy karein.

## Common problems

| Symptom | Hal |
|---|---|
| Python version ya platform error | `python --version` aur `python -c "import struct; print(struct.calcsize('P') * 8)"` se 3.12 aur 64 verify karein. Windows launcher available ho to `py -3.12 launcher.py` use karein. |
| Port busy | Pichhli app window use karein ya `python launcher.py --port 8766` chalayein. |
| Event active hai lekin load match nahin hua | Local time, selected service, elevated behavior aur expected devices dekhein. Evidence observation ke waqt ke schedule ko record karta hai. |
| Prediction unknown | Required fields aur units model card se milayein. Silent window, invalid ratio aur unsupported values par abstention expected hai. |
| Recovery preview ineffective | Server khud offline ho to backup edge endpoint ko restore nahin kar sakta. Link failure observation select karke compare karein. |
| Login pehle se configured hai | Isi database ka local account use karein. Fresh demonstration ke liye upar diya gaya naya database path choose karein. |
| `npm` par PowerShell script policy error | Windows par `npm.cmd` use karein. |
| Browser mein API 404 ya blank UI | Project root se correct server run karein. `frontend/dist/index.html` verify karein aur zaroorat par build karke backend restart karein. |

## Original project structure

```text
NETSAVIOUR-X/
  Start NETSAVIOUR X.cmd          Windows entry point
  launcher.py                     offline setup, localhost server, browser
  requirements*.txt               app aur research dependencies
  .gitignore
  backend/
    __init__.py
    main.py                       validated FastAPI endpoints
    auth.py                       password hashing aur local sessions
    db.py                         database connections aur migrations
    campus.py                     event matching, cases aur experiments
    simulator.py                  telemetry generator aur graph reachability
    migrations/001_initial.sql
    ml/
      __init__.py
      engine.py                   guarded inference
      assessment.py               A/B/C aur fault reasoning
      synthetic.py                offline campus-day generator
      train.py                    tuning, export aur evaluation
      replay.py                   bounded, file-only Zeek adapter
      example_conn.jsonl          explicitly synthetic replay example
      artifacts/model.json        fitted model
      artifacts/report.json       held-out metrics, design aur limits
      README.md                   feature dictionary aur model card
  frontend/
    package.json, package-lock.json, vite.config.js, index.html
    src/
      main.jsx, data.js, style.css
      workspace.jsx, visuals.jsx, intelligence.jsx, research.jsx
    test/data.test.js
    dist/                         built HTML, JS, CSS aur local fonts
  tests/
    test_api.py, test_ml.py, test_packaged_workflow.py
  docs/
    FYP-Guide.pdf, FYP-Guide.md, DIAGRAMS.md, VERIFICATION.md
    Dashboard.png                  verified exam scenario ka screenshot
  vendor/
    windows-lock.txt, windows-py312/   hashes aur 64-bit Python wheels
  runtime/                        first launch par local SQLite file
  .venv/                          first launch par offline runtime
```

Zeek replay ko alag CLI ke zariye run kar sakte hain. Bundled example ke chhote ya incomplete windows unknown hone chahiye. CLI addresses print kiye baghair aggregate features aur source deta hai. Original log ko SQLite simulator history mein merge nahin karta.

```powershell
python -m backend.ml.replay backend/ml/example_conn.jsonl --start 110 --end 130 --source simulated
```

## Project documentation

- [Version 2 technical report](docs/ADVANCED-TECHNICAL-REPORT.md) mein current architecture, nayi files, training, setup, database upgrade, evaluation, limitations aur FYP viva demo hain.

- [FYP guide](docs/FYP-Guide.pdf) mein problem statement, proposal, objectives, scope, requirements, technology, roadmap, diagrams, literature review framework, methodology, demo aur viva hain. Supervisor ke feedback ke liye [editable Markdown copy](docs/FYP-Guide.md) bhi hai.
- [System diagrams](docs/DIAGRAMS.md) mein editable architecture, data flow, use case aur ER diagrams hain.
- [Verification report](docs/VERIFICATION.md) mein executed checks, measured results aur outstanding research gates hain.
- [Dashboard screenshot](docs/Dashboard.png) mein verified browser run ke actual simulated records dikhte hain.
- [Database migration](backend/migrations/001_initial.sql) mein schema, constraints, indexes aur seed topology hain.

Repository ko apne Git account ke saath locally track karne ke liye extracted root mein `git init` aur `git status` chala sakte hain. Runtime state, research environments aur local credentials ignore kiye jate hain. Frontend build aur saved research artifacts release ke saath diye gaye hain.

