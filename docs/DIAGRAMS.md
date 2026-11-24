# NETSAVIOUR X • system diagrams

Yeh diagrams Mermaid-compatible Markdown viewer mein render hotay hain. FYP guide mein in ka offline illustrated version aur Roman Urdu explanation bhi hai.

## Version 2 · From an observation to a verified recovery

```mermaid
flowchart LR
    M[Manual scenario] --> O[Observation]
    T[Ordered 10-second lab windows] --> O
    T --> F[Calibrated 30 or 60 second fault model]
    O --> S[Flow security classifier]
    F --> X[Signed model explanations]
    S --> X
    F --> I[Case correlation and priority]
    S --> I
    E[Event schedule] --> I
    O --> G[Recorded topology and client paths]
    G --> D[Ranked diagnostic hypotheses]
    D --> I
    I --> H[(SQLite incident history)]
    H --> R[Compare five isolated strategies]
    G --> R
    P[Critical-service weights] --> R
    R --> A[Administrator approval]
    A --> V[Execute and verify chosen graph change]
    V --> H
    V --> B[Rollback]
    B --> H
    H --> UI[Existing campus dashboard]
    X --> UI
```

Aik incident ki har reading, us waqt ki topology, recommended action, approval aur outcome ko SQL keys jorti hain. Timed run ko dobara kholne par poori sequence available hoti hai. [Forecast model card](../backend/ml/forecast/README.md) · [Recovery measurements](../backend/recovery_lab.md)

## Original monitoring components

```mermaid
flowchart LR
    UI[React dashboard] <--> API[Local FastAPI]
    API --> SIM[Seeded campus simulator]
    SIM --> OBS[10-second features and health]
    OBS --> ML[Inference]
    TRAIN[Offline experiment] --> MODEL[Saved JSON model]
    MODEL --> ML
    ML --> DEC[Risk and fault assessment]
    OBS --> DEC
    API --> EVENT[Event matching]
    DB[(SQLite)] --> EVENT
    EVENT --> DEC
    DEC --> DB
    API <--> DB
    API --> TWIN[Backup path on a graph copy]
    TWIN --> DB
    TRAIN --> RESULTS[Held-out report JSON]
    RESULTS --> API
```

## Data flow

```mermaid
flowchart TD
    Admin -->|Schedule, service priority or scenario| API[Validate authenticated request]
    API -->|Event or settings| Store[(SQLite)]
    API -->|Scenario choice| Generator[Generate telemetry]
    Generator -->|Features and health only| Assess[Score and assess]
    Store -->|Matching event scope| Assess
    Model[Saved model] --> Assess
    Assess -->|Timestamp, predictions, decisions, evidence| Store
    Store -->|Historical observations and cases| Dashboard
    Dashboard -->|Evidence, hypotheses and comparisons| Admin
    Admin -->|Review or approve simulated trial| API
```

## Administrator use cases

```mermaid
flowchart LR
    A((Administrator))
    A --> Login([Create account or sign in])
    A --> S([Schedule operational event])
    A --> R([Run telemetry scenario])
    A --> P([Inspect prediction and evidence])
    A --> D([Diagnose service impact])
    A --> M([Review similar cases and record action])
    A --> T([Preview and approve virtual experiment])
    A --> E([Inspect A/B/C comparison])
    Researcher((Researcher)) --> Train([Reproduce training and evaluation])
    Train --> E
```

## Relational model

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : owns
    USERS ||--o{ INCIDENT_ACTIONS : records
    USERS o|--o{ EXPERIMENTS : approves
    DEVICES ||--o{ LINKS : source
    DEVICES ||--o{ LINKS : target
    DEVICES ||--o{ SERVICES : hosts
    SERVICES ||--o{ EVENTS : protects
    SERVICES ||--o{ OBSERVATIONS : monitored
    SERVICES ||--o{ INCIDENTS : affected
    OBSERVATIONS ||--o{ OBSERVATION_EVENTS : matches
    EVENTS ||--o{ OBSERVATION_EVENTS : explains
    OBSERVATIONS ||--o| INCIDENTS : creates
    INCIDENTS ||--o{ INCIDENT_ACTIONS : history
    OBSERVATIONS ||--o{ EXPERIMENTS : baseline
    USERS ||--o{ LAB_RUNS : starts
    LAB_RUNS o|--o{ OBSERVATIONS : groups
    OBSERVATIONS ||--o| INCIDENT_OBSERVATIONS : evidence
    INCIDENTS ||--|{ INCIDENT_OBSERVATIONS : includes
    OBSERVATIONS ||--o{ RECOVERY_RUNS : evaluated
    INCIDENTS o|--o{ RECOVERY_RUNS : addresses
    RECOVERY_RUNS ||--|{ RECOVERY_AUDIT : audit
```

`login_failures` aik standalone time-indexed throttle table hai. Exact constraints, sample topology aur indexes [migration](../backend/migrations/001_initial.sql) mein hain. Future migration ka naya numbered SQL file banayein aur previous-version database ki copy par upgrade test karein. Existing numbered files ko published release ke baad freeze rakhein.
