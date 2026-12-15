# LawGuard 3.0 Phase 1 — Legal knowledge engine

## Completed
- 575 IPC identifiers in the acquired AP High Court arrangement: 511 base section numbers plus inserted identifiers. No missing arranged identifiers; 21 omitted/repealed markers retained. This is a historical consolidation snapshot with uncertified as-of date, not a certification of current law.
- All 358 enacted BNS sections extracted from the official Gazette; NCRB arrangement supplies independently traceable titles/chapter references. No missing arranged identifiers. Secondary older UP Police IPC snapshot has 567 identifiers, retained separately.
- Detected numeric subsection identifiers (unique within each section): IPC 67, BNS 312. Literal component occurrences: IPC 70, BNS 313. These mechanical counts and excerpt boundaries are not certified semantic decomposition.
- Definitions, exception provisions, explanation/illustration markers, punishment/condition excerpts and cross-reference mentions retain source spans, official URLs, PDF pages, source/text hashes and snapshot versions. PDF editorial notes/marginal titles may remain; no legally certified transcription is claimed.
- Original 505 correspondence pairs unchanged; all 505 now resolve to both source texts. 42 one-sided official table rows retained separately (10 source-declared new, 19 deleted/repeal-marked, 13 unclassified). No equivalence inferred and zero qualified approvals.
- Independent 933-document IPC/BNS BM25 + TF–IDF search, graph provenance/components, explicit section navigation, date warnings and source-backed lexical reading assistance integrated. ML predictions remain separate and are not reordered or unioned with search candidates.
- Existing explorer exposes source text, structure and older IPC snapshot. Analysis exposes separate statutory references, allegation spans, unknowns, exception excerpts, clarification and source citations. Downloaded assessment distinguishes independent references.

## Verification and resources
- Production model, calibration and frozen split SHA-256 unchanged: `reports/statutes_v3_baseline_preservation.json`.
- Targeted suite: 24 passed. Final regression: 60 passed (2 dependency deprecation warnings), `reports/statutes_v3_tests.log`. Production build and final browser evidence are recorded below.
- Chromium verified guest access, independent BNS search, temporal warning, full source expansion, older snapshot, genuine model analysis and download. Explorer widths: 320/390/768/1366 pixels without document overflow; zero page errors or failed requests.
- Search index load 1.23 seconds; median five-query search latency 7.13 ms, maximum 48.65 ms; measured process RSS 198,004,736 bytes. Engineering measurements, not legal or retrieval accuracy.
- Graph: 1,509 nodes, 4,376 edges, 505 correspondence edges; zero missing correspondence provenance and zero legally validated edges.

## Reproduction and recoverable files
```bash
python scripts/build_statutory_corpus.py --download
python scripts/export_statutory_artifacts.py
python scripts/start_local.py
```
Full text/PDF artefacts remain local-only: `knowledge/statutes/official/` and `knowledge/statutes/derived/v3/`. Export: `/workspace/LawGuard-V3-Statutory-Knowledge.zip` (checksum manifest included). Do not commit these local copies without a redistribution review. Source catalogue: `configs/statutory_sources.json`. Aggregate coverage/provenance: `reports/statutes_v3_manifest.json`; legislative audit: `reports/statutes_v3_legislative_audit.json`; performance: `reports/statutes_v3_performance.json`.

## Genuine limitations
India Code direct PDFs and act page returned HTTP 503; MHA candidate page redirected to its home page. Acquired S.O. 850(E), 23 February 2024 excludes BNS 106(2) from 1 July 2024 commencement. Subsequent commencement/amendments, state variations and judicial effects remain unverified. Review is required before reliance, including on historical IPC provisions whose judicial effect may differ from printed text. Full source-span coverage does not establish current legislative completeness, complete offence-condition formalisation, legal applicability, or classification accuracy. No legal approvals, citizen-domain accuracy, new model training or BNS classification performance claimed.

Evidence: `reports/statutes_v3_browser.json`, `reports/statutes_v3_export.json`. Legislative endpoint checks additionally reached the MHA Acts/Policies page without locating a verified later commencement notification; the newer NCRB host was unavailable. No absence-of-amendment inference is made.

## Final release verification
60 Python tests passed; production Next.js build passed (23 pages). Final Chromium journey passed with zero page errors/failed requests and matching viewport/document widths at 320, 390, 768 and 1366 pixels. The generated summary contains a separate independent-statutory-references section. Actual synthetic-case browser analysis took 1,449 ms (one observation, not a latency guarantee). Live corpus SHA-256 matches the exported manifest. Frontend/backend remain running through the local launcher. Source-only CI includes statutory parser/integrity tests; full official corpus tests require local artefacts.
