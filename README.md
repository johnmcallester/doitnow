# DO IT NOW

A local-first personal execution and reflection system. DO IT NOW is designed to help turn annual intentions into measurable work, maintain a private journal, review progress, and use local AI as an analytical assistant.

## Current status

**Sprint 0 — Engineering foundation (implementation in progress).**

The current increment provides:
- Django 5.2 LTS project foundation.
- PostgreSQL-only database configuration.
- Environment-based settings and secret handling.
- Loopback-bound development workflow.
- Initial charcoal-and-muted-gold interface.
- Database readiness endpoint.
- PostgreSQL-backed automated tests and GitHub Actions CI.

Goals, journaling, reviews, authentication hardening, and AI features are intentionally staged for later sprints. Do not use this foundation build for sensitive journal data yet.

## Technology

| Component | Choice |
|---|---|
| Python | 3.14 |
| Backend | Django 5.2.20 LTS |
| Database | PostgreSQL 18.7 |
| PostgreSQL driver | Psycopg 3.3.11 |
| Frontend | Django templates, vanilla JavaScript, CSS |
| Charts | Chart.js (planned) |
| Local AI | Ollama / Qwen3 4B (planned) |

## Quick start

See [Local development setup](docs/LOCAL_SETUP.md) for the full Fedora/Linux instructions.

At a high level:

1. Create a Python 3.14 virtual environment.
2. Install `requirements.txt`.
3. Create a least-privilege PostgreSQL role and the `doitnow` database.
4. Copy `.env.example` to `.env`, set unique secrets, and export the variables.
5. Run migrations and tests.
6. Start Django on `127.0.0.1:8000`.

## Engineering principles

- PostgreSQL is mandatory; no silent SQLite fallback.
- Local processing is the default. Remote AI processing of restricted personal context requires explicit approval.
- Original journal content and annual-plan history must remain recoverable.
- Deadline and stagnation detection must be deterministic, not dependent on an LLM.
- Keep the dependency footprint small and avoid premature services/frameworks.
- Never commit credentials, personal entries, database dumps, or local environment files.

## Agile delivery

See [docs/SPRINTS.md](docs/SPRINTS.md) for sprint objectives, scope, acceptance criteria, exit evidence, and the Definition of Done.

## Local endpoints

- Application: http://127.0.0.1:8000/
- Database readiness: http://127.0.0.1:8000/healthz/

The health endpoint returns only a minimal status and does not disclose connection details.
