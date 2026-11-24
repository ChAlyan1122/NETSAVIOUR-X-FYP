# DriftShield reviewed model promotion and rollback

Drift monitoring can recommend retraining. The model registry provides a separate, explicit operator workflow for evaluating a candidate security classifier, selecting it and returning to the previous version. The shipped model and report stay available in `backend/ml/artifacts`. Default execution continues to use that pair until an operator promotes a candidate.

## Supported candidate

A candidate directory contains `model.json` and `report.json` in the existing NETSAVIOUR format. This edition accepts the four-feature standardized logistic classifier, preserving the existing signed prediction explanations. Model kind, feature order, source, numerical coefficients, preprocessing scale, operating bounds, threshold, report identity and JSON format are validated. The report must identify the exact model-byte SHA-256 and chronologically disjoint training, validation and test groups.

The validator reads data-only JSON. The model and report may each occupy up to 4 MiB. Models built using a different feature schema, an undeclared data source or another estimator architecture require a separately reviewed runtime adapter and compatible explanation/evaluation contract.

## Independent comparison and decision criteria

Validation replays 384 generated campus windows from eight reserved groups, **1000–1007**, under seed **913017**. Both the active reference and candidate receive the exact same labeled windows. Candidate provenance must declare no use of those groups. An imported provenance claim still requires the researcher to preserve truthful training records.

The frozen local acceptance policy requires at least 98% valid-score coverage, no more than 1 percentage-point coverage loss, no more than 0.01 F1 loss, no more than 0.01 false-positive-rate increase, and no more than 0.01 Brier-score increase relative to the selected reference. The validation record includes confusion counts, unknown counts, coverage, F1, false-positive rate and Brier score for both models. An unsuccessful comparison is saved with its failed gates. Selection continues to use the existing reference.

These criteria are engineering acceptance margins for the synthetic lab. Repeated candidate tuning against the same reserved groups creates selection bias. A final independent capture or new held-out cohort remains necessary for a claim about campus deployment.

## Operator commands on Windows

Start a PowerShell terminal in the extracted project root. Prepare the normal offline runtime with `python launcher.py --prepare-only`. The commands below use the built-in Python runtime and standard-library tools.

```powershell
.\.venv\Scripts\python.exe -m backend.model_registry status
.\.venv\Scripts\python.exe -m backend.model_registry validate "C:\My Experiments\candidate"
.\.venv\Scripts\python.exe -m backend.model_registry promote "release-id-returned-by-validation"
```

After an approved promotion, stop and restart the application. `status` gives the selected release and model fingerprint. Each inference keeps its `model_sha256`, and assurance records include the active security model identity in their decision dependencies.

To undo the most recent selection, supply the currently selected release ID.

```powershell
.\.venv\Scripts\python.exe -m backend.model_registry rollback "currently-selected-release-id"
```

Restart the app after rollback. Rollback pops the recorded predecessor, preserving the complete transition log.

## Disposable classroom demonstration

Use `--registry` to test the workflow in a separate SQLite file. This command explicitly uses the shipped pair as a validation candidate, so the observed scores should be equal.

```powershell
.\.venv\Scripts\python.exe -m backend.model_registry --registry runtime\viva-models.sqlite3 validate backend\ml\artifacts
```

Promotion commands must use the same `--registry` argument. To start a separate test application using that selection, set `$env:NETSAVIOUR_MODEL_REGISTRY = "$PWD\runtime\viva-models.sqlite3"` before launch. A separate `NETSAVIOUR_DB_PATH` gives that test instance its own incident database.

## Consistency, integrity and rollback

The default registry file is `runtime/security-models.sqlite3`. Each immutable release stores its exact model and report bytes. A release identifier hashes both artifacts. SQLite transactions atomically switch a single active release pointer and append an operator transition. Competing promotion commands serialize. A repeat of the same promotion has no duplicate transition. A candidate validated against an older reference requires validation against the new active reference before promotion.

Every running Python process pins its first selected pair. Prediction and report reads therefore use the same captured artifacts throughout that process. A CLI promotion takes effect in a newly started server. The UI should display the running model's fingerprint, while the CLI status describes the next-launch selection.

Tampered or missing selected records produce an unavailable/unknown inference response. File permissions protect the operator-local registry. Its hashes establish byte identity and detect accidental changes. The SQLite history is writable by the same local account that owns the project.

The saved original recovery study compares a particular model/policy pair. After selecting a different model, its fingerprint guard requires the researcher to rerun the relevant study. Historic observations retain their original prediction and evidence.

## Verification

The registry tests cover empirical acceptance and rejection, invalid coefficients/schema, incompatible report hashes, overlapping data partitions, stale-reference promotion, idempotence, concurrent commands, rollback, corrupt artifacts, pinned pair reads and changing assurance dependency identity after server reload.

The combined registry, original ML, graph assurance and original recovery run completed 47 tests before a final excessive-integer input regression was added. It emitted the existing upstream Starlette TestClient deprecation warning.

```powershell
.\.research-env\Scripts\python.exe -m pytest -q tests/test_model_registry.py
```

A replay of the shipped classifier on the reserved 384 windows measured F1 **0.880**, false-positive rate **0.046875**, Brier score **0.05457** and full coverage. A constant low-probability candidate failed the F1 gate during the regression test. These checks exercise model management using existing trained coefficients. Training a new model remains the explicit research workflow described in the original model card.
