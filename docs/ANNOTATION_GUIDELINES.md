# LawGuard-Bench annotation guidelines

The target benchmark is 3,000 examples: 1,000 standard, 500 multi-label, 300 ambiguous, 300 incomplete, 400 counterfactual, and 500 multilingual. These are targets, not completed counts.

Annotators must cite the source for every statutory condition and preserve the source IPC labels. BNS labels are candidates until a qualified legal reviewer approves them. Mark absent facts as missing information, write neutral clarification questions, and record contradictions without resolving them by guesswork. Synthetic, translated, and counterfactual items must use the matching `source_type` and must retain a link to their parent record or source in `source_references`.

Use `unannotated` for imported candidates, `in_review` while a reviewer is working, `needs_revision` when evidence or privacy problems remain, and `reviewed` only after a real reviewer supplies an identifier. Never create placeholder reviewer approvals. A second reviewer should adjudicate disagreements on statutory conditions and candidate mappings. Before release, a separate privacy review is required.

