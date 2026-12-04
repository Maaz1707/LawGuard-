# LawGuard repository instructions

LawGuard is research software for decision support, not legal advice. Never describe a candidate IPC-to-BNS mapping as legally validated unless a qualified reviewer has recorded that status with a source. Preserve upstream record identifiers, partitions, labels, provenance, and licence restrictions. Never fabricate records, reviewer decisions, metrics, or model checkpoints.

Raw, interim, processed, workbook, and model artefacts are local-only by default. Tests may use tiny explicitly synthetic fixtures. The independent test split must not be used for feature selection, threshold tuning, or model selection. Update `PROGRESS.md` and `DECISIONS.md` whenever the implementation status or an important research choice changes.

Run Python from the repository root. Prefer configuration-driven commands in `scripts/`. Keep all stochastic operations seeded and save the seed with manifests and experiment outputs.

