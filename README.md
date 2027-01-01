# DO IT NOW

**A local-first personal execution, accountability, and reflection system.**

DO IT NOW turns annual intentions into measurable goals, records execution and reflection, and provides AI-assisted analysis under explicit privacy controls. It is designed to run on a single trusted computer with PostgreSQL as its only supported database.

> **Project status:** The integrated application is on `main`. Run the installation, migration, test, and smoke-check steps below before relying on a deployment. This project is intended for a trusted local user, not direct public-internet exposure.

## Contents

- [What it does](#what-it-does)
- [Technology stack](#technology-stack)
- [Requirements](#requirements)
- [Installation](#installation)
  - [1. Obtain the source](#1-obtain-the-source)
  - [2. Install system prerequisites](#2-install-system-prerequisites)
  - [3. Create a Python environment](#3-create-a-python-environment)
  - [4. Create the PostgreSQL database](#4-create-the-postgresql-database)
  - [5. Configure environment variables and generate keys](#5-configure-environment-variables-and-generate-keys)
  - [6. Run migrations and tests](#6-run-migrations-and-tests)
  - [7. Create the application owner](#7-create-the-application-owner)
  - [8. Collect static assets](#8-collect-static-assets)
  - [9. Start and verify the application](#9-start-and-verify-the-application)
- [Configure AI](#configure-ai)
- [Encrypted database backups](#encrypted-database-backups)
- [Updating the application](#updating-the-application)
- [Troubleshooting](#troubleshooting)
- [Security and privacy model](#security-and-privacy-model)
- [Project structure](#project-structure)

## What it does

- Annual plans with six goal categories: Relationship, Health, Spiritual, Professional, Financial, and Personal.
- Quantitative goals, key results, qualitative goals, milestones, and evidence.
- Progress history and deterministic accountability events.
- Private journaling with revision history.
- Weekly, monthly, quarterly, and annual reviews with historical metrics.
- AI Chat with persistent, searchable, pinnable, renameable, and deletable conversation threads.
- AI Analyst for goal, progress, and accountability insights.
- Local Ollama support and configurable OpenAI-compatible providers.
- Encrypted storage of provider API credentials.
- PostgreSQL backup and restore using Fernet-encrypted backup files.
- Custom production error pages and WhiteNoise static-file serving when `DEBUG=False`.

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.14 |
| Web framework | Django 5.2.20 LTS |
| Database | PostgreSQL 18.x |
| PostgreSQL driver | Psycopg 3.3.11 |
| Frontend | Django templates, vanilla JavaScript, CSS |
| Static files | WhiteNoise |
| Password hashing | Argon2 |
| Credential and backup encryption | Fernet (`cryptography`) |
| Local AI option | Ollama with Qwen3 4B |
| Charts | Chart.js |

The exact Python package versions are pinned in [requirements.txt](requirements.txt). PostgreSQL is mandatory; there is no SQLite fallback.

## Requirements

- Linux (the commands below target Fedora; adapt package-manager commands for other distributions).
- Python 3.14.
- PostgreSQL 18.x, running locally and accepting TCP connections on `127.0.0.1:5432`.
- Git.
- A modern browser.
- Optional: Ollama and the `qwen3:4b` model for local AI.

The application binds to loopback by default. Do not expose Django's development server directly to a LAN or the public internet.

## Installation

### 1. Obtain the source

Clone the repository and enter its directory:

```bash
git clone https://github.com/johnmcallester/doitnow.git
cd doitnow
git switch main
git pull --ff-only origin main
```

If you already have a clone:

```bash
cd doitnow
git switch main
git pull --ff-only origin main
```

### 2. Install system prerequisites

On Fedora, install Git, PostgreSQL server/client tools, and Python 3.14 if they are not already installed:

```bash
sudo dnf install git postgresql-server postgresql-contrib python3.14
```

If the PostgreSQL data directory has not been initialized on this machine, initialize it once:

```bash
sudo postgresql-setup --initdb
```

Enable and start PostgreSQL:

```bash
sudo systemctl enable --now postgresql
sudo systemctl status postgresql --no-pager
```

Confirm the installed versions:

```bash
python3.14 --version
psql --version
```

Use a PostgreSQL 18.x server for the tested configuration. If your distribution provides a different major version, install PostgreSQL 18 from the appropriate PostgreSQL package repository before continuing.

### 3. Create a Python environment

Do not install project packages into Fedora's system Python.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For every new terminal session, activate the environment again:

```bash
cd /path/to/doitnow
source .venv/bin/activate
```

### 4. Create the PostgreSQL database

Open a PostgreSQL administrative shell:

```bash
sudo -iu postgres psql
```

Create a dedicated application role and database. Replace the sample password with a unique, strong password:

```sql
CREATE ROLE doitnow_app LOGIN PASSWORD 'REPLACE_WITH_A_UNIQUE_DATABASE_PASSWORD';
CREATE DATABASE doitnow OWNER doitnow_app;
\q
```

Do not run the application as the PostgreSQL superuser. If the role or database already exists, do not create duplicates; reset the role password if necessary and use the same value in the environment file.

Test password authentication over TCP, which is how Django connects:

```bash
psql -h 127.0.0.1 -p 5432 -U doitnow_app -d doitnow
```

Enter the database password when prompted, then exit with:

```sql
\q
```

If this connection fails, resolve PostgreSQL service, listener, authentication, role, or database issues before proceeding.

### 5. Configure environment variables and generate keys

Copy the example environment file and restrict its permissions:

```bash
cp .env.example .env
chmod 600 .env
```

Generate three independent secrets. Run these commands inside the activated virtual environment.

**A. Django application secret**

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

**B. Provider API-key encryption key**

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

**C. Database-backup encryption key**

Run the Fernet command a second time to generate a different key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Do not reuse one key for multiple purposes. In particular, the Django `SECRET_KEY`, provider credential key, and backup encryption key must all be different.

Edit `.env` and replace every placeholder. A local configuration should resemble:

```dotenv
DJANGO_SECRET_KEY=paste-the-generated-django-secret
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
DJANGO_SECURE_SSL_REDIRECT=false
# For trusted LAN access over HTTP only; keep true when using HTTPS.
DJANGO_SESSION_COOKIE_SECURE=false
DJANGO_CSRF_COOKIE_SECURE=false
DJANGO_LOG_LEVEL=INFO

POSTGRES_DB=doitnow
POSTGRES_USER=doitnow_app
POSTGRES_PASSWORD=the-same-password-used-when-creating-the-role
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

DOITNOW_OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
DOITNOW_OLLAMA_MODEL=qwen3:4b

DOITNOW_CREDENTIAL_ENCRYPTION_KEY=paste-the-first-generated-fernet-key
DOITNOW_BACKUP_ENCRYPTION_KEY=paste-the-second-generated-fernet-key
```

The values above are configuration examples, not real secrets. Do not include quote marks around values unless they are part of the value.

Re-apply restrictive permissions after editing:

```bash
chmod 600 .env
```

Django loads `.env` automatically through `python-dotenv`. You do **not** need to run `source .env` or export its values manually. Existing environment variables take precedence over `.env`.

**Key custody is critical:**

- Keep the Django secret private. Changing it invalidates existing signed sessions and other Django-signed values.
- The credential encryption key is required to decrypt provider API keys stored in the database. Losing it makes those stored credentials unrecoverable.
- The backup encryption key is required to decrypt backup files. Losing it makes those backups unrecoverable.
- Store protected offline copies of both Fernet keys, separately from the database and encrypted backup files.
- Never commit `.env`, paste keys into chat, or store real keys in source control.
- Do not regenerate an encryption key as a routine fix. Existing ciphertext cannot be decrypted with a newly generated key.

### 6. Run migrations and tests

Check the Django configuration:

```bash
python manage.py check
```

Apply all database migrations:

```bash
python manage.py migrate
```

Run the automated test suite:

```bash
python manage.py test
```

Do not continue to normal use if migrations or tests fail. Resolve the underlying issue first.

### 7. Create the application owner

Create the single local application owner:

```bash
python manage.py createsuperuser
```

Despite Django's command name, this is the supported command for creating the initial privileged user account. The built-in Django Admin web interface at `/admin/` is intentionally disabled; this command remains available for account provisioning.

Choose a unique username and a strong password. Public self-registration is not part of this application.

### 8. Collect static assets

The project uses WhiteNoise to serve static assets when `DEBUG=False`. Collect the files before starting the server:

```bash
python manage.py collectstatic --noinput
```

When CSS, JavaScript, images, or other static assets change after an update, run `collectstatic` again.

### 9. Start and verify the application

Start the local server bound to loopback:

```bash
python manage.py runserver 127.0.0.1:8000
```

Open:

- Application: http://127.0.0.1:8000/
- Database readiness: http://127.0.0.1:8000/healthz/

Sign in using the account created in step 7. The health endpoint should return:

```json
{"status": "ok", "database": "ok"}
```

Verify that static assets load successfully in the browser's Network panel. Requests such as `/static/css/app.css` should return HTTP 200, not 404.

The application does not expose Django Admin. Requests to `/admin/` should return the custom 404 page.

## Production deployment with Nginx and Gunicorn

The repository includes a systemd unit at [deploy/systemd/doitnow.service](deploy/systemd/doitnow.service) and an Nginx site configuration at [deploy/nginx/doitnow.conf](deploy/nginx/doitnow.conf). They assume this layout on the server:

- Application: /app/doitnow
- Virtual environment: /app/doitnow/.venv
- Environment file: /app/doitnow/.env
- Service account: doitnow
- Nginx group: www-data (change this to nginx on distributions where that is the Nginx worker group)
- Gunicorn socket: /run/doitnow/gunicorn.sock

### 1. Install the application and create a service account

Create a dedicated, non-login account and deploy the repository under /app/doitnow. Ensure the service account owns the application directory and can read .env. Do not run Gunicorn as root.

Example on Ubuntu/Debian:

```bash
sudo useradd --system --home /app/doitnow --shell /usr/sbin/nologin doitnow
sudo install -d -o doitnow -g www-data -m 0750 /app/doitnow
```

Clone or copy the project into /app/doitnow, then create the environment and install pinned dependencies:

```bash
cd /app/doitnow
sudo -u doitnow python3.14 -m venv .venv
sudo -u doitnow .venv/bin/python -m pip install --upgrade pip
sudo -u doitnow .venv/bin/pip install -r requirements.txt
```

Copy and configure .env as described in the installation section. For a public HTTPS deployment, set at least:

```dotenv
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=your-domain.example,www.your-domain.example
DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.example,https://www.your-domain.example
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_SESSION_COOKIE_SECURE=true
DJANGO_CSRF_COOKIE_SECURE=true
```

Use your actual domain names. Keep .env readable by the doitnow service account and inaccessible to other untrusted users (for example, owner doitnow, mode 0600). Configure PostgreSQL and the encryption keys before starting the service.

### 2. Prepare Django

Run migrations, checks, and static collection as the service account:

```bash
cd /app/doitnow
sudo -u doitnow .venv/bin/python manage.py check
sudo -u doitnow .venv/bin/python manage.py migrate
sudo -u doitnow .venv/bin/python manage.py collectstatic --noinput
```

Create the application owner with createsuperuser if this is a fresh installation.

### 3. Install and enable the systemd unit

Review the unit file before installation. If your Nginx worker group is nginx rather than www-data, change Group=www-data accordingly. The service account must be able to traverse the parent directories and read the project and environment file.

```bash
sudo install -o root -g root -m 0644 deploy/systemd/doitnow.service /etc/systemd/system/doitnow.service
sudo systemctl daemon-reload
sudo systemctl enable --now doitnow
sudo systemctl status doitnow --no-pager
sudo journalctl -u doitnow -n 100 --no-pager
```

The unit creates /run/doitnow at service start and runs Gunicorn on /run/doitnow/gunicorn.sock. The runtime directory is recreated automatically after reboot. Gunicorn uses three workers by default; tune this based on available memory and workload.

### 4. Configure Nginx

The ready-to-adapt virtual host is [deploy/nginx/doitnow.conf](deploy/nginx/doitnow.conf). It configures:

- HTTP on port 80 redirecting to HTTPS.
- HTTPS on port 443 for `doitnow.collytech.com` and `www.doitnow.collytech.com`.
- TLS 1.2 and TLS 1.3.
- A 25 MB request-body limit.
- Static files served directly from `/app/doitnow/staticfiles/`.
- Dynamic requests proxied to the Gunicorn Unix socket at `/run/doitnow/gunicorn.sock`.
- Forwarded host, client IP, and HTTPS scheme headers.

The certificate paths in the sample use Certbot's standard layout:

```nginx
ssl_certificate     /etc/letsencrypt/live/doitnow.collytech.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/doitnow.collytech.com/privkey.pem;
```

Obtain and install valid certificates for both hostnames before enabling the HTTPS server block. If your certificate covers only the apex hostname, remove `www.doitnow.collytech.com` from both `server_name` directives or obtain a certificate that covers it too.

On Ubuntu/Debian, install the site configuration and enable it (adjust the repository path if needed):

```bash
sudo ln -s /app/doitnow/deploy/nginx/doitnow.conf /etc/nginx/sites-available/doitnow
sudo ln -s /etc/nginx/sites-available/doitnow /etc/nginx/sites-enabled/doitnow
sudo nginx -t
sudo systemctl reload nginx
```

On distributions that use `/etc/nginx/conf.d/`, place the configuration there instead. Ensure the Nginx worker account belongs to the `www-data` group used by the systemd unit, or change `Group=` in the unit and the socket-access setup to match the actual Nginx worker group. Nginx must be able to traverse `/app` and `/app/doitnow`, read the collected static files, and connect to the socket.

Nginx must overwrite, not merely pass through, the `X-Forwarded-Proto` header. Django trusts this header for HTTPS detection because requests arrive through the local reverse proxy.

Validate and reload Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

### 5. Verify the deployment

```bash
sudo systemctl is-active doitnow
sudo journalctl -u doitnow -f
curl -I https://your-domain.example/
```

Do not expose Gunicorn's Unix socket or a separate Gunicorn TCP listener publicly. Keep PostgreSQL bound to localhost or a protected private interface, maintain encrypted backups, and use HTTPS for all browser traffic. The service unit is a starting production deployment configuration; review OS permissions, TLS configuration, firewall rules, monitoring, and backup/restore procedures for the host.

## Install DO IT NOW on a mobile device

DO IT NOW includes Progressive Web App (PWA) metadata, a custom charcoal-and-gold icon set, and a service worker. Serve the application over HTTPS (as configured in the Nginx deployment) to enable installation and service-worker features. Browser installation is generally unavailable from an ordinary HTTP origin, except for localhost development.

### Android (Chrome and compatible browsers)

1. Open `https://doitnow.collytech.com` and sign in.
2. If Chrome offers an install prompt, use **Install app** in the application header or the browser's **Install app** menu.
3. Confirm installation. DO IT NOW will appear in the launcher and open in standalone app mode.

The in-app install control appears only when the browser exposes its native installation prompt. If it does not appear, use the browser menu and choose **Install app** or **Add to Home screen**.

### iPhone and iPad (Safari)

1. Open the HTTPS site in Safari.
2. Tap **Share**.
3. Choose **Add to Home Screen**.
4. Confirm the name and tap **Add**.

iOS controls the Add to Home Screen flow; it does not expose the same JavaScript installation prompt used by Chromium browsers.

### Offline and privacy behavior

- The service worker is served from `/service-worker.js` with an application-wide scope.
- The web app manifest defines standalone display mode, theme colors, and scalable app icons.
- The worker caches the generic offline page and same-origin static assets.
- Authenticated HTML pages, journal entries, goals, AI conversations, and other dynamic responses are never cached.
- Offline mode therefore provides a safe fallback screen, not offline access to private application data.

After deploying PWA changes, run `python manage.py collectstatic --noinput`, restart Gunicorn, and reload Nginx. On a device with an older service worker, close and reopen the installed app or clear the site's stored data if the new shell assets do not appear.

## Configure AI

AI is optional; the goals, journaling, and review features do not require an AI provider.

### Local Ollama

Install Ollama using its official installation instructions, start the Ollama service, then download the configured model:

```bash
ollama pull qwen3:4b
ollama list
```

Confirm that the service is reachable from the host at `http://127.0.0.1:11434`. The default OpenAI-compatible endpoint is:

- Base URL: `http://127.0.0.1:11434/v1`
- Model: `qwen3:4b`

The application initializes its local Ollama provider automatically. Provider configuration and activation are managed under **AI Settings**.

### OpenAI-compatible remote provider

In **AI Settings**, add a provider with its name, base URL, model identifier, and API key (if required). Test the connection, then explicitly enable the provider.

- Only one provider can be enabled at a time.
- New providers are saved disabled.
- Enabling a provider disables the previously enabled provider.
- If the active provider fails, the request reports an error; there is no automatic fallback.
- Remote provider endpoints must use HTTPS and pass the application's URL validation.
- API keys are encrypted in the database using `DOITNOW_CREDENTIAL_ENCRYPTION_KEY`.

Do not configure providers you do not trust. A remote provider receives the prompts and context required for the operation being performed.

### AI privacy controls

- General AI Chat receives its conversation history, not journal entries.
- AI Analyst uses goal, progress, and accountability context by default.
- Journal context is excluded unless the local journal-context setting is enabled and journal context is explicitly selected for that analysis.
- Sending journal context to a remote provider requires separate per-request approval.
- The AI does not silently edit journal entries or goals.
- Accountability and deadline detection are deterministic application logic, not LLM decisions.

Review the privacy settings before using remote AI with personal information.

## Encrypted database backups

The backup encryption key must be configured as `DOITNOW_BACKUP_ENCRYPTION_KEY` in `.env`. It must be different from the provider credential encryption key.

Create a private backup directory and an encrypted PostgreSQL backup:

```bash
mkdir -p backups
chmod 700 backups
python manage.py backup_db "backups/doitnow-$(date +%F-%H%M).dump.enc"
```

The command refuses to overwrite an existing backup. Protect the resulting file and keep the backup encryption key in a separate, secure offline location.

Restore requires an explicit confirmation flag and can replace database objects in the target database. Verify the target database and key before running it:

```bash
python manage.py restore_db backups/doitnow-YYYY-MM-DD-HHMM.dump.enc --confirm
```

Replace the example filename with the actual backup path. Test restores periodically in a disposable database; a successful backup operation alone does not prove that the backup is recoverable.

The backup commands require compatible PostgreSQL `pg_dump` and `pg_restore` client tools.

## Updating the application

Before updating, create and verify a fresh encrypted backup.

```bash
# From the project directory
source .venv/bin/activate
python manage.py backup_db "backups/pre-update-$(date +%F-%H%M).dump.enc"

git switch main
git pull --ff-only origin main

python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py test
python manage.py collectstatic --noinput
```

Restart the application after the update. Read release notes and migration notes before applying updates to a database containing important personal data.

## Troubleshooting

| Symptom | Checks |
|---|---|
| Django reports missing `DJANGO_SECRET_KEY` | Confirm `.env` exists in the project root, contains the variable, and the process is running from the correct project. |
| PostgreSQL connection refused | Check `sudo systemctl status postgresql`, the listener address, and port 5432. |
| Password authentication failed | Confirm the PostgreSQL role password matches `POSTGRES_PASSWORD` in `.env`; test with `psql -h 127.0.0.1 -U doitnow_app -d doitnow`. |
| Static files return 404 | Run `python manage.py collectstatic --noinput`, verify WhiteNoise is installed and configured, then restart Django and hard-refresh the browser. |
| AI provider unavailable | Confirm the provider is enabled, its base URL/model are correct, and the provider service is reachable. For Ollama, check `ollama list` and `ollama pull qwen3:4b`. |
| Stored provider key cannot decrypt | Verify the original `DOITNOW_CREDENTIAL_ENCRYPTION_KEY`. Do not replace it with a new key unless you accept losing access to existing encrypted values. |
| Encrypted backup cannot be restored | Verify the original `DOITNOW_BACKUP_ENCRYPTION_KEY`, backup file integrity, PostgreSQL client tools, and target database. |

For configuration changes, restart the Django process so it reloads the environment.

## Security and privacy model

- PostgreSQL is the only supported database backend.
- Passwords use Argon2 as the preferred password hasher.
- The built-in Django Admin web interface is disabled.
- The application is designed for a single trusted local OS account.
- Bind the application to `127.0.0.1`; do not expose Django's development server to a network.
- Loopback binding is not a security boundary against malware or another local user with sufficient operating-system privileges.
- Protect `.env`, database files, backup files, and encryption keys with filesystem permissions.
- Keep journal entries private; do not send them to remote AI providers without the explicit controls described above.
- Do not log API keys, journal content, or sensitive prompt context.
- Custom error pages are intended to avoid disclosing exception details when `DEBUG=False`.

See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) for the security assumptions and [docs/SPRINTS.md](docs/SPRINTS.md) for the delivery plan.

## Project structure

```text
ai/          AI chat, analyst, provider configuration, credential encryption
config/      Django settings, root URLs, ASGI and WSGI entry points
core/        Dashboard, health endpoint, encrypted backup/restore commands
execution/   Progress tracking, accountability, private journaling
goals/       Annual plans, goals, key results, milestones
reviews/     Periodic reviews and historical metrics
static/      CSS and JavaScript source assets
templates/   Django templates and custom error pages
docs/        Setup, threat model, implementation batches, sprint notes
```

## Engineering principles

- **DO IT NOW** — convert intentions into deliberate execution.
- **SECURITY ALWAYS** — minimize exposure, protect personal data, and keep security controls explicit.
- Prefer deterministic application logic for accountability and deadlines.
- Keep original journal content and revision history recoverable.
- Keep local processing as the default and make remote data disclosure explicit.
- Avoid unnecessary dependencies, frontend frameworks, and distributed services.
