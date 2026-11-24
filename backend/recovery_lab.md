# Recovery laboratory

NETSAVIOUR X ka recovery lab saved observation ki campus graph copy par chalta hai. Student, teacher aur administrator ke virtual devices se teen campus services tak reachability check hoti hai. Har candidate ko wahi baseline dobara milta hai. Is se pehle trial ki tabdeeli agle trial ka result affect nahin karti.

## Demonstration

1. Local administrator se sign in karein aur **Primary link failure** run karein. Dashboard mein exam portal aur student records par asar dekhein.
2. Recovery screen mein isi observation ko chun kar strategies evaluate karein. Baseline mein 3/9 client-service pairs reachable hone chahiye. Backup aur primary link restore, dono graph mein 9/9 tak le jaate hain. Configured action aur risk cost backup ko is case mein pehle rakhti hai.
3. **Backup path** approve karein. Trial ka status approved hoga. Ab execute karein. System saved baseline par allowlisted action dobara chalata hai aur actual graph ko independently measure karke projected result se milata hai.
4. Incident history mein trial, administrator, waqt aur verification dekhein. Jab latest technical case ke sab modeled paths restore ho jate hain, system case mein virtual recovery record kar ke usay resolve karta hai. Manual probes aur original monitoring reading apni jagah rehti hain.
5. Rollback karke saved baseline aur current graph compare karein. Agar closure isi trial ne ki thi aur baad mein kisi ne case review nahin kiya, pehli incident state restore hoti hai. Baad ki administrator review apni jagah rehti hai.
6. **Server unavailable** aur **Device offline** par experiment dohrayein. Server ko online karne aur student lab reconnect karne ke results alag milenge. Sirf latency/loss ho aur tamam modeled paths available hon to default recommendation defer hai.

## Strategy ranking

Har graph mein client-to-service pair ke liye breadth-first traversal bataata hai ke koi enabled route milta hai. Criticality weights priority configuration se aate hain. Har successful pair ka weight us service ke level ke barabar hota hai. Weighted availability successful pairs ka total weight tamam modeled pairs ke total weight se divide kar ke milti hai.

Default score **100 × weighted availability gain − action cost − operational risk cost − 15 × lost pairs + historical adjustment** hai. Cost units editable policy assumptions hain. Agar isi service aur classification ke purane, alag cases mein yeh action chal chuka hai to un ke verified, failed aur rolled-back outcomes se bounded adjustment milta hai. Yeh nearest-case evidence hai. Model retraining alag process hai.

Approval ke liye action allowlist mein hona, graph state change karna aur kisi doosre pair ko lose kiye baghair aik ya zyada paths restore karna zaroori hai. Defer baseline ko preserve karta hai aur execution ki zaroorat nahin hoti. Rang aur status ke saath audit timestamp bhi save hota hai. Aik approve/execute request dobara aane par same-stage command ke liye duplicate execution log nahin banta.

## Measurements

| Field | Meaning |
|---|---|
| `reachable_pairs` / `total_pairs` | Student, teacher aur admin se exam, records aur internet service ki virtual connectivity |
| `weighted_availability` | Har service ki configured criticality se weighted client-path fraction |
| `critical_availability` | Critical services ke reachable client paths ka fraction. Agar critical service defined na ho to null |
| `service_status` | Access switch se service endpoint tak graph reachable/unreachable |
| `baseline_telemetry` | Original observation ka RTT, loss aur throughput |
| `duration_ms` | Local CPU par graph execution aur verification ka elapsed waqt |

Trial graph mein RTT, bandwidth queue, application login aur process boot time model nahin kiye gaye. In ke post-change numbers unavailable hain. Real service SLA aur administrator response time ke liye instrumented emulator ya independent lab evidence chahiye.

## Reproducible comparison

Project root par installed runtime se chalayein.

```powershell
.\.venv\Scripts\python.exe -m backend.recovery_study
```

Study temporary SQLite database aur canonical inventory use karti hai. Apne project ki current case history ko source banane ki zaroorat nahin padti. Old intrusion experiment ke wohi 18 held-out synthetic days, seed aur 864 windows har comparison mein istemal hote hain. Results `backend/recovery_report.json` mein hain. Simulated trials mein administrator approval assumed hai.

| Strategy | All paths restored, among 132 impaired windows | Restored client/service pairs | Critical-path reachability after trial | Configured action cost |
|---|---:|---:|---:|---:|
| A, threshold diagnosis + legacy backup | 41 | 246 | 91.63% | 41 |
| B, ML diagnosis + legacy backup | 35 | 210 | 90.93% | 35 |
| C, full menu ranked by verified gain and cost | 132 | 708 | 100.00% | 232 |
| Same full menu, first feasible strategy in fixed order | 132 | 708 | 100.00% | 368 |

Ranked menu aur fixed-order menu ne same reachability hasil ki. Is run mein ranking ki measured value configured cost mein thi. 68 primary-link failures mein backup ka configured cost primary repair se kam tha. Score ka cost real paisa ya real elapsed maintenance time represent nahin karta. Kisi policy ne intact graph par change apply nahin kiya. Single injected structural cause ki top-ranked component check 68/68 primary, 36/36 server aur 28/28 client windows mein match hui. Diagnosis ko directly simulated component flags mil rahe thay. Repeated windows aik hi episode se aa sakti hain.

## Integration

- `recovery_graph.py` recorded graph validate karta, existing reachability traversal chalata aur har action ko isolated copy par assess karta hai.
- `recovery_policy.json` score weights aur human-selected action/risk costs deta hai. Criticality weights shared priority rules se aate hain.
- `recovery.py` evaluates, approves, executes, verifies, audits aur rolls back. History case aur prior observation se linked hai.
- `migrations/003_recovery.sql` run snapshots aur append-only transition events add karti hai. Purani backup-only experiments purane routes par accessible hain.
- `recovery_study.py` same windows par legacy, ranked aur same-menu fixed-order outcome comparison reproduce karta hai.
- Authenticated routes `POST /api/recovery/evaluate`, `POST /api/recovery/{id}/approve`, `POST /api/recovery/{id}/execute`, `POST /api/recovery/{id}/rollback`, `GET /api/recovery/history?incident_id={id}` aur `GET /api/reports/advanced` hain. Evaluate body mein `observation_id`, aur approve body mein `action` bhejein.
