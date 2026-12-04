# LawGuard: Evidence-Grounded and Uncertainty-Aware Indian Legal Decision Support

## Abstract

We present LawGuard, a research framework integrating multi-label IPC classification with calibration, conformal uncertainty, official-source IPC–BNS correspondence, local hybrid retrieval, multi-valued statutory reasoning, adaptive clarification and human review. A leakage-controlled LeSICiN-derived task contains 60,213 records across 50 IPC labels. TF–IDF one-vs-rest logistic regression achieves 0.722109 micro F1 and 0.657805 macro F1 on 12,362 isolated test records. Platt calibration reduces Brier score from 0.045969 to 0.027772 and ECE from 0.096452 to 0.002995. Label-instance conformal plausibility coverage is approximately 0.90 at alpha 0.1. These results concern IPC classification, not BNS applicability or legal accuracy. No mapping or statutory rule is legally approved; LawGuard exposes this boundary and escalates incomplete or unsupported cases.

## 1. Introduction and research gap

Statute identification is necessary but insufficient for legal decision support. Real narratives can omit dates and statutory elements, contain inconsistencies, change across languages and span statutory transitions. Correspondence tables do not imply full equivalence. Existing classification research does not by itself provide provenance, calibrated abstention, condition verification and review governance in one operational pipeline. LawGuard studies this integration while explicitly limiting legal claims.

## 2. Related work

The LeSICiN/ILSiC resources establish Indian legal statute identification tasks, while IL-TUR supplies a related Indian legal text resource. Official NCRB Sankalan and BPR&D documents provide statutory correspondence evidence. The present work uses these sources according to local provenance and licence records. We do not claim to be the first such system because the literature review is not exhaustive.

## 3. Method

From 66,074 source cases, coverage selection retains 50 labels and 61,493 records. Duplicate/conflict grouping yields 60,213 records: 38,772 train, 4,538 validation, 4,541 calibration and 12,362 test. Calibration groups split into 2,270 Platt-fit and 2,271 conformal-fit records. No test record participates in selection.

The baseline uses 40,000 TF–IDF features and independent logistic classifiers. The serving threshold is frozen from validation evidence. Official correspondence candidates are retrieved only after IPC prediction. A provenance graph and BM25/TF–IDF index supply source-linked evidence. Explicit rules evaluate allegations under five truth states. A deterministic policy combines uncertainty, missing information, source availability and review status.

## 4. Results

The logistic model outperforms ComplementNB (0.722109 versus approximately 0.4483 micro F1). Logistic macro F1 is 0.657805, precision 0.742530, recall 0.702781, exact match 0.250930 and hamming loss 0.037567. Calibrated macro per-label ECE is 0.007308. Positive and negative label-instance plausibility coverage are 0.901696 and 0.897912. No evaluated label required pooled unsupported-label fallback.

Engineering verification reports 51 passing Python tests and four passing browser journeys. The graph contains 849 nodes and 1,515 edges with zero missing correspondence provenance. Local warm inference averages 15.81 ms on a 3-CPU machine.

## 5. Ablation interpretation

The genuine controlled model comparison shows that the logistic classifier is stronger than ComplementNB. Calibration improves probability quality but does not constitute an accuracy gain. The selective/conformal variant changes the prediction/review policy; it must not be compared as BNS correctness. Retrieval and reasoning are engineering-verified but cannot support effectiveness ablations without qualified annotations. We therefore report no hybrid accuracy improvement.

## 6. Discussion, ethics and limitations

LawGuard's core contribution is separation: statistical IPC predictions, unreviewed BNS candidates, retrieved evidence and legally reviewed recommendations are distinct types. Major limitations are judicial-text domain shift, English serving compatibility, absent transformer results, incomplete extraction, no qualified benchmark, zero approved mappings/rules and unresolved privacy flags. Conformal coverage assumes exchangeability and is not legal correctness. The system must not infer guilt or credibility.

## 7. Conclusion

An operational legal intelligence system can remain useful while refusing unsupported certainty. LawGuard demonstrates genuine local inference, uncertainty, retrieval, explicit unknowns and auditable review. Future evaluation requires authorised privacy remediation, qualified legal annotation, GPU transformer experiments and prospective human-centred studies.

## References

The seven verified project/source references are listed with live URLs in `FINAL_PROJECT_REPORT.md`; no unverified bibliographic claims are introduced here.
