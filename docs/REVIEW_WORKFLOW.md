# Qualified review workflow

1. A project administrator verifies a reviewer's identity and legal qualification outside LawGuard.
2. The administrator adds a local entry to `configs/reviewer_registry.json`, which is Git-ignored. Required fields are `reviewer_id`, `active`, `qualification_reference`, `can_validate_mapping`, and/or `can_validate_annotation`.
3. The reviewer inspects the official source, wording changes, effective date, source narrative, and privacy flags in the local console.
4. Every submission writes a new SQLite event. Earlier events are retained; there is no overwrite pretending the review never happened.
5. `legally_validated` mapping status means the named qualified reviewer approved that correspondence statement with a source. It does not itself prove the facts of a case or make a model prediction legally correct.
6. A BNS recommendation additionally requires a separately reviewed statutory-condition set and verified facts satisfying every required condition. The Phase 2 registry contains zero such condition sets, so recommendations remain empty.

Do not add sample, placeholder, fictional, or unverified people to the real registry. Tests create explicitly synthetic registries only inside temporary directories.

