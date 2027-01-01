# DO IT NOW

A local-first personal execution and reflection system. DO IT NOW turns annual intentions into measurable work, supports private journaling, and provides local AI analysis with explicit controls for remote providers.

## Current implementation

**Batches A–E are implemented on stacked feature branches; integration and final verification are pending.**

The CI workflow explicitly checks out the branch ref for reliable verification of API-created commits.

- Django authentication, Argon2id password hashing, and private application routes.
- Annual plans and six fixed goal categories; quantitative key results and qualitative milestones.
- Append-only progress history and deterministic accountability events.
- Daily/event-triggered journaling with preserved edit history.
- Weekly, monthly, quarterly, and annual reviews with deterministic metrics and category visualization.
- Persistent AI chat threads and streaming responses through local Ollama / Qwen3 4B.
- AI Analyst context limited to goal, progress, and accountability data by default; optional journal retrieval requires a separate setting and per-request selection, with explicit approval for remote processing.
- Configurable OpenAI-compatible providers, encrypted API-key storage, connection tests, and a single-enabled-provider policy. Provider failures return an error; no automatic fallback is performed.
- Fernet-encrypted PostgreSQL backup and explicit-confirmation restore management commands.

Do not treat a batch as release-verified until its CI run, local PostgreSQL migration/test workflow, and required local Ollama/provider smoke tests pass. The pull requests are intentionally stacked; integrate them in dependency order.

## Technology

| Component | Choice |
|---|---|
| Python | 3.14 |
| Backend | Django 5.2.20 LTS |
| Database | PostgreSQL 18.7 |
| PostgreSQL driver | Psycopg 3.3.11 |
| Frontend | Django templates, vanilla JavaScript, CSS |
| Charts | Chart.js |
| Local AI | Ollama / Qwen3 4B |
| Credential encryption | Fernet via cryptography |

## Quick start

See [Local development setup](docs/LOCAL_SETUP.md) for Fedora/Linux instructions. The essential sequence is:

1. Create a Python 3.14 virtual environment and install `requirements.txt`.
2. Create a least-privilege PostgreSQL role and the `doitnow` database.
3. Copy `.env.example` to `.env`, set unique secrets, and restrict file permissions.
4. Run `python manage.py migrate` and `python manage.py test`.
5. Create the single local owner with `python manage.py createsuperuser`.
6. Start Django on `127.0.0.1:8000`.

## Encrypted database backups

Configure a separate `DOITNOW_BACKUP_ENCRYPTION_KEY` in `.env`, then:

```bash
python manage.py backup_db backups/doitnow-$(date +%F-%H%M).dump.enc
python manage.py restore_db backups/doitnow-YYYY-MM-DD-HHMM.dump.enc --confirm
```

Restore is destructive to matching database objects. Verify the target database and backup key before using `--confirm`. Keep the backup key in a protected offline location; encrypted backups cannot be recovered without it.

## Engineering principles

- PostgreSQL is mandatory; no silent SQLite fallback.
- Local processing is the default. Remote AI processing of restricted personal context requires explicit approval.
- Original journal content and annual-plan history must remain recoverable.
- Deadline and stagnation detection must be deterministic, not dependent on an LLM.
- Keep the dependency footprint small and avoid premature services/frameworks.
- Never commit credentials, personal entries, database dumps, or local environment files.
- Localhost is not a security boundary against other local users or malware.

## Agile delivery

See [docs/SPRINTS.md](docs/SPRINTS.md), [docs/IMPLEMENTATION_BATCHES.md](docs/IMPLEMENTATION_BATCHES.md), and [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) for acceptance criteria, grouped delivery, and security assumptions.

## Local endpoints

- Application: http://127.0.0.1:8000/
- Database readiness: http://127.0.0.1:8000/healthz/

The health endpoint returns only a minimal status and does not disclose connection details.
