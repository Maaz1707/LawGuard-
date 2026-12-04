# Verified Research Results

## Dataset and experiment identity

Dataset: LeSICiN/ILSI source material, 66,074 valid cases and 100 IPC labels. The coverage-selected task contains 50 IPC labels. Leakage-control produced 38,772 training, 4,538 validation, 4,541 calibration and 12,362 isolated test records. Seed: 42. Split SHA-256: `76885d96f6b7488cf41d21d8d25c9a52b247caed024da8fa7fece5cd736c3636`.

| Model / system | Micro F1 | Macro F1 | Precision | Recall | Exact match | Hamming loss |
|---|---:|---:|---:|---:|---:|---:|
| TF–IDF + OVR Logistic Regression | 0.722109 | 0.657805 | 0.742530 | 0.702781 | 0.250930 | 0.037567 |
| TF–IDF + ComplementNB | ~0.4483 | ~0.3693 | see experiment artefact | see experiment artefact | see experiment artefact | see experiment artefact |

The logistic model remains the serving choice. No transformer comparison is reported because no checkpoint was trained.

## Reliability

| Measure | Raw | Calibrated |
|---|---:|---:|
| Brier score | 0.045969 | 0.027772 |
| Global ECE, 15 bins | 0.096452 | 0.002995 |

Macro per-label calibrated ECE is 0.007308 across 50 labels. The evaluation contains 618,100 label instances. Positive plausibility coverage is 0.901696 and negative plausibility coverage is 0.897912 at alpha 0.1. The exact case-level simultaneous result and prediction-set distribution are recorded in `reports/phase3_reliability_evaluation.json`.

This objective is marginal label-instance plausibility coverage under exchangeability. It is not simultaneous legal coverage, classification accuracy, factual truth or legal correctness.

## Engineering results

The graph contains 849 nodes and 1,515 edges, including 505 source-provenance correspondence edges. Integrity findings: zero missing provenance; zero legally validated correspondence edges. The local performance probe used a clearly synthetic narrative and measured 15.81 ms mean warm inference, 3.77 ms retrieval and 2.73 ms graph search. These idle local timings are not production load-test claims.

## Unavailable research evidence

Transformer, InLegalBERT, multilingual accuracy, BNS accuracy, qualified benchmark effectiveness, clarification information gain, legal correctness, counterfactual legal validity and hybrid accuracy improvement are unavailable. Engineering fixtures and browser demonstrations do not substitute for qualified legal annotations.
