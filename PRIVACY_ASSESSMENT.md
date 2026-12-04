# Privacy Assessment

LawGuard stores original and redacted text separately under access control. Inference uses redacted narratives. Deterministic rules detect email, Aadhaar-like, PAN-like, passport-like, voter-ID-like, Indian mobile, bank account, pincode, titled-person, relation-person and address-context patterns. Findings stored in audit records contain hashes and types rather than matched text.

The only labelled effectiveness evaluation uses 12 explicitly synthetic fixtures: 9 TP, 0 FP and 0 FN with 14/14 safe-text checks. These narrow results are engineering evidence only. They do not demonstrate recall on real Indian legal narratives or establish anonymisation.

The aggregate local audit scanned 61,493 records. It flagged 34,466 records and counted 151,145 person-title, 36,408 relation-person, 9,861 address-context, 116 bank-account-context, 11 voter-ID-like, 8 pincode-context and 27 passport-like findings. No narrative samples were written into the audit report.

Privacy review queue state is local-only. Row-level exports, benchmark narratives, workbooks, uploads, original datasets and SQLite databases are excluded from Git. Public dataset release remains **BLOCKED** until an authorised human review measures false negatives, resolves licence restrictions, approves a retention/deletion schedule and records release clearance.

Local secure deletion removes a case database row transactionally and deletes its UUID-scoped upload directory after the transaction. This is application-level deletion, not a guarantee against filesystem snapshots or backups. Backups therefore need a documented retention and destruction schedule.

External LLM and translation transmission are disabled. Unsupported local language/audio processing abstains rather than silently sending sensitive data elsewhere.
