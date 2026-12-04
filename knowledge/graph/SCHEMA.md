# Legal knowledge graph schema

Planned node types are `IPCProvision`, `BNSProvision`, `StatutoryCondition`, and `OfficialSource`. Candidate edges use `CORRESPONDS_TO` with relationship type, effective date, source reference, confidence category, legal-review status, and change notes. An official table edge does not imply semantic equivalence. Phase 1 stores these edges in the versioned mapping CSV; graph materialization is deferred.

