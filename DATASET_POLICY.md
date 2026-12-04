# Dataset policy

## Acquisition and provenance

Only genuine records from documented upstream sources may enter the pipeline. Every file requires a source URL, retrieval timestamp, version or commit, checksum, licence, and local path. Failed or authenticated downloads are recorded as blockers.

## Privacy and security

Court documents can contain personal information. Raw records remain immutable and local. Processed narratives apply conservative pattern-based redaction for email addresses, telephone numbers, common identity numbers, and explicit address markers; this reduces risk but is not a guarantee of anonymisation. Human review is required before redistribution. Do not log narrative text.

## Licences and redistribution

LeSICiN Zenodo record 6053791 is CC BY 4.0. IL-TUR metadata declares CC BY-NC-SA 4.0 and its files are gated. ILSiC code is MIT, but its underlying dataset is not present in the repository. Official government pages are retained as cited statutory sources; their content is not assumed to be an openly redistributable dataset. Row-level outputs and inspection workbooks are Git-ignored.

## Integrity

Preserve source identifiers, original labels, and official partitions. Never silently remove secondary labels. Invalid, partially mapped, duplicate, or privacy-flagged records receive explicit flags and reason codes.

## Phase 2 publication gate

The expanded redactor detects additional titled persons, relationship names, address contexts, account contexts, and identifier patterns. Its synthetic fixture evaluation is a regression test, not proof of anonymisation. The full local aggregate audit found additional potential identifiers in 34,466 cleaned records. No row-level Phase 1 or Phase 2 dataset may be published until qualified human privacy review, sampling, risk assessment, licence confirmation, and an explicit release decision are recorded.

