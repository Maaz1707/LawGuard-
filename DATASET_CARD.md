# Dataset Card — LawGuard Research Data

The source task is derived from genuine LeSICiN/ILSI legal case records obtained with provenance from the project’s official/academic sources. It contains 66,074 valid cases, 100 source IPC labels and official 42,835/10,200/13,039 train/dev/test partitions. LawGuard selected 50 labels by actual coverage and mapping feasibility, retained 61,493 filtered records, excluded 1,280 conflicting records and created 60,213 leakage-controlled records.

The frozen partitions are 38,772 train, 4,538 validation, 4,541 calibration and 12,362 test. Duplicate, related, translated, synthetic and counterfactual groups must not cross partitions. Original identifiers, labels, source partitions and provenance are preserved. Candidate IPC-to-BNS correspondence never replaces the IPC label and is not ground truth.

LawGuard-Bench currently has 1,522 genuine, unreviewed source candidates: 1,000 single-label standard candidates, 500 multi-label candidates and 22 non-Latin candidates needing language review. Validated ground truth: zero. Synthetic benchmark examples: zero. Qualified reviewer approvals: zero.

The aggregate privacy audit scanned 61,493 records and flagged 34,466 for additional potential identifiers. Rule-based redaction achieved perfect results only on 12 narrow, explicitly synthetic fixtures; this does not establish anonymisation. Row-level files, workbooks and model artefacts are local-only. Public redistribution remains blocked pending licence and qualified privacy clearance.

Detailed statistics: `datasets/processed/dataset_statistics.json`. Provenance: `datasets/processed/raw_dataset_manifest.json` and `dataset_sources.csv`. Inspection workbook: `datasets/processed/lawguard_dataset_inspection.xlsx` (local only). Mapping database: `knowledge/mappings/ipc_bns_mapping.csv`.
