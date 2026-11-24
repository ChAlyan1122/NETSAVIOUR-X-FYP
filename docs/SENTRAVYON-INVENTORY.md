# SENTRAVYON pre-implementation inventory

Inspected NETSAVIOUR X at Git commit `c3dad3e`, tagged `checkpoint-before-sentravyon`. The previous release recorded 48 backend tests, six frontend tests and Windows browser checks. The implementation uses FastAPI, React/Vite, SQLite migrations 001–003 and versioned JSON models. One local administrator authorizes graph recovery. Scope is the simulated campus and voluntarily supplied local evidence.

| Capability | Status at checkpoint | Integration point for this edition |
|---|---|---|
| Campus telemetry, history, topology | Existing and verified in simulator | Preserve source and timestamp. Add freshness and collector availability. |
| Authorized real traffic | Partially implemented | Bounded local Zeek JSONL replay exists. A campus collector and operator-provided external labels are unavailable. |
| Supervised threat detection and signed explanations | Existing and verified | Reuse fitted logistic model, input validation, model card and held-out evaluation. |
| Unsupervised behavioral anomaly score and encrypted-flow analysis | Partially implemented | Flow metadata available. Separate anomaly scoring from security labels and record metadata provenance. |
| NEXUS-Guard forecast and XAI | Existing and verified | Preserve 30/60-second calibrated models and chronological lab. |
| Root cause / NetDoctor, event correlation, criticality | Existing and verified | Preserve components, incident evidence and service policy. Add contradiction checks. |
| Twin, candidate comparison, approval, execution, rollback | Existing and verified | Extend the same graph and recovery runs with evidence and survivability gates. |
| Historical retrieval and outcome scoring | Existing and verified | Link assurance decisions to incidents and persisted recovery runs. |
| ContraMind, APRE, RISE | Missing | Evaluate competing hypotheses and second failures on independent graph copies. |
| GHOST-SIGNAL/UAR | Missing | Minimal client journal, server receipts, authenticated idempotent reconciliation. |
| SAME-NET/SEDC | Missing | Replay actual decisions under validated transformations, persist certificates. |
| DriftShield, TrustMesh | Missing | Monitor available features, labeled performance and evidence-based lab trust. |
| EdgeMind, PhishSathi | Missing, optional | Evaluate local-only extensions independently of graph approval. |
| SVRDP, expiry, certificates, research export | Missing | Persist decision dependencies, enforce gates on approve/execute, export study evidence. |
| Dashboard / packaging / authentication | Existing and verified | Extend the established hash routes and Windows offline kit. |
| Mininet/live investigation, independent model validity | Blocked by dependency | No provisioned emulator, authorized campus sensor feed or externally labeled incidents in repository. |
| Source setup on additional operating systems | Existing but unverified | Verified deployment target is Windows x64 and Python 3.12. |

Implementation order: persist compatible evidence contracts, extend the isolated twin and receipt recorder, integrate the existing approval lifecycle, connect the research panels, then run migration, behavioral, regression, browser and release checks. Edition outcomes and measured study results are recorded in the release report.
