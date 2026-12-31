# Local development setup

This guide targets Fedora/Linux, Python 3.14, and PostgreSQL 18.7.

## 1. Get the code

```bash
git clone https://github.com/johnmcallester/doitnow.git
cd doitnow
git checkout feature/project-foundation
```

## 2. Create an isolated Python environment

```bash
python3.14 --version
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Do not install project dependencies into Fedora's system Python.

## 3. Create the PostgreSQL role and database

Ensure PostgreSQL 18.7 is running and accepting local TCP connections on port 5432. Then open a PostgreSQL administrative shell:

```bash
sudo -iu postgres psql
```

Create a dedicated application login and database. Replace the example password with a unique local password:

```sql
CREATE ROLE doitnow_app LOGIN PASSWORD 'replace-with-a-unique-database-password';
CREATE DATABASE doitnow OWNER doitnow_app;
\q
```

The application must not connect as the PostgreSQL superuser. Keep the database password private.

Check connectivity:

```bash
pg_isready -h 127.0.0.1 -p 5432
```

## 4. Configure environment variables

```bash
cp .env.example .env
```

Generate a Django secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Edit `.env` and replace both placeholder secrets. Django loads this file automatically when it starts.

The loader does not override environment variables already supplied by the operating system, CI, or a service manager. Keep `.env` out of version control.

## 5. Apply migrations and start the application

```bash
python manage.py check
python manage.py migrate
python manage.py test
python manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000. The development server binds to loopback; it is not exposed to the LAN.

Check database readiness at http://127.0.0.1:8000/healthz/. A healthy response is:

```json
{"status": "ok", "database": "ok"}
```

The health endpoint intentionally does not return credentials, hostnames, exception messages, or other connection details.

## 6. Git safety checks

Before committing:

```bash
git status --short
git check-ignore .env
git check-ignore backups/example.dump
```

Never commit `.env`, database backups/dumps, personal journal data, or real credentials. The committed `.env.example` contains placeholders only.

## Notes

- PostgreSQL is the only configured database backend. There is no SQLite fallback.
- The initial UI is a foundation placeholder; goals, journaling, reviews, and AI are introduced in later sprints.
- Authentication and production hardening are Sprint 1 work. Do not expose this development build to a network or use it for sensitive entries yet.
- Run the CI workflow against PostgreSQL before considering Sprint 0 complete.
