# Phase 1 baseline results

All results below are measured on the 12,362-record independent, leakage-controlled test partition. The target is a 50-label IPC classification task. These are not BNS classification results.

| Metric | TF-IDF + OvR Logistic Regression | TF-IDF + ComplementNB |
|---|---:|---:|
| Micro F1 | 0.722109 | 0.448263 |
| Macro F1 | 0.657805 | 0.369334 |
| Micro precision | 0.742530 | 0.369237 |
| Micro recall | 0.702781 | 0.570327 |
| Macro precision | 0.695947 | 0.328201 |
| Macro recall | 0.634178 | 0.465851 |
| Hamming loss | 0.037567 | 0.097507 |
| Exact match ratio | 0.250930 | 0.020790 |
| Micro average precision | 0.760746 | 0.412472 |
| Batch latency (ms/record, 256 records) | 1.515 | 1.411 |
| Training time (seconds) | 532.950 | 4.414 |

TF-IDF fitting and transform preparation took 92.469 seconds. Peak process resident memory recorded by the run was 2,593,912 KiB. Per-label F1, support, validation-selected thresholds, software versions, seeds, split/config hashes, artefact hashes, and test-scoring times are stored in each model's `experiment.json`. Precision–recall charts are under `reports/figures`.

