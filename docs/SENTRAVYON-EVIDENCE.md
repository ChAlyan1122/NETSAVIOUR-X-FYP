# GHOST-SIGNAL and SAME-NET

## Experiment design specified before execution

**E · Receipt coverage.** In eight fixed-seed lab runs, generate 32 intended local requests per run. Twelve have both independent receipts, eight have only a client receipt, six have only a server receipt, two have a client timestamp outside the supported envelope and four have neither receipt. Shuffle assignment and service association; deliver shuffled server events before delayed client batches and retry every submission. Compare unique requests visible in server-only monitoring and in the union of the two evidence sources against simulator ground truth. Count matches, incomplete evidence and criticality-weighted intent debt. Test whether visibility improves under this specified missingness pattern and report the attempts both sources miss.

**F · Semantic certification.** Across nine built-in campus scenarios and three seeds, replay three contract-preserving transformations per observation. Compare ordinary same-input repeatability with semantic consistency of the fitted classifier, event-aware assessment, diagnostic ranking and recovery strategies. Separate positive controls introduce a deterministic identifier-dependent classifier score discrepancy or recovery recommendation discrepancy into the evaluation harness only. A valid mirror should expose each planted dependence, and a changed policy or changed role should fail its equivalence check. Run counts, disagreements and elapsed computation measure this specific system and contract.

## Evidence contracts

GHOST-SIGNAL records only a random attempt UUID, service identifier and claimed client time in a voluntary browser journal. A separate authenticated local request endpoint stamps server time when it receives a probe. The campus application and selected service serve as the lab scope; this endpoint measures arrival at the recorder. It cannot measure whether the actual service processed a request. Interrupted mode deliberately journals intent without sending the probe. Synchronization matches by UUID and service and accepts identical retries. Identities with conflicting scope or previously synchronized client timestamps return an error and the transaction rolls back.

The browser uses IndexedDB plus a non-exportable local Web Crypto HMAC key. It checks each pending batch before sending. This detects local record corruption. Code running with the same origin and a compromised browser remain trust assumptions. The server treats synchronized data as a client claim. The app stores no request content, IP or private messages. It discards pending entries older than seven days on browser journal access. Server retention uses the trusted first receipt time; summary queries omit expired records, and authenticated receipt reads/writes purge them. Duplicate retries do not extend that period. After expiry a late submission can become a new incomplete observation; the system has no indefinitely retained identifier tombstones. The browser journal holds at most 500 pending attempts and a synchronization batch carries up to 100. Server storage holds at most 20,000 active attempts.

UAR reports matched, client-only, server-only and incomplete evidence. A client time more than ten minutes ahead of synchronization or more than seven days behind it enters the incomplete category. A missing client timestamp also enters that category. Timestamps do not serve as join keys. Intent debt equals the sum of configured service-criticality weights for client-only attempts. Incomplete evidence has its own count. Estimated invisible demand is null because no separately validated estimator is available.

SAME-NET re-evaluates the installed model and deterministic campus decisions on the original and mirror graph. Three versioned contracts support permuting graph row order, changing device display names, and consistently replacing topology identifiers that the allowlisted action engine does not address directly. Service IDs, client roles, graph adjacency, forecast context, criticality, allowed actions, incident history and features retain their meanings. A second validation inverts the mapping and compares attributes. Only the permitted display-name contract ignores device names. Missing model data or invalid model/policy fingerprints withhold a consistency claim.

The certificate stores observation reference, topology/input/history fingerprints, model fingerprint, decision-code and policy fingerprint, deterministic seed, inverse-aligned diagnostic outputs, ranked components, classifier score, candidate scores, selected action, comparison tolerance and reproduction request. A differing recommended action or ranked diagnostic order is recorded even when both classifier scores agree. Scores use an absolute tolerance of 1e-9 for classifier probabilities. Candidate output ranks, already-rounded recovery scores and discrete decisions are compared exactly. Identifier-dependent failures undergo greedy alias deletion. The resulting witness can be smaller than the initial transformation. Exact replay uses the original history context captured in the saved certificate and rechecks installed versions. Temporal forecasts are context from the saved observation; this single-observation contract does not replay a complete time series. The gate certifies the named transformations and decisions on the stored input.

## Local endpoints

| Endpoint | Purpose |
|---|---|
| POST `/api/ghost/probe` | Authenticated local request receipt for an attempt UUID and service |
| POST `/api/ghost/sync` | Transactional batch of client claims |
| GET `/api/ghost/summary?service_id=exam` | Current counts, weighted intent debt, quality notes and recent IDs |
| POST `/api/same-net/audit` | Evaluate a stored observation under one contract; optional expected model/policy hashes |
| GET `/api/same-net/history` | Recent certificate IDs and outcomes |
| GET `/api/same-net/certificates/{id}` | Complete saved certificate |
| POST `/api/same-net/certificates/{id}/replay` | Repeat with saved history and pinned fingerprints |

## Executed evaluation

Experiment E generated 256 attempts. Server receipts exposed 144, and the reconciled union exposed 224. The categories contained 96 matched, 64 client-only, 48 server-only and 16 incomplete records. Both sources missed 32 attempts. Current configured criticality weights produced intent debt 302. These are results under the prespecified synthetic missingness pattern.

Experiment F evaluated 81 clean mirrors. All 81 were consistent. The held-out alias seeds exposed all 27 planted classifier-score dependencies and all 27 planted downstream-recommendation dependencies. Identical-input repeatability exposed none of those 54 intentional dependencies. Greedy deletion retained one alias in every planted witness. The positive controls remain in the study harness.

All ten receipt/mirror tests passed, including actual authenticated API access, certificate persistence and exact replay, atomic conflict rollback, clock skew, retention, role/policy rejection and positive controls. The test runner emitted one upstream Starlette/HTTPX deprecation warning. Reproduce the study and tests from the project root.

```powershell
.\.venv\Scripts\python.exe -m backend.evidence_study
.\.research-env\Scripts\python.exe -m pytest tests/test_receipts_mirror.py -q
```
