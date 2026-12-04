# Phase 2 API contract

The API is local research infrastructure, not legal advice. Run it only on `127.0.0.1`.

## `POST /v1/analyze`

Accepts a narrative, optional event date, language, and optional human-verified fact flags. The narrative is redacted before inference and is not persisted.

The response deliberately separates:

- `ipc_model_predictions`: frozen Phase 1 IPC decisions, calibrated probabilities, conformal uncertainty states, and linear feature evidence.
- `candidate_bns_mappings`: official-source correspondence candidates with relationship type, source, change warning, and human-review status. These are not BNS predictions.
- `legally_reviewed_bns_recommendations`: populated only when an authorized review says `legally_validated` and a reviewed statutory-condition set exists and is satisfied. It is currently always empty because no such conditions or reviews exist.

Missing information, clarification questions, contradictions, privacy actions, and supervision flags are returned separately.

## Review endpoints

`POST /v1/reviews/mappings` and `POST /v1/annotations/review` require a reviewer registered in the local Git-ignored registry with the relevant capability and a qualification reference. Reviews are append-only events. The default registry has no reviewers, so unauthorized writes return HTTP 403.

`GET /v1/annotations/candidates` returns a paginated, additionally redacted local benchmark queue. It does not change unreviewed candidates into ground truth.

## Security boundary

This service has no production login or remote-user authentication. Do not expose it on a network. Response headers disable caching and framing and set a restrictive same-origin content policy.

