# Security

Do not commit credentials, gated-dataset tokens, raw narratives, row-level derived data, workbooks, or model artefacts. Use environment variables for credentials and never print them. Verify checksums before parsing. Treat downloaded files and document text as untrusted input. Spreadsheet exports neutralize formula-leading cells. Run training without network access after model/data acquisition where feasible.

Potential personal information is flagged and redacted in processed narratives, but automated redaction is incomplete. A privacy review is mandatory before sharing any record. Report security issues privately to the project maintainer; no public contact is configured yet.

## Phase 2 controls

- Bind the review API only to `127.0.0.1`; it has no production authentication layer.
- Reviewer authorization comes from a Git-ignored local registry with explicit capabilities and qualification references. The shipped registry is empty.
- Review decisions are append-only SQLite events. Unregistered users cannot create reviewed annotations or legal mapping validations.
- Raw API narratives are redacted before inference and are not stored by the service.
- Responses set no-store, CSP, frame-denial, MIME-sniffing, and no-referrer headers.
- The publication gate remains blocked after automated privacy evaluation; only an authorized human privacy review can open it.
- Cloud notebooks require a private secure bundle and verify the frozen split hash. Never upload records to a public notebook, public Kaggle dataset, or public file link.

