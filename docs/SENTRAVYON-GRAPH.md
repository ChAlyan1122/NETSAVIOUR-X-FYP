# ContraMind, APRE aur RISE

**Viva example.** Primary campus link down ho to standby route aur primary link repair dono foran service restore kar sakte hain. Agar standby route bhi baad mein fail ho, dono actions ke baad available options mukhtalif hote hain. SENTRAVYON pehle graph mein failure ki evidence dekhta hai, phir har eligible action ke baad wahi additional failures test karta hai. Admin ko recommendation ke saath actual path counts aur remaining options milte hain.

## Inputs, provenance aur output

Module ka input saved observation, us waqt ki campus topology aur independently measured NETSAVIOUR recovery candidates hain. Existing graph traversal, criticality rules aur allowlisted actions reuse hote hain. Output `contramind`, `apre` aur `rise` sections mein aata hai. Topology, missing flags, service ID, candidate action aur budget validate hote hain. Har experiment Python memory mein campus graph ki independent copy use karta hai. [Algorithm](../backend/assurance_graph.py) · [Editable policy](../backend/assurance_policy.json)

## ContraMind diagnosis ko kaise challenge karta hai

1. Existing diagnosis ki leading aur alternative components record hoti hain. Structural experiment family primary-link interruption, application-host outage, student-client outage aur in teeno ki absence cover karti hai. Application congestion aur suspicious-flow explanations apni original diagnosis mein available rehti hain.
2. Har hypothetical fault ki expected experiment reading calculate hoti hai. Chosen probe ki actual reading saved topology par measure hoti hai. Matching aur mismatching readings alag evidence lists mein hain. Har record ki source, diagnostic relevance aur observation timestamp available hai. Direct component state aur counterfactual graph measurement aik hi captured simulator ke evidence hain.
3. Agar raw availability flag aur snapshot component state disagree karein, system `contradicted` return karta hai. Multiple faults, missing flags, unmodelled outages, unknown services, insufficient budget ya unsupported telemetry par recovery support withhold hoti hai. Agar competing diagnosis graph aur available evidence se consistent ho to original aur revised component dono dikhte hain.
4. Measurements capture-time ki hain. Decision orchestration ko approval aur execution ke waqt latest matching-stream evidence, snapshot aur policy versions check karne hote hain. Human approval aur persisted execution original recovery workflow mein hote hain.

## APRE experiment selection

**Belief.** Chaar hypotheses ko ek-ek vote milta hai. Dashboard par recognized original lead ko policy ka aik additional vote milta hai. Current weights normalize hote hain. Yeh constrained single-fault model ki relative weights hain. In ko independently measured real-campus disease/failure prevalence ka matlab dena munasib nahin.

**Experiments.** Available experiments target service ke reachable clients ki count, primary link state, server state, student node state aur total reachable client/service pairs hain. Har hypothesis ke liye candidate outcome existing graph se calculate hota hai. Service endpoint aur criticality observation se resolve hote hain. Fixed lab actors aur allowlisted actions ki definitions campus template ke mutabiq hain.

**Utility.** Entropy `H(p) = −Σ pᵢ log₂ pᵢ` hai. Har distinct outcome ek group of consistent hypotheses banata hai. Expected information gain current entropy se weighted within-group entropy subtract karti hai. `U = expected gain in bits − 0.08 × cost units`. Component inspection ki cost 1, service path measurement ki 2 aur full-client census ki 3 units hai. Yeh operator-selected complexity estimates hain. Read-only probes repeatable hain aur running graph ko modify nahin karte.

**Update.** Best positive utility wala available probe execute hota hai. Mismatching hypotheses remove aur remaining weights normalize hoti hain. Per-step selected utility, measured outcome, expected outcomes aur entropy trace preserve hoti hai. Jab aik hypothesis bache, budget exhaust ho, koi useful probe na bache ya result supported family se bahar ho, adaptive run stop hota hai. Exhaustive control saare five probes chalata hai.

Adaptive experimental design aur active learning existing research areas hain. Golovin aur Krause kuch objectives ke liye adaptive greedy selection ki guarantees establish karte hain. Is project ki additive cost heuristic ke liye aisi guarantee establish karna baqi hai. [Golovin and Krause, JAIR 2011](https://ocs.aaai.org/Library/JAIR/Vol42/jair42-012.php)

## RISE survivability

| Decision | Calculation |
|---|---|
| Immediate recovery | Existing scoring policy se highest-ranked feasible action. Original trials restored paths aur collateral losses record karte hain. |
| Second-failure-aware | Among immediately eligible actions, highest measured survivability first, then immediate score for ties. |
| Escrow | Configured threshold pass karne wale eligible actions mein highest immediate score. Koi eligible choice na ho to defer. |

Har candidate ke liye common second failures original snapshot ke available components se select hote hain. Candidate ki choice ki wajah se test scenario set change nahin hota. Configured set standby link, primary link, access uplink, application host, student client, internet link aur access switch hai. Already-failed components second-failure set se exclude hote hain. Har scenario ki default weight 1 hai. Yeh research weights hain.

Repaired graph ki copy par aik extra component down hota hai. System critical-service reachability measure karta hai, phir **zero ya aik** follow-up action ki independent copies evaluate karta hai. Follow-up cost limit **2 units** hai. Path collateral loss karne wala ya no-gain follow-up count nahin hota. Defer tab optimal ho sakta hai jab critical paths available reh jaayen. Har scenario ki output mein failure component, immediately remaining critical paths ka fraction, feasible options, chosen follow-up aur resulting critical availability hoti hai.

`R(a,f)=1` jab allowed follow-up ke baad **har configured critical service tak har client-role ka path** available ho. `RISE(a)=Σ w(f)R(a,f)/Σ w(f)`. Agar critical service ya paired scenarios absent hon to score unavailable rehta hai. Default interactive minimum 0.50 hai. Study 0.65 par immediate aur escrow choices ka farq test karti hai. Time horizon one simulated discrete action hai. Graph mein wall-clock repair time, application login, queues aur actual infrastructure outages model karna future validation ka hissa hai.

## Experiments B, C aur D

Windows project root se experiment reproduce karein.

```powershell
python launcher.py --prepare-only
.\.venv\Scripts\python.exe -m backend.assurance_graph_study > graph-study.json
.\.research-env\Scripts\python.exe -m pytest -q tests/test_assurance_graph.py
```

Reduced experiment ke liye `study(reduced=True)` sirf pehle do held-out days per run karta hai. Full run mein seed **48127**, security model ke held-out days **54–71**, aur har episode ki pehli reading li gayi. Is tarah aik episode ki chaar adjacent windows ko chaar independent cases nahin gina gaya. 216 observations mein 17 primary, 9 server, 7 student aur 183 non-structural cases thay. Har comparison ko paired observations aur same graph milta hai. [Reproduction source](../backend/assurance_graph_study.py)

**B · Diagnosis.** Clean 33 structural cases par existing diagnosis aur challenged diagnosis dono ki top-1 aur top-2 count 33/33 aur mean reciprocal rank 1 thi. Controlled incorrect-lead condition mein wrong initial component jaan-boojh kar first place par insert hua. Original top-1 0/33, top-2 33/33, MRR 0.5. Challenge ke baad top-1 33/33 aur MRR 1 thi. Separate stress test mein contradictory link flag inject karne par 33/33 changes withhold huin. Visible simulated component states aur constructed errors ki wajah se field accuracy abhi independently validate karni hai.

**C · Experiment selection.** Sab selectors ne equal priors se start kiya. Random order reproducible per-episode seed se bana. Exhaustive reference ka larger five-probe budget report mein explicit hai.

| Method | Identified cases | Executed probes | Assumed cost units |
|---|---:|---:|---:|
| APRE adaptive, maximum 3 | 216/216 | 242 | 458 |
| Fixed order, maximum 3 | 216/216 | 242 | 458 |
| Random order, maximum 3 | 215/216 | 429 | 698 |
| Exhaustive, maximum 5 | 216/216 | 1,080 | 1,728 |

Adaptive aur configured fixed order dono is topology par same diagnostic result aur cost tak pohanchay. Probe counts sirf selected observations ke hain. Expected outcomes calculate karne ke liye hypothetical worlds par extra in-memory work hota hai. Per-policy elapsed time JSON mein reported hai.

**D · Paired second failures.** Tamam policies ne 33/33 initial structural incidents ke paths restore kiye. Har episode mein six initially distinct available components ne 198 paired second failures diye.

| Policy | Complete two-stage recoveries | Initial action cost units |
|---|---:|---:|
| Immediate | 124/198 | 58 |
| Second-failure-aware | 141/198 | 92 |
| Escrow at 0.65 | 141/198 | 92 |

Is campus graph aur test budget mein 17 additional scenarios mein critical paths restore huay aur initial configured cost 34 units barhi. Unconstrained survivability aur thresholded escrow yahan same choices tak pohanchay. Kisi aur topology, failure mix ya action budget par yeh tradeoff dobara measure karna hoga.
