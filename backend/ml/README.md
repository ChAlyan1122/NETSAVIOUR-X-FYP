# Flow model aur research experiment

## Data ka matlab

Dashboard ka security score 10-second observation window ke liye hai. Sensor ke ek scope mein tamam finalized flow records ko unke start time se window mein rakha jata hai. Misal ke taur par, 1,800 records in 10 seconds ka rate 180 flows/s hai. Window simulator aggregate measurements seed se banata hai. Is milestone mein kisi university se traffic collect nahin hua.

| Feature | Unit aur definition |
|---|---|
| `flows_per_sec` | Window ke flow records / 10 seconds. |
| `failed_ratio` | Unsuccessful connection attempts / tamam observed attempts, range 0–1. Ye packet-loss percentage se alag measurement hai. |
| `unique_destinations` | Isi window mein distinct destination addresses ki ginti. |
| `mean_bytes_per_flow` | Dono directions ke total payload bytes / observed flows. |

Flow rate, destinations aur bytes par `log1p` lagta hai, taake bari values ka scale manageable rahe. Classifier ko event name, scenario A–F, group ID, label aur health readings nahin diye jate. Yeh feature selection deployment par milne wali measurements ko dekh kar design ki gayi hai. Feature selection ki statistical optimality establish nahin hui.

## Training aur comparison

Project root se `python -m backend.ml.train` chalayein. Training ke liye NumPy aur scikit-learn chahiye. Training khatam ho to API restart karein, kyun ke running backend loaded model ko cache karta hai. Live inference JSON parameters aur standard Python math use karta hai. Artifact Python code ya pickle execute nahin karta.

1. `synthetic.py` seed 48127 se 72 campus-days banata hai. Har din mein six conditions ki do episodes har condition ke liye banti hain. Har episode ki chaar related, ten-second windows hain. Privacy-sensitive identifiers generate karne ki zaroorat nahin.
2. Days 0–41 training, 42–53 validation, 54–71 final holdout hain. Ek episode ki sari windows ek split mein rehti hain. Generated timestamp order data drift ka proof nahin hai. Daily load, latency, noisy benign signals aur subtle suspicious signals mein variation hai.
3. Feature validator missing, negative aur non-finite values check karta hai. Invalid training rows reject hoti hain aur report mein count hota hai. Missing failures/bytes ko zero se bharna ordinary traffic ka misleading signal de sakta hai.
4. Do regularization strengths wala logistic regression aur 24 trees wala random forest do depth settings par compare hote hain. Scaling sirf training par fit hoti hai. Maximum validation security F1 winner chunta hai. Tie mein list ka pehla model select hota hai. Threshold 0.5 pehle se fixed hai. Test labels tuning ke liye use nahin hote.
5. Export ke baad held-out records par JSON model aur sklearn prediction probabilities ka numeric agreement check hota hai. `artifacts/model.json` trained model aur `artifacts/report.json` measured study deta hai. Report mein seed, groups, tuning scores, training feature ranges, rejected rows aur model ka SHA-256 fingerprint hain.

**Baseline A** security indicators, volume aur health par fixed limits lagata hai. **Baseline B** security classifier ke saath wahi health aur volume limits use karta hai. **Proposed C** B mein scoped calendar match add karta hai. Is design se B–C comparison mein calendar hi badalta hai. C ka security-review decision calendar se suppress nahin hota. Fault ya latency evidence ko bhi scheduled exam mute nahin karta.

Schedule matching ki offline study mein exam episodes mein 84% calendar matches aur baqi episodes mein 13% incidental matches sample hote hain. Operational ground truth scenario ke latent cause se aata hai. Is se event mismatch aur missed schedules dono possible hain. API mein real user-entered event ko observation ke waqt scope ke mutabiq check kiya jata hai. Study actual calendar records se schedule accuracy estimate nahin karti.

Scenario A ke routine din mein kabhi legitimate magar unplanned traffic burst hota hai. Uski correct disposition `unexplained_load` hai. Scenarios C aur D mein kabhi saath link fault bhi hota hai. Is surat mein primary research label `security_review` rehta hai aur assessment health observations bhi dikhata hai. Ye single-label design concurrent incidents ki puri classification measure nahin karta.

## Report parhna

- **Security precision** reviewed windows mein se kitni windows ka synthetic security label positive tha. **Recall** positive windows mein se kitni flag hui. Confusion matrix ka order `[[TN, FP], [FN, TP]]` hai. FPR ka denominator tamam security-negative windows hain.
- **Incident accuracy** exact disposition compare karti hai, misal ke taur par `network_fault`, `degraded` ya `expected_load`. **Unnecessary alert rate** ka denominator sirf ordinary aur expected-load ground-truth windows hain. Is metric mein unexplained-load, security-review ya technical-fault flag alert hai. Unplanned load identification rate bhi diya gaya hai. Incidental calendar match ki wajah se real unexplained load miss ho sakta hai. C minus B unnecessary-alert difference ka 95% percentile interval 1,000 paired bootstrap samples se nikalta hai. Har sample mein poora held-out din uthta hai taake ek episode ki windows saath rahein. Ye interval isi generator par apply hota hai.
- **Detection delay** security episode ke onset se pehli flagged window ke end tak simulated seconds hain. 10-second windowing ki wajah se minimum recorded delay 10 seconds hai. Missed episodes ki ginti alag hai. **Median inference time** local CPU par ek policy ki processing hai. HTTP, database aur collection is timing mein shamil nahin.
- **Critical service availability** observer se demo portal ki reachable windows / scenario windows hai. Ye client, link aur server ke simulated up/down signals se calculate hoti hai. Application response aur SLA ka measurement future instrumentation se aayega.
- `probability` classifier ka positive-class score hai. Is score ko independently calibrated real-world attack probability nahin samajhna chahiye. Missing inputs, bohat kam flows aur training ranges se bari extrapolations par classifier `unknown` deta hai.

### Shipped model ki measured reading

Seed 48127 par training ke 2,016 aur validation ke 576 windows se standardized logistic regression C=1.0 select hua. 18 unseen simulated days ke 864 test windows ki reading neeche hai.

| Held-out measurement | A rules | B ML | C ML + calendar |
|---|---:|---:|---:|
| Security precision | 98.10% | 93.73% | 93.73% |
| Security recall | 71.88% | 88.19% | 88.19% |
| Security F1 | 82.97% | 90.88% | 90.88% |
| Security false-positive rate | 0.69% | 2.95% | 2.95% |
| Quiet windows mein unnecessary alerts | 144/268 | 144/268 | 40/268 |
| Unplanned load correctly identified | 20/20 | 19/20 | 15/20 |
| Correct incident disposition | 72.11% | 76.62% | 88.19% |
| Detected security episodes | 58/72 | 69/72 | 69/72 |

C ne 104 quiet windows ke alerts kam kiye. Unplanned load ki chaar mazeed windows galat handle huin. Paired day-level estimate mein C minus B quiet-window alert rate ka farq −38.81 percentage points tha, bootstrap interval −47.13 se −30.63 points. B aur C ka security F1 barabar rehna in dono ke shared security rule ka nateeja hai. 69 detected episodes mein median synthetic detection delay 10 seconds tha aur teen missed the. Ye counts isi generator ke hain. Field deployment ke liye independent traffic aur calendar data chahiye.

## Passive Zeek replay

Local file ke bounded TCP export ko inspect karne ke liye project root se ye example chalayein. Bundled example khud likhe hue synthetic records hain. Is ka pehla window chhota hai aur doosre mein required bytes missing hain, is liye dono `unknown` dikhate hain.

```powershell
python -m backend.ml.replay backend/ml/example_conn.jsonl --start 110 --end 130 --source simulated
```

Apne authorized Zeek JSONL export ke liye file aur known capture coverage ke Unix timestamps dein aur `--source replayed` use karein. Single sensor/service scope ka input pehle select karein. Record ka `ts` flow ka start time hai. 10-second UTC-aligned complete coverage buckets use hote hain. Boundary par partial buckets aur khaali buckets omit hote hain. Out-of-order records supported hain. CLI 32 MiB aur 100,000 lines tak accept karta hai. Missing UID/bytes, ambiguous state, missing destinations ya reported capture gaps wali window ko incomplete mark karta hai. Unknown timestamp ya repeated UID se export fail hota hai. Output mein addresses/UIDs print nahin hote.

TCP state mapping mein S0, REJ, RSTOS0 aur SH unsuccessful starts hain. SF, S1, S2, S3, RSTO aur RSTR doosre observed outcomes hain. Uncertain/asymmetric states abstain karte hain. Source ki byte fields dono directions ke payload hain. Replay CLI dashboard ki SQLite history ko modify nahin karta. Real captures par synthetic-trained scores exploratory hain. [Zeek connection field definitions](https://docs.zeek.org/en/current/scripts/base/protocols/conn/main.zeek.html)

## External validation ka agla milestone

Original UNSW-NB15 ke timestamp/address-bearing flow exports ko separate validation candidate select kiya gaya hai. Provider ke according campus ke bahar lab mein normal aur synthetic malicious activities mix ki gayi hain. Pehle timestamp units, direction, byte definitions aur failure-state mapping provider ki field dictionary aur sample records par check karein. Jahan sensor ki definition match na ho wahan abstain karein. Capture-day ke hisaab se split aur mixed-label window ke liye predeclared label policy chahiye. Operational schedules dataset ki ground truth nahin hain. Secondary synthetic schedules ko alag mark karein. Moustafa aur Slay ki original study aur dataset terms ko original source se cite karein. [UNSW Canberra dataset and publications](https://research.unsw.edu.au/projects/unsw-nb15-dataset)

NF-UQ-NIDS-v2 bhi candidate hai. UQ ke mutabiq merged dataset mein taqreeban 76 million flows hain aur formats ki temporal coverage versions mein badalti hai. Student laptop par poora dataset pehle milestone ke liye zaroori nahin. Future comparison mein capture-level holdouts, scheduled load ke matched counterfactuals aur independent sites add karna research ko stronger karega. [University of Queensland dataset catalogue](https://staff.itee.uq.edu.au/marius/NIDS_datasets/)
