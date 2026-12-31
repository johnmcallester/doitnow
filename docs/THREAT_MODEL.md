# DO IT NOW — Local application threat model

## Scope and assumptions

This threat model covers the single-user Django application running on the developer's Fedora workstation, with PostgreSQL on the same machine. The development server binds to `127.0.0.1:8000`. It does not claim to protect data from a compromised operating system or a local attacker with sufficient filesystem/database privileges.

## Assets

- Annual plans, goals, progress measures, milestones, journal entries, and written reviews.
- Authentication credentials and Django session identifiers.
- PostgreSQL database contents and credentials.
- Django `SECRET_KEY`, environment configuration, provider API keys, and encryption keys.
- Encrypted database backups and exported data.
- LLM prompts, responses, and the selected provider's processing context.

## Trust boundaries

1. Browser ↔ Django HTTP endpoint on loopback.
2. Django process ↔ PostgreSQL TCP listener on loopback.
3. Django process ↔ local Ollama endpoint.
4. Django process ↔ explicitly configured OpenAI-compatible remote provider.
5. Application process ↔ local filesystem (`.env`, source, encrypted backups).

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
| Provider API key exposed in database or browser | Unauthorized use of a paid provider account | Fernet encryption at rest with a dedicated key outside PostgreSQL; password-style write-only form; never log or return plaintext keys |
| Malicious or misconfigured provider URL (SSRF) | Requests to local services or private network resources | Ollama restricted to loopback; remote providers require HTTPS and public DNS/IP addresses; redirects and ambient proxies disabled; validate before requests |
| Remote fallback receives restricted personal context | Privacy breach or unintended third-party processing | Cloud fallback disabled by default; general chat/goal analysis only auto-fallback when explicitly enabled; journal analysis, personal assessments, and periodic reviews require explicit approval before any remote primary or fallback processing; journal excluded from general chat and AI Analyst by default, with a separate local permission and per-request selection |
| Provider failure mid-stream | Duplicate or mixed responses | Fallback is attempted only before any response token is emitted; after partial output, preserve the request and require retry |
| Loss or corruption of local storage | Loss of annual-plan and journal history | `backup_db` creates Fernet-encrypted PostgreSQL custom-format backups; store the separate backup key securely and test restores |
| Loss or compromise of encryption keys | Provider credentials or backups become unrecoverable/exposed | Keep credential and backup keys separate from the database; keep protected offline copies; key rotation requires re-entering provider keys and recreating backups |

## Residual risks

- A user with root access, access to the logged-in OS account, or malware running as that user can read application files, inspect process memory, access the database, or capture browser sessions.
- Localhost is a network exposure control, not a complete security boundary.
- DNS validation reduces SSRF exposure but cannot eliminate all DNS rebinding or compromised-provider risks; configure only trusted endpoints.
- Remote providers receive the prompts and context explicitly sent to them. Review their retention and data-processing terms before enabling cloud fallback.
- Chart.js is currently loaded from a public CDN for review charts; the chart receives aggregate category counts, not journal text. A fully offline deployment should vendor this static library locally.
- The Django development server is not a production server and should not be exposed to a network.
- Login throttling, a production-grade service runner, and a formal key-rotation workflow remain outside the current sprint scope.

## Operational rules

- Keep the workstation account protected and disk encryption enabled where available.
- Keep `.env` readable only by the application owner.
- Use a dedicated PostgreSQL role; never run Django as the PostgreSQL superuser.
- Never commit journal entries, review reflections, provider keys, encryption keys, or backups.
- Run and periodically test encrypted backups; a backup that has never been restored is not a verified backup.
- Do not send journal or other restricted personal context to a remote model without explicit approval under the selective fallback policy.
