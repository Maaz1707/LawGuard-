# LawGuard Technical Diagrams

These editable Mermaid diagrams describe the verified implementation. Dashed items are available workflows or external blockers, not completed validation.

## Overall architecture

```mermaid
flowchart LR
  U[Authorised user] --> W[Next.js web]
  W --> A[FastAPI v3]
  A --> DB[(SQLite dev / PostgreSQL)]
  A --> I[Model-agnostic inference]
  I --> LR[TF-IDF logistic baseline]
  I -. no checkpoint .-> TR[Transformer adapter]
  A --> KG[NetworkX provenance graph]
  A --> R[BM25 + TF-IDF retrieval]
  A --> NS[Multi-valued rule engine]
  A --> C[Clarification / contradiction / temporal]
  A --> AU[(Audit log)]
  LR --> CAL[Platt + conformal]
```

## Data-flow Level 0

```mermaid
flowchart LR
  Person[Analyst / reviewer] -->|narrative, documents, decisions| LG((LawGuard))
  LG -->|IPC candidates, uncertainty, sources, questions| Person
  Official[Official statutory sources] -->|versioned correspondence| LG
  LG -->|qualified review queue| Reviewer[Qualified reviewer]
  Reviewer -->|evidence-linked decision| LG
```

## Data-flow Level 1

```mermaid
flowchart TD
  Input --> Validate --> Redact --> Extract
  Redact --> Classify --> Calibrate --> Conformal
  Classify --> Map[Candidate mapping]
  Extract --> Temporal
  Extract --> Contradictions
  Map --> Retrieve
  Retrieve --> Reason
  Conformal --> Decide
  Temporal --> Decide
  Contradictions --> Clarify --> Decide
  Reason --> Decide --> Persist --> Review
```

## Dataset preprocessing

```mermaid
flowchart LR
  Acquire --> Checksum --> Schema --> Normalise --> RedactAudit --> Duplicates --> LabelValidate --> Select50 --> GroupSplit --> Freeze[Freeze manifests]
```

## Training and inference

```mermaid
flowchart TB
  Train[38,772 train] --> Vectoriser --> OVRLogistic --> Model
  Validation[4,538 validation] --> Thresholds
  CalA[2,270 probability calibration] --> Platt
  CalB[2,271 conformal fit] --> Conformal
  Test[12,362 isolated test] --> Report
  Narrative --> Model --> Raw --> Platt --> Score --> Conformal --> State --> Policy
  Thresholds --> Policy
```

## Calibration and conformal workflow

```mermaid
flowchart LR
  C[4,541 calibration records] -->|group-safe hash| P[2,270 Platt fit]
  C -->|no group crossing| F[2,271 conformal fit]
  P --> FrozenCal[Frozen calibrator]
  F --> FrozenConf[Frozen label-conditional thresholds]
  FrozenCal --> T[One-shot frozen-test report]
  FrozenConf --> T
```

## Neuro-symbolic reasoning

```mermaid
flowchart TD
  Prediction --> Candidate
  Candidate --> Source
  Source --> Rule{Reviewed rule?}
  Rule -->|no| Q[Qualified review required]
  Rule -->|yes| Logic[AND / OR / NOT]
  Allegations --> Logic
  Logic --> S[Supported]
  Logic --> X[Contradicted]
  Logic --> U[Unknown]
  Logic --> N[Not applicable]
  Logic --> R[Requires interpretation]
```

## Knowledge graph schema

```mermaid
erDiagram
  IPC_PROVISION ||--o{ CORRESPONDENCE : source
  BNS_PROVISION ||--o{ CORRESPONDENCE : target
  SOURCE_DOCUMENT ||--o{ CORRESPONDENCE : proves
  REVIEW_RECORD o|--o{ CORRESPONDENCE : qualifies
  PROVISION }o--|| CHAPTER : belongs_to
  PROVISION ||--o{ VERSION : has
```

## Persistence ERD

```mermaid
erDiagram
 USER ||--o{ CASE : owns
 CASE ||--o{ DOCUMENT : contains
 CASE ||--o{ ANALYSIS : receives
 CASE ||--o{ CLARIFICATION_SESSION : has
 CLARIFICATION_SESSION ||--o{ CLARIFICATION_RESPONSE : receives
 USER ||--o{ REVIEW_DECISION : records
 USER ||--o{ STATUTORY_RULE_VERSION : authors
 USER o|--o{ BENCHMARK_ANNOTATION : reviews
```

## Use cases and principal sequence

```mermaid
sequenceDiagram
  actor Analyst
  participant Web
  participant API
  participant Model
  participant Knowledge
  Analyst->>Web: submit alleged narrative
  Web->>API: create case + analyse
  API->>Model: IPC multi-label inference
  Model-->>API: raw/calibrated/conformal output
  API->>Knowledge: candidate mapping + retrieve sources
  Knowledge-->>API: provenance-linked evidence
  API-->>Web: uncertainty decision + questions
  Analyst->>Web: answer clarification
  Web->>API: persist response and reassess
```

## Clarification and human review

```mermaid
flowchart LR
  Gaps --> Rank[Weighted transparent ranking] --> Ask --> ValidateResponse --> Reassess
  Reassess -->|gaps remain and rounds < 5| Ask
  Reassess -->|resolved| CandidateReview
  Reassess -->|limit / ambiguity| HumanReview
  HumanReview --> Evidence --> Decision --> History
```

## Privacy architecture

```mermaid
flowchart LR
  Original --> AccessControlled[(Restricted original)]
  Original --> Detect[Deterministic PII detection] --> Redacted --> Inference
  Detect --> HashedFindings --> Audit
  Redacted --> ReviewQueue
  ReviewQueue -->|no clearance| Blocked[Publication blocked]
```

## Deployment

```mermaid
flowchart TB
  Browser --> Web[Next.js :3000]
  Web --> API[FastAPI :3001]
  API --> Postgres[(PostgreSQL 16)]
  API --> Models[(Local model artefacts)]
  API --> Uploads[(Protected persistent volume)]
  API --> Sources[(Local statutory index)]
```
