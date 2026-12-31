# DO IT NOW — Local application threat model

## Scope and assumptions

This threat model covers the single-user Django application running on the developer's Fedora workstation, with PostgreSQL on the same machine. The development server binds to `127.0.0.1:8000`. It does not claim to protect data from a compromised operating system or a local attacker with sufficient filesystem/database privileges.

## Assets

- Annual plans, goals, progress measures, milestones, and later journal entries.
- Authentication credentials and Django session identifiers.
- PostgreSQL database contents and credentials.
- Django `SECRET_KEY`, environment configuration, and future provider API keys.
- Backups and exported data.

## Trust boundaries

1. Browser ↔ Django HTTP endpoint on loopback.
2. Django process ↔ PostgreSQL TCP listener on loopback.
3. Application process ↔ local filesystem (`.env`, source, backups).
4. Future Django process ↔ Ollama or explicitly configured LLM providers.

## Threats and controls

| Threat | Potential impact | Current controls / required practice |
|---|---|---|
| Remote network client reaches the development server | Unauthorized access or exploitation | Bind to loopback; do not use `0.0.0.0`; do not expose the development server to LAN/WAN |
| Unauthenticated browser access | Disclosure or mutation of personal data | Login required for application pages; no public registration; POST logout |
| CSRF against an authenticated session | Unauthorized state-changing requests | Django CSRF middleware and tokens on forms; state changes use POST |
| Password guessing or credential reuse | Account takeover | Argon2id password hashing; 12-character minimum in password-setting flows; use a unique password |
| Session theft or persistence on a shared browser | Account takeover | HttpOnly and SameSite=Lax session cookie; browser-session expiry; 12-hour server-side age |
| SQL injection / malformed input | Data disclosure or corruption | Django ORM and form validation; do not build SQL from untrusted strings |
| Local malware or another local OS account | Read/modify database, source, secrets, or backups | Restrict OS account and file permissions; keep `.env` mode 0600; use a least-privilege PostgreSQL role |
| Accidental secret or personal-data commit | Credential compromise or privacy breach | `.gitignore`; placeholders only in `.env.example`; inspect staged files before commit |
| Loss or corruption of local storage | Loss of annual-plan and journal history | Backups are planned for release hardening; protect and encrypt backups when implemented |

## Residual risks

- A user with root access, access to the logged-in OS account, or malware running as that user can read application files, inspect process memory, access the database, or capture browser sessions.
- Localhost is a network exposure control, not a complete security boundary.
- The Django development server is not a production server and should not be exposed to a network.
- Login throttling, encrypted backups, and remote-provider SSRF controls are not part of this batch; they must be addressed before broader exposure or provider integration.

## Operational rules

- Keep the workstation account protected and disk encryption enabled where available.
- Keep `.env` readable only by the application owner.
- Use a dedicated PostgreSQL role; never run Django as the PostgreSQL superuser.
- Do not store sensitive journal entries until the journaling sprint and its privacy tests are complete.
- Do not send personal context to a remote model without explicit approval under the selective fallback policy.
