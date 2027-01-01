# DO IT NOW — Implementation batches

Related sprints are grouped into coherent implementation batches to reduce setup and review overhead. Each sprint's acceptance criteria remain independently testable; batching does not waive them.

| Batch | Included sprints | Outcome |
|---|---|---|
| A | Sprint 0 | Reproducible Django/PostgreSQL foundation |
| B | Sprints 1 + 2 | Secure single-user identity, annual plans, goal management |
| C | Sprints 3 + 4 | Execution/accountability and private journaling |
| D | Sprints 5 + 6 | Reviews/analytics and local AI analyst/chat |
| E | Sprint 7 | Configurable providers, single active model, release hardening |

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


## Batch C acceptance gate

- Quantitative progress submissions append timestamped records and update the current metric transactionally; prior records remain intact.
- Progress entry is unavailable for qualitative, paused, completed, or archived goals.
- Deterministic accountability detection covers overdue goal deadlines, overdue milestones, and quantitative stagnation; repeated scans do not create duplicate events for the same condition.
- Accountability responses are persisted, acknowledged, and can be resolved.
- Journal entries support daily and event-triggered types, trigger, emotion, response, consequences, and optional goal links.
- Journal search covers title, body, trigger, and emotion. Application routes require authentication.
- Editing an entry snapshots prior text fields before the update; revision pages are read-only.
- Journal content is not included in logs or general AI context. AI integration is not implemented in this batch.
- CI and local PostgreSQL migration/workflow smoke tests must pass before merge.


## Batch D acceptance gate — Sprints 5 + 6

### Sprint 5 — Reviews and analytics
- Weekly periods are Monday–Sunday; monthly, quarterly, and annual windows use calendar boundaries.
- Snapshots derive from PostgreSQL goal, progress, accountability, and journal-count records; journal text is not included.
- Completion rates and counts are deterministic and handle empty periods.
- Review records are owner-scoped. Refreshing metrics does not overwrite written reflections or commitments.
- Historical reviews remain available and do not mutate annual plan/goal history.
- Historical review windows can be generated from a selected reference date; future dates are rejected.
- Every review compares deterministic metrics with the immediately preceding calendar period, even if that prior review was not saved.
- Goal status transitions are stored as append-only history and snapshots calculate status as of the review period end. Existing goals receive a best-effort backfill from their current status and last update timestamp; transitions after this migration are recorded exactly.
- Charts render from aggregate category counts only; the current Chart.js bundle is loaded from a pinned public CDN URL.

### Sprint 6 — Local AI analyst and chat
- Ollama OpenAI-compatible chat-completions adapter defaults to `http://127.0.0.1:11434/v1` and `qwen3:4b`; both are environment-configurable.
- The initial adapter rejects non-loopback endpoints. Provider configuration and cloud fallback are intentionally deferred to Sprint 7.
- Conversations and messages persist in PostgreSQL and are owner-scoped; assistant responses stream to the browser.
- General chat receives only its system prompt and its own conversation history. It does not receive goals, progress records, or journal entries.
- AI Analyst receives a bounded goal/progress/accountability summary by default. Journal context requires a separate Settings permission and per-request selection; remote processing requires separate per-request approval (Sprint 7).
- AI cannot mutate goals, progress, accountability records, or journal entries.
- Failed model requests preserve the user's message for retry; logs do not include prompt or response bodies.
- Automated tests cover review period boundaries, snapshot calculations, reflection preservation, ownership, journal-context exclusion, and chat streaming.
- Local Ollama smoke testing is required; CI mocks the model stream and does not require a running model.


## Batch E acceptance gate — Sprint 7

- Multiple provider configurations store provider name/type, base URL, model, enabled state, and declared streaming capability.
- API keys are encrypted with Fernet using a dedicated key supplied outside PostgreSQL; the UI never returns plaintext keys. Replacement and explicit removal are supported.
- Journal context is disabled by default, can be enabled for local AI Analyst use in Settings, and must be selected for each analysis. Remote processing requires a separate per-request approval.
- The initial local Ollama provider is created automatically and restricted to loopback HTTP.
- OpenAI-compatible remote endpoints require HTTPS, reject embedded credentials/query/fragment, resolve only to public IP addresses, and cannot redirect requests to another host.
- Provider connection tests query model availability; unsupported streaming capability is surfaced rather than assumed.
- At most one provider can be enabled. Enabling a provider disables the previously enabled provider; disabling the active provider leaves no provider enabled. The database enforces this invariant and the toggle uses authenticated POST requests.
- Every AI operation uses the single enabled provider. Provider failure returns a clear error; no automatic fallback or provider switching occurs.
- Journal analysis, personal assessments, and periodic reviews require explicit approval before sending context to a remote enabled provider. Journal content is never included in general chat or goal analysis.
- Provider changes/fallback events are logged as metadata only; prompts, responses, and API keys are excluded from logs.
- Tests cover credential encryption, endpoint policy, ownership, single-enabled-provider enforcement, no-fallback failure handling, and explicit approval requirements.
- Encrypted backup/restore commands and automated tests are implemented; a real backup/restore smoke test and final release security review remain local operational acceptance steps before release.
