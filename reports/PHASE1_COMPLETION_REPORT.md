# LawGuard Phase 1 completion report

Date: 2026-11-26 UTC

## Dataset counts

The checksum-verified LeSICiN Zenodo release contains 66,074 valid case records: 42,835 train, 10,200 development, and 13,039 test. Its statute file has 100 rows and its label vocabulary has 100 IPC labels. The coverage filter selected 50 IPC labels and retained 61,493 records. It preserved all original labels. There were no schema-invalid case records.

Inspection found 364 exact-duplicate groups involving 936 records and 1,153 approximate near-duplicate groups involving 3,562 records. Of these, 154 exact and 505 near groups crossed official partitions. The final manifest contains 38,772 train, 4,538 validation, 4,541 calibration, and 12,362 test records; 1,280 conflicting earlier-partition records are excluded. No included leakage group crosses a derived split.

## Sources and licences

- LeSICiN record data: Zenodo DOI 10.5281/zenodo.6053791, CC BY 4.0, downloaded and published-MD5 verified.
- LeSICiN GitHub: accessible code metadata, no repository licence declared and no data files; not used as the record source.
- IL-TUR: metadata accessible, CC BY-NC-SA 4.0; record files blocked by Hugging Face gated-repository HTTP 401.
- ILSiC: MIT-licensed code repository accessible; underlying dataset is absent from the repository tree.
- NCRB Sankalan and IPC-to-BNS table: official pages accessible; no redistribution licence stated, so used as cited legal sources only.
- BPR&D comparison PDF: official file accessible; no redistribution licence stated, so used as a cited comparison source only.

## Filtering and mapping

The pipeline ranked actual training-label frequencies, required at least 20 training examples and an official NCRB correspondence, then retained the top 50 IPC labels. Those labels correspond to 49 distinct candidate BNS provisions. The complete parsed table has 505 candidate pairs covering 500 IPC and 348 BNS top-level sections: 204 many-to-one, 162 one-to-one, 129 automatically detected modified-wording, 8 one-to-many, and 2 many-to-many pairs. It covers 95 of the source vocabulary's 100 IPC labels. All 505 pairs have `legal_review_status=unreviewed`; none is asserted to be legally equivalent ground truth.

Within the filtered records, 59,735 are fully mapped at the source-label level and 1,758 are partially mapped. Candidate mapping does not change the IPC training target.

## Data quality and privacy

Median narrative length is 496 tokens, p95 is 4,202, and maximum is 150,222. There are 53,803 multi-label records, with 3.776 labels per record on average and a maximum of 31. Script heuristics classify 66,048 records as English-likely, 25 as Hindi-script-likely, and 1 undetermined. Pattern scans flagged 684 mobile-like, 54 email, 23 Aadhaar-like, and 9 PAN-like records and redacted these patterns in cleaned outputs. Automated redaction is incomplete; human privacy review remains mandatory.

## Model results and artefacts

The primary TF-IDF balanced one-vs-rest logistic regression achieved test micro F1 0.722109 and macro F1 0.657805. ComplementNB achieved micro F1 0.448263 and macro F1 0.369334. Full precision, recall, Hamming loss, exact match, average precision, latency, resources, per-label metrics, and hashes are in `reports/baseline_results.md` and model experiment records.

No generic or legal transformer training was executed. The local machine has no GPU, three CPU cores, 9.7 GiB RAM, and lacks the PyTorch/Transformers stack. The executable workflow and secure GPU procedure exist, but no transformer checkpoint or metric is claimed.

## Benchmark and tests

LawGuard-Bench schema v1.0.0, reviewer queue, validation command, guidelines, and target plan are implemented. The generated queue has 1,522 genuine unreviewed source candidates: 1,000 single-label, 500 multi-label, and 22 non-Latin-script candidates needing language review. Validated ground truth, synthetic, counterfactual, and reviewer-approved counts are all zero. Ambiguous, incomplete, counterfactual, and multilingual shortfall targets remain open.

The final automated suite passed 17 tests covering acquisition, schemas, preprocessing, mapping provenance/status, leakage, artefacts, and inference.

## Phase 2 readiness

Ready: reproducible data foundation, local inspection artefacts, candidate correspondence layer, leakage-controlled manifests, trained conventional baselines, batch inference, and annotation contracts.

Blocked/not ready: qualified mapping validation, benchmark legal annotation, privacy release approval, IL-TUR gated access, ILSiC record access, transformer GPU execution, and any claim of BNS classification performance. Phase 2 may proceed with evidence retrieval and statutory-condition representation while these gates remain explicit.

