# Local development setup

This guide targets Fedora/Linux, Python 3.14, and PostgreSQL 18.7.

## 1. Get the code

```bash
git clone https://github.com/johnmcallester/doitnow.git
cd doitnow
git checkout feature/provider-settings-fallback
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

The application must not connect as the PostgreSQL superuser. Keep the database password private. If the role/database already exist, do not recreate them; reset the role password if needed and update the local `.env`.

Test TCP password authentication (this is the same transport Django uses):

```bash
psql -h 127.0.0.1 -p 5432 -U doitnow_app -d doitnow
```

## 4. Configure environment variables

```bash
cp .env.example .env
chmod 600 .env
```

Generate a Django secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Edit `.env` and replace the Django secret and PostgreSQL password. If you plan to store provider API keys or create backups, also replace the credential and backup encryption placeholders with two separately generated Fernet keys (the dedicated steps below explain this). Django loads this file automatically through python-dotenv when it starts. You do not need to run `source .env`; shell exporting is optional.

The loader does not override environment variables already supplied by the operating system, CI, or a service manager. Keep `.env` out of version control.

## 5. Apply migrations and create the owner account

```bash
python manage.py check
python manage.py migrate
python manage.py test
python manage.py createsuperuser
```

Use a unique username and a strong password of at least 12 characters. Public self-registration is intentionally disabled; this is a single-user local application.

## 6. Collect static assets and start the application

Static assets are served by WhiteNoise because this project defaults to `DEBUG=False`, including when running the local server. Collect them before starting Django:

```bash
python manage.py collectstatic --noinput
python manage.py runserver 127.0.0.1:8000
```

When CSS or JavaScript files change, run `collectstatic` again. WhiteNoise serves the collected files from `STATIC_ROOT`; it does not serve directly from `static/` in production mode.

Open http://127.0.0.1:8000 and sign in with the owner account. The development server binds to loopback; it is not exposed to the LAN.

Check database readiness at http://127.0.0.1:8000/healthz/. A healthy response is:

```json
{"status": "ok", "database": "ok"}
```

The health endpoint intentionally does not return credentials, hostnames, exception messages, or other connection details.

## 7. Local AI (Sprint 6)

The AI features use your local Ollama service. Ensure Ollama is reachable from the host at `http://127.0.0.1:11434` and that the configured model is installed:

```bash
ollama list
ollama pull qwen3:4b
```

The defaults are `DOITNOW_OLLAMA_BASE_URL=http://127.0.0.1:11434/v1` and `DOITNOW_OLLAMA_MODEL=qwen3:4b`. Override them in `.env` if your local Ollama host mapping differs. The initial adapter deliberately accepts loopback URLs only; additional provider configuration is available in Sprint 7.

AI Chat sends the current thread's messages to local Ollama. AI Analyst sends goal metadata, recent progress notes, and unresolved accountability events. Neither feature attaches journal entries. No automatic provider fallback is implemented.

## 8. Dependency audit

Run the same dependency vulnerability check used by CI:

```bash
python -m pip install pip-audit
pip-audit -r requirements.txt
```

Review and resolve reported advisories before upgrading or releasing the application.

## 9. Git safety checks

Before committing:

```bash
git status --short
git check-ignore .env
git check-ignore backups/example.dump
```

Never commit `.env`, database backups/dumps, personal journal data, or real credentials. The committed `.env.example` contains placeholders only.

## Security notes

Read [THREAT_MODEL.md](THREAT_MODEL.md) before storing sensitive information.

- PostgreSQL is the only configured database backend. There is no SQLite fallback.
- Argon2id is the preferred password hasher; Django's password validators enforce a 12-character minimum for password-setting flows.
- There is no public registration endpoint. Create the local owner through `createsuperuser`.
- The application is intended for one trusted local OS account. Loopback binding does not protect the database or files from another local user with sufficient permissions, malware, or a compromised OS account.
- Do not expose this development server to a network.
- Run the PostgreSQL CI workflow and local migration/test smoke checks before considering the batch verified.


## 10. Provider settings and credential encryption (Sprint 7)

Generate a dedicated Fernet key and place it in your private `.env` file. Do not reuse the Django secret key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Set `DOITNOW_CREDENTIAL_ENCRYPTION_KEY` to the generated value. Keep a secure offline backup of this key alongside your encrypted database backups. If the key is lost, stored provider API keys cannot be recovered. If it is compromised, replace it and re-enter provider credentials; existing encrypted values will not decrypt under a new key.

Open **AI Settings** in the application to add an OpenAI-compatible provider, test connectivity, and enable or disable providers. Only one provider can be enabled at a time; enabling another automatically disables the previous one. New providers are saved disabled. If the enabled provider fails, the request returns an error and does not switch providers. API keys are write-only in the interface: enter a replacement or explicitly remove the stored key. The initial Ollama provider is created automatically and enabled by default.

Remote provider endpoints must use HTTPS and resolve only to public IP addresses. Provider redirects are rejected. These controls reduce SSRF risk but do not make arbitrary endpoints risk-free; configure only providers you trust.


## 11. Encrypted PostgreSQL backup and restore

Generate a separate Fernet key for backups and set `DOITNOW_BACKUP_ENCRYPTION_KEY` in `.env`. Do not reuse the provider credential key. Keep both keys in a protected offline location.

Create a new encrypted backup (the command refuses to overwrite an existing file):

```bash
mkdir -p backups
chmod 700 backups
python manage.py backup_db "backups/doitnow-$(date +%F-%H%M).dump.enc"
```

Restore only after verifying the target database and backup key. Restore replaces matching database objects and requires an explicit confirmation flag:

```bash
python manage.py restore_db backups/doitnow-YYYY-MM-DD-HHMM.dump.enc --confirm
```

The commands use PostgreSQL `pg_dump`/`pg_restore`; keep the PostgreSQL client tools compatible with the server version. Test a restore periodically in a disposable database. A successful backup command alone does not prove recoverability.


Journal analysis is opt-in. In **AI Settings**, enable the local journal-context permission before the AI Analyst can retrieve the 10 most recent entries. Then select journal context on an individual analysis request. If the single enabled provider is remote, the separate per-request remote approval must also be checked. General AI Chat never receives journal entries.
