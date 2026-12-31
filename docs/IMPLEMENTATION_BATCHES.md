# DO IT NOW — Implementation batches

Related sprints are grouped into coherent implementation batches to reduce setup and review overhead. Each sprint's acceptance criteria remain independently testable; batching does not waive them.

| Batch | Included sprints | Outcome |
|---|---|---|
| A | Sprint 0 | Reproducible Django/PostgreSQL foundation |
| B | Sprints 1 + 2 | Secure single-user identity, annual plans, goal management |
| C | Sprints 3 + 4 | Execution/accountability and private journaling |
| D | Sprints 5 + 6 | Reviews/analytics and local AI analyst/chat |
| E | Sprint 7 | Configurable providers, selective fallback, release hardening |

## Batch B acceptance gate

- Authentication is required for application pages and mutations; health readiness remains a minimal unauthenticated endpoint.
- No public registration route exists. Create the owner account locally with Django's `createsuperuser`.
- Argon2id is the preferred password hasher; password validation enforces a 12-character minimum.
- Annual plans are unique by year and can be archived without deleting history.
- The six goal categories are fixed in the model.
- Quantitative goals require baseline, target, current value, and unit; target must differ from baseline.
- Qualitative goals use milestones and written evidence, not numeric targets.
- Goal and milestone mutations use POST and CSRF protection.
- Automated tests cover authentication, authorization, validation, progress calculations, and history preservation.
- PostgreSQL CI must pass before merge; local installation/migration smoke testing remains a developer-side gate.

Implementation can proceed in larger batches without requiring intermediate command output. A batch is not declared verified until CI and required local smoke tests pass.
