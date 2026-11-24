# Model card • portal-forecast-v1

## Sawal aur observation unit

Horizon **30 ya 60 simulated seconds** hai. Portal abhi available hai. Kya is horizon ke andar primary link ya portal ka server down hoga? Yeh supervisor ke fault-forecasting sawal ka target hai. Security classifier alag target par trained hai.

Input mein aik hi timed lab run ki aakhri **chaar contiguous 10-second windows** aati hain. Har window ki measured latency aur packet loss se trailing mean aur linear slope nikalte hain. Slopes ke units ms per 10 s aur percentage points per 10 s hain. Device identifier, scenario name, event label, seed, hidden pressure, time to failure aur future states fitted model ko nahin diye jate. Existing manual scenario clicks independent samples hain. History cumulative lab time se banti hai.

Indexed window t par label 1 tab banta hai jab t ke baad se t+h tak koi primary-link ya server outage ho. Observed outage par status `already_down` hai. Run ki aakhri aisi windows jinka poora future horizon maloom nahin hai scoring se censor hoti hain. Chaar valid up windows ki kami, unrelated streams, gaps, missing telemetry ya operating envelope ke bahar values par risk `unknown` hai.

## Data aur split

Seed **68291**. Windows simulator ke existing `sample` readings ek temporally coherent scenario mein extend hotay hain. **310 simulated runs** mein har run ki 48 windows hain. Har run simulated timeline mein alag slot rakhta hai. Healthy activity, congestion that recovers, progressive primary-link and server outages aur achanak outage ke examples hain. Run profile mixture ka target 36% healthy, 29% congestion, 22% link faults, 13% server faults hai. Faults ke lagbhag 18% profiles abrupt hote hain. Collection code `trajectory.py` aur `train.generate_runs` se reproducible hai. Is release mein production network traffic collect nahin hua.

| Kaam | Run IDs, inclusive | Model ko kya milta hai |
|---|---:|---|
| Fit | 0–139 | Candidate models, class balancing aur training reference / feature bounds |
| Select | 140–174 | Average precision se logistic regression aur 24-tree depth-4 forest ka comparison |
| Calibrate | 175–214 | Forest ki raw score ke log odds par sigmoid calibrator fit |
| Warning threshold | 215–249 | Fixed candidates 0.05 to 0.95 mein maximum F1 |
| Final test | 250–309 | Frozen estimator, calibration aur warning threshold se held-out metrics |

Poora run sirf aik split mein hota hai. Har horizon ka estimator independently fit hota hai. JSON export ki raw probabilities scikit-learn se held-out vectors par numerical tolerance ke andar verify ki gayin. Artifact ke andar estimator, calibration, thresholds, background reference, operating bounds, schema, model hash aur evaluation report saath hain. Runtime pure Python se isi fitted model ko evaluate karta hai.

## Measured outcomes

| Held-out result | 30 s | 60 s |
|---|---:|---:|
| Positive / evaluated windows | 69 / 2255 | 138 / 2144 |
| Warning threshold | 0.05 | 0.10 |
| Security-independent fault forecast precision | 24.87% | 36.51% |
| Recall | 71.01% | 63.77% |
| F1 | 0.368 | 0.464 |
| False positive rate | 6.77% | 7.63% |
| ROC-AUC | 0.833 | 0.806 |
| Average precision | 0.209 | 0.303 |
| Brier, calibrated / raw | 0.0257 / 0.0857 | 0.0495 / 0.1191 |
| Brier, training prevalence baseline | 0.0297 | 0.0606 |
| Confusion matrix (TN, FP / FN, TP) | 2038, 148 / 20, 49 | 1853, 153 / 50, 88 |
| Correctly warned outage runs | 17 / 23 | 17 / 23 |
| Median advance warning among warned runs | 30 s | 60 s |
| Fixed health-rule F1 | 0.231 | 0.281 |
| Fixed health-rule warnings / median lead | 17 of 23 / 30 s | 17 of 23 / 40 s |

“High” ka matlab learned action threshold cross karna hai. Rare-event task mein 5% aur 10% operational cutoffs choose huay. Six test outages per horizon miss hue. Har alerted window ka positive hona zaroori nahin, is liye admin ko probability aur evidence saath dekhna chahiye. Static comparator use karta hai mean latency ≥100 ms ya mean packet loss ≥2%. Lead time pehli correctly positive pre-failure window se observed outage tak ka simulated waqt hai. Zyada pehle wala false alarm successful warning mein nahin gina jata. Overlapping windows correlated hain. Artifact mein calibration bins ke counts aur observed failure rates bhi hain. Reliability future networks par independently validate karna baqi hai.

## XAI aur diagnosis

Fault forest ke liye chaar features ke tamam **16 coalitions** score hote hain. Missing coalition features apne training medians par rakhe jate hain. Shapley weights se exact single-reference interventional SHAP values **calibrated log odds** mein milti hain. Baseline log odds + chaar signed contributions = final log odds. Logistic sigmoid is sum ko probability banata hai. Reference actual population-average output ki approximation nahin, yeh explicitly chuna hua median feature vector hai. Aik input ko alag badalne ki explanation correlated campus measurements ko physically reproduce nahin karti.

Existing logistic security model mein transformed training means reference hain. Is linear space mein exact interventional SHAP value coefficient × standardized feature value hoti hai. Security calibration aur fault calibration alag hain. Local SHAP library dependency ki zaroorat nahin, kyun ke backend exact chhote calculation aur linear identity use karta hai. Feature contribution ki direction model score ki wajah dikhati hai. Fault ke physical source ko diagnose karne ke liye topology aur service observations alag dekhein. [Lundberg and Lee, NeurIPS 2017](https://arxiv.org/abs/1705.07874) · [Scikit-learn probability calibration](https://scikit-learn.org/stable/modules/calibration.html)

## Reproduce

Project root mein research environment se commands chalayein. Training existing forecast artifact ko atomic replacement se update karti hai. Baseline release ya comparison preserve karna ho to pehle Git checkpoint use karein.

```powershell
.\.research-env\Scripts\python.exe -m backend.ml.forecast.train
.\.research-env\Scripts\python.exe -m pytest -q tests/test_forecast.py
```

Window schema, label boundaries, chronology split, malformed timelines, missing model, current outage, score reconstruction aur metric denominators tests mein check hote hain. Freezing a single synthetic fault generator validates the pipeline and lab discrimination. Real campus generalization, abrupt failure early warning, and human response time require additional independent evidence.
