# NETSAVIOUR X | FYP guide

## 01  /  Proposal | Exam traffic ko kaise samjhein?

NETSAVIOUR X ek laptop par chalne wali campus network lab hai. Is ka sawal yeh hai ke exam ka schedule alert triage ko kitna behtar bana sakta hai.

**Project title**  
A Context-Aware Machine Learning Framework for Intelligent Cyber Threat Detection, Network Fault Diagnosis, and Critical Service Continuity in Smart Campuses.

### Refined problem statement

Campus ke exam portal par ek hi waqt mein bohat se students login karte hain. Traffic barhta hai. Yahi izafa kisi kharabi ya suspicious activity ke saath bhi aa sakta hai. Sirf volume dekh kar alert banane se administrator ko yeh pata nahin chalta ke pehle kis cheez ki jaanch kare. Anomaly-based monitoring aam rawayye ke profile se farq dhoondti hai. [1]

Is project mein hum test karte hain ke waqt, affected service, expected participants aur health readings ko ML score ke saath dekhne se unnecessary alerts kitne badalte hain. Saath hi hum naapte hain ke scheduled event ke dauran suspicious windows kitni dafa miss hoti hain.

### Teen measurable objectives

|  |  |
| --- | --- |
| 01 | Har simulated observation ko time, service, flow features aur source ke saath save karna. Admin usi record ka faisla baad mein dekh sake. |
| 02 | A, B aur C ko aik hi held-out data par chalana. False alarms, missed suspicious windows aur fault classification ko alag naapna. |
| 03 | Link failure par critical services ka asar dikhana. Admin isolated twin mein backup path ka result original state se compare kar sake. |

> **Proposed contribution**  
> Contribution ek explainable integration aur us ka reproducible experiment hai. Research claim tabhi banega jab independent evidence bhi is result ko support kare.

## 02  /  Scope & requirements | Milestone ki hadd

Actor laptop par sign in karne wala campus administrator hai. Supervisor wahi demo dobara chala kar records aur model comparison check kar sakta hai.

| ID | Functional requirement | Acceptance check |
| --- | --- | --- |
| FR1 | Admin account create kare, sign in kare aur private API access kare. | Session ke baghair dashboard API access deny ho. |
| FR2 | Scenario chun kar observation save kare. History aur topology dekhe. | Reload par wahi saved observation mile. |
| FR3 | Valid flow features ko score kare aur incomplete input ko unknown dikhaye. | Kisi missing feature par probability khaali ho. |
| FR4 | Service aur time ke saath event banaye. Expected load aur security evidence dono dekhe. | Exam ke dauran suspicious window investigation ke liye aaye. |
| FR5 | Fault symptoms, service impact, case history aur recovery decision dekhe. | Admin decision alag record ho. Twin ki tabdeeli simulation tak rahe. |
| FR6 | Saved comparison se A/B/C ke metrics dekh sake. | Report test groups, source aur denominators identify kare. |

### Non-functional requirements

**Locality.** Demo laptop ki loopback connection par chale. **Persistence.** Restart ke baad incidents aur event schedule recover hon. **Explainability.** Har decision ke saath reason aur available evidence mile. **Integrity.** Password hash ho, timestamps time zone ke saath hon aur inference invalid data par abstain kare.

### Agla scope

Pehla release simulator, event decisions aur investigation workflow ko cover karta hai. Independent public data validation agla research gate hai. Linux VM mein Mininet, Zeek collection aur campus pilot baad ke alag milestones hain.

## 03  /  System design | Data ka rasta

Ek observation simulator se dashboard tak neeche diye gaye raaste se jaati hai. Scheduled event ko admin pehle database mein save karta hai.

### Architecture aur level-1 data flow

- **Campus simulator** (10-second flow window aur health readings) → **ML inference** (Validated features se security score) → **Decision engine** (Score, health aur matched event)
- **Decision + evidence** (Triage, symptoms, service impact) → **SQLite** (Observation aur incident persist) → **React dashboard** (FastAPI se JSON read aur display)
- **Offline training** (Grouped data aur model tuning) → **Saved artifacts** (Model parameters aur evaluation) → **FastAPI / reports** (Inference aur saved comparison)

Pehli row ka decision doosri row ka input hai. Teesri row offline pipeline hai. Har page kholne par training dobara chalane ki zaroorat nahin hoti.

### Use cases aur level-0 boundary

- **Administrator** (Browser se authenticated request) → **NETSAVIOUR X** (Schedule event / run scenario) → **Administrator** (Evidence dekh kar incident review)
- **Administrator** (Failure ke baad action choose kare) → **Digital twin** (Approval ke saath virtual trial) → **Administrator** (Before / after service impact)

### Ek request ki misaal

React simulation request bhejta hai. FastAPI input validate karta hai, simulator ki reading banata hai aur saved event ka time aur service match karta hai. ML result aur diagnosis SQLite mein save hote hain. Dashboard API se wapas wahi saved result aata hai. Inference endpoint manual feature input ke liye bhi available hai.

## 04  /  Technology & feasibility | Laptop par chalne ka raasta

Windows par pehle simulator chalana asaan hai. VM aur physical network hardware ko install karna is demo ki dependency nahin hai.

| Technology | Kya karti hai aur kyun chuni gayi |
| --- | --- |
| Python + FastAPI | Python simulation aur backend logic chalata hai. FastAPI browser ki requests ko validate karke local Python functions tak laata hai. |
| SQLite | Aik database file mein events, sessions aur readings save hoti hain. Student ko alag database service install nahin karni parti. |
| React + Vite | React existing records ko filter aur display karta hai. Vite frontend source se browser assets banata hai. Prepared build backend ke saath aata hai. |
| Scikit-learn + NumPy | Training data par feature scaling aur classifier fit karte hain. Saved parameters se runtime prediction chhoti aur repeatable rehti hai. |
| Pytest + frontend tests | Backend ke decisions aur endpoints ko test karte hain. Frontend tests user-facing calculations aur interactions ke relevant checks chalate hain. |
| Git | Source aur experiment settings ka version rakhne ke liye. Database, administrator credentials aur local environments ko commit se bahar rakhein. |
| Mininet + Zeek | Mininet Linux mein virtual hosts aur links banata hai. Zeek conn.log mein connections ka record deta hai. Future adapter ko time windows aur exact feature definitions match karni hongi. [5, 6] |

> **Is laptop par feasibility**  
> Setup check mein 13.9 GiB RAM total aur lagbhag 2.2 GiB available thi. C: par taqriban 11 GiB khaali the. Yeh aik waqt ki reading hai. Simulator se shuru karne par VM ke liye memory reserve nahin karni parti.

## 05  /  Related work | Dataset kis sawal ke liye?

Public flow datasets security labels de sakte hain. Campus timetable, expected students aur service health ko alag evidence chahiye.

| Source | Review mein kya record karein |
| --- | --- |
| NIST SP 800-94 [1] | Anomaly profiles aur alerts ka background. Literature review mein poochhein ke operational change par profile kaise behave karti hai. |
| UNSW-NB15 [2] | Agli external validation ke liye selected source. Original CSV, Argus aur Bro files timestamps aur flow-level analysis ke liye inspect ki ja sakti hain. Capture lab ka hai. |
| NF-UQ-NIDS [3] | Multiple standardized NetFlow sources se cross-dataset comparison ka mauqa milta hai. Version aur fields confirm karna zaroori hai. Bari collection ko chunks mein parhein. |
| CIC-IDS2017 [4] | Documented capture days aur labeled flows temporal holdout ke liye candidate hain. Capture-day artifacts ka asar alag check karein. |
| CICIoT2023 [8] | IoT devices par focus karta hai. Is campus portal experiment mein IoT topology shaamil karne ki zaroorat filhaal establish nahin hui. |

### External validation protocol

Original UNSW capture files, terms, version aur checksum record karein. Ek hi 10-second observation unit, failed-connection definition aur bytes convention ko field-by-field map karein. Kisi missing field ko zero na banayein. Jahan mapping mumkin na ho coverage report karein ya compatible feature set par training aur inference dono update karein.

Labels ko separate rakhein. Mixed windows ke liye aggregation policy pehle register karein. Capture ya din ke hisaab se split karein. Duplicate windows aur time overlap ko inspect karein. Simulated timetables ko public security labels dekhe baghair generate karein, aur on-time, wrong-service aur missing-event conditions bhi evaluate karein. [7]

> **Literature review worksheet**  
> Har study ke liye source, capture dates, feature unit, labels, split, class balance, false-positive definition aur limitation likhein. Apni proposed integration ko is evidence se compare karein.

## 06  /  Storage & data model | Database ki bunyaad

Har observation aik timestamped snapshot hai. Agar admin baad mein priority edit kare to purani reading ka us waqt ka result usi record ke saath rahega.

### Entity relationships

- **services** (1 service se kai events) → **events** (Matched schedule entries) → **observation_events** (Event aur observation ka join)
- **devices / links** (Graph ke endpoints) → **services** (Device par hosted service) → **observations** (Service ki time-based readings)
- **observations** (Aik reading ka result) → **incidents** (0 ya 1 case per reading) → **incident_actions** (Case ki review history)

| Table | Kis kaam ke liye |
| --- | --- |
| users, sessions, login_failures | Admin ka password hash, session ka digest aur recent failed sign-ins. Session ki expiry aur login limits apply hoti hain. |
| devices, links, services | Topology ke nodes aur edges. Service ka endpoint device aur priority 1 se 3 tak. P1 pehle investigate hoti hai. |
| events, observation_events | Event ka waqt, service, participants aur behavior. Join table batati hai kis observation ke waqt kaunsa event match hua. |
| observations | Har simulated window ke features, health, ML score, A/B/C decisions aur evidence. Numeric features snapshot ke JSON payload mein rehte hain. |
| incidents, incident_actions | Review ki zaroorat wali observation ka case. Har admin action ke saath user, time, status aur result ki history. |
| experiments | Original reading, backup-path preview, before/after service status aur approve karne wala administrator. |

Foreign keys references protect karti hain. UNIQUE observation_id aik reading par duplicate incident rokta hai. Time aur service indexes history aur schedule lookup mein madad dete hain. Numbered SQL migrations SQLite user_version ke zariye apply hoti hain. Full ER diagram aur exact SQL source package mein hain.

## 07  /  Experimental design | Fair comparison kaise karein?

Har approach ko wohi test windows milti hain. Scenario ka naam ya target label model ko input mein dena data leakage hota. Inference mein chaar measured features istemal hote hain.

| Approach | Decision ka logic |
| --- | --- |
| A / Rules | Failure ratio, destination count, load aur health thresholds. Training ki zaroorat nahin. |
| B / ML | ML security score, same health aur load checks, timetable ke baghair. Health checks common rakhne se B aur C mein calendar ka asar isolate hota hai. |
| C / Context | B ka hi security score. Agar healthy elevated load observed service, waqt, expected behavior aur participants se match kare to triage expected load ban sakti hai. |

### Observation aur split

Har window 10 seconds ki hai. Features flows per second, failed flow fraction, distinct destination count aur average bytes per flow hain. Seeded generator routine, exam load, event ke bahar aur andar suspicious activity, technical failure aur ambiguous degradation banata hai. Kuch benign aur suspicious profiles overlap karte hain.

42 synthetic campus-days training ke liye, agle 12 validation aur aakhri 18 test ke liye hain. Aik hi episode ke windows aik hi split mein rehte hain. Validation security F1 se candidate select hota hai. Test set selection mein istemal nahin hota. Real campus capture ke liye independent validation abhi chahiye.

### Metrics ko alag parhein

**Security FPR** benign windows mein security-review flags ka hissa hai. **Precision** flagged windows mein truly suspicious ka hissa hai. **Recall** tamam suspicious windows mein se pakri gayi windows ka hissa hai. **F1** precision aur recall ka harmonic mean hai. Confusion matrix TN/FP aur FN/TP ki counts deti hai.

**Unnecessary alert rate** routine aur genuine expected-load windows par nikle extra alerts ko naapta hai. **Incident accuracy** poori triage class match karti hai. **Detection delay** episode shuru hone se pehli flagged window ki end tak simulated waqt hai. Missed episodes aur compute time ko alag report karein.

## 08  /  Development roadmap | Implementation ka sequence

Har milestone ka aik acceptance check hai. Neeche future phases ki tartib proposed hai. Independent outcome dekh kar model aur calendar rules revise kiye ja sakte hain.

| Phase | Kaam | Completion check |
| --- | --- | --- |
| 1. Local telemetry | FastAPI, SQLite, simulation, administrator account, topology aur monitoring. | Clean setup se reading create karein aur restart ke baad record dobara dekhein. |
| 2. Inference + context | Saved classifier, feature validation, schedule matching, evidence aur A/B/C outputs. | Same elevated load ko event se pehle aur during compare karein. Suspicious input bhi chalayein. |
| 3. Diagnosis + continuity | Faults, incident memory, service priorities, isolated backup-path comparison. | Link failure mein affected services dekhein. Server-down mein backup ki hadd bhi check karein. |
| 4. External validation | Selected UNSW captures map karein. Generator aur real dataset ke results alag report karein. | Reproducible manifest, checksum, bounded sample, rejected rows, held-out confusion matrices. |
| 5. Virtual lab | Ubuntu VM, Mininet topology aur Zeek telemetry adapter ko dashboard ke source contract se jorein. | Simulated aur observed records alag dikhayein. Link disruption aur recovery ka time measure karein. |
| 6. Final evaluation | Multiple seeds, missing schedules, alternate thresholds aur independent cases se robustness dekhein. | Group-wise uncertainty, negative findings, final thesis, slides aur recorded demo. |

### Repository mein kahan dekhein?

**backend/** API, auth, database, simulator aur context coordination. **backend/ml/** feature validation, training, inference aur artifacts. **frontend/** React source aur prebuilt interface. **tests/** regression checks. **docs/** diagrams, verification aur yeh guide. **vendor/** Windows runtime packages. README mein file map aur commands hain.

## 09  /  Supervisor demonstration | Saat minute ki live demo

Demo fresh database ke saath shuru karein. Agar pehle se exam schedule ho to naya isolated database path use karein. Purana project data mehfooz rahega.

| Time | Kya dikhana aur samjhana hai |
| --- | --- |
| 0:00 | Launcher kholein, apna local admin banayein. Overview aur topology par source aur device roles dikhayein. Normal sample run karein. |
| 1:00 | Exam ka event banane se pehle Exam load run karein. Baseline aur proposed screen par unexplained load ka evidence dekhein. |
| 2:00 | Abhi se pehle shuru aur aage khatam hone wala event save karein. Examination Portal, 150 expected devices aur elevated behavior chunein. Exam load dobara run karein. B aur C ka farq dikhayein. |
| 3:00 | Exam ke dauran suspicious scenario run karein. Prediction aur context match dono dekhein. Alert evidence ko ML score aur admin ke final decision se alag parhein. |
| 4:00 | Link failure run karein. Loss, unavailable path aur affected services dekhein. Incident khol kar investigation action save karein. Doosri similar reading ke saath past case match dekhein. |
| 5:00 | Digital Twin mein backup path preview karein. Before aur after mein exam aur records service compare karein. Approve karke trial ka audit dekhein. Server offline ho to backup route ka result mukhtalif hota hai. |
| 6:00 | Reports mein held-out windows, FPR, recall, false alerts aur detection delay discuss karein. Yeh simulated experiment hai. Public dataset follow-up batayein. |

### Presentation outline

1. Campus problem aur example   /   2. Research question aur related work   /   3. Architecture aur data contract   /   4. Live exam and failure demo   /   5. Evaluation design   /   6. Measured results aur limitations   /   7. Independent validation ka next experiment.

## 10  /  Viva preparation | Supervisor ke sawaal

Jawab apni live demo ki reading, model card aur held-out results se jorein. Jo result measure nahin hua usay proposed work kehna research ki sahi practice hai.

| Sawaal | Mumkin jawab |
| --- | --- |
| Exam ke waqt traffic double ho jaye to kya classification hogi? | Volume akela kaafi nahin. Active exam ka service, participants aur expected behavior check hoga. Suspicious prediction ya fault evidence apni priority rakhta hai. |
| Model confidence ko kaise parhein? | Score synthetic training labels se resemblance batata hai. Real campus par attack probability ke liye calibration aur independent ground truth chahiye. |
| Random row split kyun avoid kiya? | Aik episode ki lagataar windows milti-julti hoti hain. Dono sides par wahi episode performance barha kar dikha sakta hai. Hum poore campus-day groups alag rakhte hain. |
| B aur C ki security recall barabar kyun ho sakti hai? | Dono security rule aur cutoff share karte hain. Calendar ka targeted asar high-volume triage par hai. False security alarms aur unnecessary operational alerts ki definitions alag hain. |
| Connection ka fail hona attack prove karta hai? | Failure endpoint outage, link problem ya doosri activity se aa sakta hai. Hum health indicators aur security score ko evidence ke saath dikhate hain. Admin corroboration record karta hai. |
| Twin ki successful recovery ka matlab? | Stored snapshot ki virtual graph mein route mil gaya. Application login, database integrity aur production recovery ko alag measure karna hoga. |
| Agar proposed method behtar na ho? | Missed events, incorrect matches aur false alarms scenario-wise dekhein. Test set par threshold tune karne se result optimistic ho sakta hai. Naye held-out groups par revised design test karein. |

## 11  /  Measured results | Experiment mein kya mila?

18 held-out synthetic campus-days ki 864 windows par teenon approaches compare ki gayin. Validation par select hone wala model Standardized logistic regression C=1.0 tha.

| Metric | A / Rules | B / ML | C / Context |
| --- | --- | --- | --- |
| Security accuracy | 90.2% | 94.1% | 94.1% |
| Security precision | 98.1% | 93.7% | 93.7% |
| Security recall | 71.9% | 88.2% | 88.2% |
| Security F1 | 83.0% | 90.9% | 90.9% |
| Security false-positive rate | 0.7% | 3.0% | 3.0% |
| Unnecessary operational alerts | 53.7% | 53.7% | 14.9% |
| Exact incident classification | 72.1% | 76.6% | 88.2% |
| Unplanned load identification | 100.0% | 95.0% | 75.0% |
| Detection delay, median | 10.0 s | 10 s | 10 s |
| Missed / positive episodes | 14 / 72 | 3 / 72 | 3 / 72 |

B ne 268 quiet windows mein 144 unnecessary alerts diye. C ne unhi windows mein 40 diye. B aur C ki security recall ek jaisi hai kyun ke dono aik hi classifier aur cutoff use karte hain.

Unnecessary alert rate mein C minus B ka paired difference -38.8 percentage points tha. Poore din sample karne wale 1,000 bootstrap runs ka 95% interval -47.1 se -30.6 points raha.

> **Interpretation**  
> Group holdout ek hi generator ki nai episodes test karta hai. Calendar match ki probability bhi design ka hissa hai. Unplanned load ki row dekhein ke wrong event match kitna costly ho sakta hai. Real campus par benefit aur recall ko independent observations se establish karna baqi hai.

## References  /  Primary materials | Sources aur next reading

References ke numbers guide mein diye gaye hain. Neeche source title par click karke asal documentation ya dataset description khol sakte hain.

**[1] [NIST SP 800-94. Guide to Intrusion Detection and Prevention Systems](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-94.pdf)**  
Karen Scarfone aur Peter Mell. Anomaly profiles aur monitoring background.

**[2] [UNSW Canberra. The UNSW-NB15 Dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset)**  
Data owners ki description, source file formats aur labels.

**[3] [University of Queensland. Machine Learning-Based NIDS Datasets](https://www.cyber.uq.edu.au/project/machine-learning-based-nids-datasets)**  
Sarhan aur collaborators ke NetFlow feature sets aur dataset versions.

**[4] [University of New Brunswick. CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html)**  
Capture schedule, labeled traffic aur collection methodology.

**[5] [Mininet Project. Overview](https://mininet.org/overview/)**  
Linux virtual hosts, switches, links aur emulator ki capabilities.

**[6] [Zeek Project. conn.log](https://docs.zeek.org/en/v8.0.9/logs/conn.html)**  
Connection record ki official fields aur interpretation.

**[7] [Scikit-learn. Common pitfalls and recommended practices](https://scikit-learn.org/stable/common_pitfalls.html)**  
Train-test isolation, transformations aur leakage prevention.

**[8] [University of New Brunswick. CICIoT2023](https://www.unb.ca/cic/datasets/iotdataset-2023.html)**  
IoT testbed, devices aur evaluation scope.

> **Apna evidence dobara check karein**  
> Saved report aur model artifact backend/ml/artifacts/ mein hain. Commands, actual tests aur coverage limits project ke README aur docs/VERIFICATION.md mein milenge.

