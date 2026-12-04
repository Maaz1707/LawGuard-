-- LawGuard Phase 3 PostgreSQL migration 0001.
-- JSONB and TIMESTAMPTZ are intentionally PostgreSQL-native; SQLite local development uses SQLAlchemy metadata.
CREATE TABLE IF NOT EXISTS users (
  id VARCHAR(36) PRIMARY KEY, email VARCHAR(320) UNIQUE NOT NULL, display_name VARCHAR(200) NOT NULL,
  password_hash TEXT NOT NULL, role VARCHAR(32) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE,
  qualification_reference TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);
CREATE TABLE IF NOT EXISTS cases (
  id VARCHAR(36) PRIMARY KEY, owner_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(300) NOT NULL, narrative_original TEXT NOT NULL, narrative_redacted TEXT NOT NULL,
  language VARCHAR(20) NOT NULL, event_date DATE, filing_date DATE, status VARCHAR(40) NOT NULL DEFAULT 'draft',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_cases_owner_updated ON cases(owner_id, updated_at);
CREATE TABLE IF NOT EXISTS documents (
  id VARCHAR(36) PRIMARY KEY, case_id VARCHAR(36) NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  filename VARCHAR(255) NOT NULL, media_type VARCHAR(150) NOT NULL, sha256 VARCHAR(64) NOT NULL,
  byte_size INTEGER NOT NULL, storage_path TEXT NOT NULL, extraction_status VARCHAR(40) NOT NULL,
  original_text TEXT, transformed_text TEXT, language VARCHAR(20), created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_documents_case ON documents(case_id);
CREATE TABLE IF NOT EXISTS analyses (
  id VARCHAR(36) PRIMARY KEY, case_id VARCHAR(36) NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  model_id VARCHAR(200) NOT NULL, knowledge_version VARCHAR(100) NOT NULL, result JSONB NOT NULL,
  decision VARCHAR(50) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_analyses_case_created ON analyses(case_id, created_at);
CREATE TABLE IF NOT EXISTS clarification_sessions (
  id VARCHAR(36) PRIMARY KEY, case_id VARCHAR(36) NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  status VARCHAR(30) NOT NULL, asked_questions JSONB NOT NULL, remaining_gaps JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS clarification_responses (
  id VARCHAR(36) PRIMARY KEY, session_id VARCHAR(36) NOT NULL REFERENCES clarification_sessions(id) ON DELETE CASCADE,
  question_id VARCHAR(100) NOT NULL, response TEXT NOT NULL, validated BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), UNIQUE(session_id, question_id)
);
CREATE TABLE IF NOT EXISTS review_decisions (
  id VARCHAR(36) PRIMARY KEY, case_id VARCHAR(36) REFERENCES cases(id) ON DELETE CASCADE,
  reviewer_id VARCHAR(36) NOT NULL REFERENCES users(id), review_type VARCHAR(50) NOT NULL,
  target_id VARCHAR(200) NOT NULL, status VARCHAR(50) NOT NULL, evidence_reference TEXT NOT NULL,
  notes TEXT NOT NULL DEFAULT '', payload JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS statutory_rule_versions (
  id VARCHAR(36) PRIMARY KEY, bns_section VARCHAR(20) NOT NULL, version INTEGER NOT NULL, rule JSONB NOT NULL,
  review_status VARCHAR(50) NOT NULL, author_id VARCHAR(36) NOT NULL REFERENCES users(id),
  reviewer_id VARCHAR(36) REFERENCES users(id), source_reference TEXT NOT NULL, effective_from DATE,
  supersedes_id VARCHAR(36) REFERENCES statutory_rule_versions(id), created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(bns_section, version)
);
CREATE TABLE IF NOT EXISTS benchmark_annotations (
  id VARCHAR(36) PRIMARY KEY, record_id VARCHAR(200) NOT NULL, dataset_version VARCHAR(100) NOT NULL,
  category VARCHAR(50) NOT NULL, source_type VARCHAR(40) NOT NULL, parent_group_id VARCHAR(200),
  annotation JSONB NOT NULL, status VARCHAR(40) NOT NULL, reviewer_id VARCHAR(36) REFERENCES users(id),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS model_versions (
  id VARCHAR(100) PRIMARY KEY, architecture VARCHAR(100) NOT NULL, target VARCHAR(30) NOT NULL,
  artifact_path TEXT NOT NULL, artifact_sha256 VARCHAR(64) NOT NULL, metadata_json JSONB NOT NULL,
  serving_status VARCHAR(40) NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS audit_events (
  id VARCHAR(36) PRIMARY KEY, actor_id VARCHAR(36), request_id VARCHAR(36) NOT NULL, action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(80) NOT NULL, resource_id VARCHAR(200), outcome VARCHAR(30) NOT NULL,
  details JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_audit_created ON audit_events(created_at);
CREATE INDEX IF NOT EXISTS ix_audit_resource ON audit_events(resource_type, resource_id);
