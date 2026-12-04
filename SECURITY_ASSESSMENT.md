# Security Assessment

Assessment date: 3 December 2026. This is an internal engineering assessment, not an independent certification.

## Implemented controls

- Passwords use scrypt with random 128-bit salts; signed HS256 access tokens expire after one hour. Production refuses to start token creation without `LAWGUARD_SECRET_KEY`.
- Server-side roles and case ownership checks protect all version 3 case operations. A test creates two users and verifies that one cannot read the other's case.
- Reviewer-only operations enforce roles; legal-validation and benchmark-approval statuses additionally require a recorded qualification reference.
- SQLAlchemy parameter binding, Pydantic bounds/patterns, transactions, foreign keys and indexed identifiers constrain database input.
- Request IDs, IP-window rate limiting, structured non-sensitive errors, no-store responses, CSP, frame denial, MIME sniffing denial, restrictive referrer and permissions policies are active.
- Bearer tokens live in session storage rather than cookies, so cookie CSRF is not applicable. Same-origin frontend proxying avoids permissive production CORS.
- Uploads enforce a 10 MiB ceiling, allow-listed parsers, sanitised names, UUID storage, type-specific validation and no caller-controlled filesystem paths.
- Audit detail redaction removes likely secrets and identifiers. Prompt-like instructions in retrieved documents are treated as untrusted text and stripped from queries; retrieved citations must exist in the local index.
- `.gitignore` excludes raw/processed row data, SQLite databases, uploaded documents, reviewer identities and model artefacts.

## Executed checks

`pytest -q` passed 51 tests, including cross-user access, unauthorised legal approval, invalid uploads, rule provenance, prompt-injection text, retrieval citation verification and session requirements. Four Playwright journeys reported no console errors or failed requests, and axe reported zero serious/critical violations on the landing page. `npm audit --omit=dev --audit-level=high` reports zero production vulnerabilities after pinning the patched PostCSS dependency.

## Findings and residual risk

- No independent penetration test or security certification was conducted.
- The development bootstrap is enabled by default for local usability; production Compose defaults it off. Operators must enable it only for first-user creation and immediately disable it.
- Tokens cannot currently be centrally revoked before expiry except by disabling the user or rotating the secret. MFA and password-reset delivery are not implemented.
- The in-process rate limiter is per instance and unsuitable for a scaled deployment; a shared limiter is required.
- Uploaded original documents and case originals are encrypted only by the host/storage layer, not application-level field encryption.
- OCR and document parsers process untrusted files. Container isolation and malware scanning are recommended before public exposure.
- Python dependencies are bounded below rather than fully locked and were not scanned by a dedicated vulnerability tool. The npm lock file is present and its production dependency audit passed; CI should retain repeatable scanning in a controlled environment.

Production public exposure is not approved until these residual risks, privacy clearance and operational secrets management are addressed.
