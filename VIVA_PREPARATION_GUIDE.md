# Viva Preparation Guide

## One-minute summary

LawGuard is not a legal chatbot. It is a supervised pipeline that classifies 50 IPC labels with a genuine trained model, calibrates its probabilities, represents uncertainty with conformal states, retrieves official IPC–BNS correspondence, checks explicit conditions where reviewed, asks neutral questions when facts are missing and prevents unreviewed candidates from appearing as validated recommendations.

## Questions and evidence-based answers

- **Why logistic regression?** It is the strongest executed model: 0.722109 micro F1 versus about 0.4483 for ComplementNB. Transformer branding is not a valid selection criterion without a trained checkpoint.
- **Why not claim BNS accuracy?** Training labels are IPC. Correspondence lookup is not BNS ground truth, and zero mappings are legally approved.
- **How was leakage prevented?** Duplicate/near-duplicate/related groups are kept together. The frozen test split never enters training, thresholds, probability calibration or conformal fitting.
- **What does 90% conformal coverage mean?** Marginal label-instance plausibility coverage under exchangeability—not 90% legal accuracy or whole-case correctness.
- **How does the system handle unknown facts?** Five-valued rule states preserve unknown, contradiction, not-applicable and interpretation-required outcomes rather than forcing booleans.
- **How is the 2024 transition handled?** Alleged event dates are compared to 1 July 2024. Unknown or spanning events escalate; filing date alone is insufficient.
- **What is neuro-symbolic here?** Statistical label candidates are connected to a provenance graph and explicit logical conditions evaluated against span-linked allegations under human review.
- **Why is publication blocked?** An aggregate scan flagged 34,466 records; a narrow synthetic redaction test cannot prove anonymisation.
- **What is genuinely verified?** 51 Python tests, four browser journeys, native local startup, frozen-test metrics, graph integrity, real inference, Compose validation and a successful backend image build.
- **What remains external?** Legal approvals, privacy clearance, GPU training, multilingual validation, speech transcription and a production hosting/security review.

## Do not say

Do not say LawGuard predicts BNS, determines applicable law, proves legal reasoning, guarantees 90% correctness, anonymises the dataset, has trained InLegalBERT, or is production/legal-review validated.
