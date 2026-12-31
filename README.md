# DO IT NOW

A local-first personal execution and reflection system. DO IT NOW turns annual intentions into measurable work, supports private journaling, and will later use local AI as an analytical assistant.

## Current status

**Batch B — Identity + annual plans/goals (implementation in progress).**

The current implementation branch adds:
- Django authentication with no public registration route.
- Argon2id as the preferred password hasher and 12-character password validation.
- Authenticated application routes and POST-based logout.
- Annual plans with unique years and archive-with-history behaviour.
- Six fixed goal categories.
- Quantitative goals with baseline, target, current value, unit, and derived progress.
- Qualitative goals with milestones and written evidence.
- Supporting key results with weighted progress.
- Updated charcoal-and-muted-gold workspace UI.

The foundation and Batch B changes are on feature branches. Do not treat the batch as verified until CI passes and the local PostgreSQL migration/test workflow succeeds.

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

See [Local development setup](docs/LOCAL_SETUP.md) for Fedora/Linux instructions. The essential sequence is:

1. Create a Python 3.14 virtual environment and install `requirements.txt`.
2. Create a least-privilege PostgreSQL role and the `doitnow` database.
3. Copy `.env.example` to `.env`, set unique secrets, and restrict file permissions.
4. Run `python manage.py migrate` and `python manage.py test`.
5. Create the single local owner with `python manage.py createsuperuser`.
6. Start Django on `127.0.0.1:8000`.

## Engineering principles

- PostgreSQL is mandatory; no silent SQLite fallback.
- Local processing is the default. Remote AI processing of restricted personal context requires explicit approval.
- Original journal content and annual-plan history must remain recoverable.
- Deadline and stagnation detection must be deterministic, not dependent on an LLM.
- Keep the dependency footprint small and avoid premature services/frameworks.
- Never commit credentials, personal entries, database dumps, or local environment files.
- Localhost is not a security boundary against other local users or malware.

## Agile delivery

See [docs/SPRINTS.md](docs/SPRINTS.md), [docs/IMPLEMENTATION_BATCHES.md](docs/IMPLEMENTATION_BATCHES.md), and [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) for acceptance criteria, grouped delivery, and the local security assumptions.

## Local endpoints

- Application: http://127.0.0.1:8000/
- Database readiness: http://127.0.0.1:8000/healthz/

The health endpoint returns only a minimal status and does not disclose connection details.
