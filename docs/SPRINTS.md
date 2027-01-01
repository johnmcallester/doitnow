# DO IT NOW — Agile Delivery Plan

## Delivery method

This is a solo-developer, local-first project. A sprint is a bounded increment measured in focused work sessions, not a rigid calendar week. Each sprint must produce a runnable increment, automated acceptance tests, a manual smoke-test checklist, updated documentation, and a reviewable feature-branch commit.

Do not begin the next sprint with failing acceptance tests or unresolved security-critical defects. Reduce scope rather than waive acceptance criteria. Merge to `main` only after review and a green test run.

## Non-negotiable product constraints

- Django, Django templates, vanilla JavaScript/CSS, PostgreSQL 18.7, Chart.js.
- Local-first, single-user application; loopback binding by default.
- Ollama with `qwen3:4b` is the initial local model.
- Exactly six goal categories: Relationship, Health, Spiritual, Professional, Financial, Personal.
- Quantitative and qualitative goals are both first-class.
- Preserve annual-plan history and original journal content. AI must never silently rewrite user-authored material.
- Exactly one AI provider may be enabled at a time. All AI operations use that provider; failures return an error and never trigger automatic fallback or provider switching. Journal analysis, personal assessments, and periodic reviews require explicit approval before remote processing.
- Do not introduce cloud processing, a vector database, microservices, or a heavy frontend framework without demonstrated need.

## Sprint 0 — Engineering foundation

**Objective:** Establish a reproducible and secure development baseline.

**Scope:** Django project structure; environment-based settings; PostgreSQL 18.7 connection and least-privilege role; dependency pinning; base templates and charcoal/gold design tokens; health/landing page; GitHub Actions; setup documentation; safe `.gitignore`.

**Acceptance criteria:**
- A clean checkout can be configured using documented instructions.
- Django connects to PostgreSQL; it does not silently fall back to SQLite.
- Migrations apply to an empty database.
- `manage.py check`, tests, and CI pass.
- App binds to loopback by default.
- No secrets, database dumps, or personal data are tracked.
- Landing page renders with the initial design system.

**Exit evidence:** Green CI, clean-install/migration smoke test, repository secret scan.

## Sprint 1 — Identity and security baseline

**Objective:** Protect the single-user application.

**Scope:** Django authentication; Argon2id password hashing; login/logout; private-view access controls; CSRF/session/cookie configuration; authenticated application shell; local threat model.

**Acceptance criteria:**
- Anonymous users cannot access private pages or data endpoints.
- Valid login succeeds; invalid login fails.
- Logout invalidates the session.
- State-changing requests reject missing/invalid CSRF tokens.
- Passwords use Argon2id.
- Session and cookie behaviour is tested.
- Deployment/security checks pass for the local deployment profile.
- Threat model explains that localhost does not isolate data from other local users or malware.

**Exit evidence:** Authentication/access-control tests and manual login/logout checks pass.

## Sprint 2 — Annual plans and goal management

**Objective:** Make annual planning usable.

**Scope:** Annual plans; six fixed categories; quantitative/qualitative goal types; priority, purpose, deadline and success criteria; quantitative key results; qualitative milestones/evidence; initial dashboard.

**Acceptance criteria:**
- User can create, view, update, and archive annual plans.
- Goals belong to a plan and exactly one valid category.
- Quantitative goals validate baseline, target, current value, and unit.
- Qualitative goals support milestones and written evidence without requiring numeric metrics.
- Progress is derived from persisted records.
- Archived plans remain readable.
- Model, validation, view, and authorization tests pass.

**Exit evidence:** PostgreSQL CRUD/validation tests and a manual workflow creating both goal types pass.

## Sprint 3 — Execution and accountability

**Objective:** Turn goals into measurable execution.

**Scope:** Timestamped progress history; milestone completion; deterministic deadline/stagnation detection; accountability events with acknowledgement, response, and resolution; dashboard indicators.

**Acceptance criteria:**
- Progress updates append history rather than overwrite it.
- Deadline and stagnation detection are deterministic, not LLM-dependent.
- Boundary conditions and time zones are tested.
- Duplicate events for the same condition/window are prevented.
- Users can acknowledge and resolve events with a recorded response.
- Dashboard state matches persisted records.

**Exit evidence:** Rule-engine unit tests, integration tests, and manual overdue/stagnation scenarios pass.

## Sprint 4 — Journaling and reflection

**Objective:** Make private reflection a first-class workflow.

**Scope:** Daily and event-/emotion-triggered entries; trigger, emotion, response, consequences, optional goal links; date browsing/search; explicit edits with revision history; AI privacy controls.

**Acceptance criteria:**
- User can create, read, search, and explicitly edit entries.
- Original content remains recoverable after edits.
- Journal data is protected by authentication/authorization.
- Journal context is excluded from general AI chat by default.
- AI inclusion is granular and opt-in.
- No journal content is sent to a remote provider without explicit approval.
- Logs never contain journal content.

**Exit evidence:** Journal workflow, privacy-default, access-control, and revision-preservation tests pass.

## Sprint 5 — Reviews and analytics

**Objective:** Provide reliable periodic reflection.

**Scope:** Weekly/monthly/quarterly/annual reviews; achievements, challenges, lessons, assessment and next actions; deterministic summaries; Chart.js visualizations; historical comparisons.

**Acceptance criteria:**
- Review-period boundaries are unambiguous.
- Calculations match known test fixtures.
- Charts use the same source data as summaries.
- Empty and partial periods render safely.
- New annual plans do not mutate historical plans/reviews.

**Exit evidence:** Period calculation tests and chart-data reconciliation pass.

## Sprint 6 — Local AI analyst and chat

**Objective:** Introduce AI while retaining local processing as the default.

**Scope:** Ollama adapter for `qwen3:4b`; provider-independent LLM service; AI Analyst; multiple chat histories, titles, timestamps and streaming where supported; controlled PostgreSQL-backed context retrieval; failure handling.

**Acceptance criteria:**
- Requests use the configured local Ollama endpoint/model.
- Provider access is isolated behind an adapter.
- Conversations/messages persist and can be reopened.
- Context is restricted by operation and privacy permissions.
- AI cannot mutate goals or journal entries without a separate explicit user action.
- Timeouts/provider failures preserve the user's request and chat integrity.
- Mocked provider tests and a documented local Ollama smoke test pass.

**Exit evidence:** Service/failure-path tests and local model smoke test pass.

## Sprint 7 — Provider settings, single-enabled-provider routing, release hardening

**Objective:** Add optional compatible providers without weakening privacy.

**Scope:** Provider settings (type, Base URL, optional API key, model); single-provider enable/disable control; encrypted API-key storage; capability and connection tests; single-enabled-provider routing; remote/local labels; SSRF-aware URL validation; encrypted backup/restore; final security review.

**Acceptance criteria:**
- API keys are encrypted at rest and never exposed to browser clients, logs, or Git.
- Keys can be replaced or removed.
- Unsafe URL schemes and disallowed destinations are rejected.
- Provider capability differences are handled explicitly.
- All AI operations use the single enabled provider. A provider failure returns an error; no fallback or automatic provider switching is performed.
- Journal analysis, personal assessments, and periodic reviews require explicit approval before remote processing.
- Enabling a provider automatically disables every other provider. Disabling the active provider leaves the application with no active model until another provider is enabled.
- Audit records contain provider selection metadata, not sensitive prompt content.
- Backup restore succeeds on a clean database.
- Security, regression, and CI suites pass.

**Exit evidence:** Provider-policy test matrix, backup/restore drill, and release checklist pass.

## Sprint operating cadence

**Planning:** Confirm objective, acceptance criteria, dependencies, risks, and small issues.

**Execution:** One primary feature at a time; branch as `feature/<capability>`; commit coherent changes; run targeted tests continuously; run the full suite before sprint completion.

**Review:** Demonstrate a real local workflow and inspect acceptance evidence.

**Retrospective:** Record what worked, friction, defects/assumptions discovered, and one process improvement.

## Definition of Done

An item is complete only when acceptance criteria pass; relevant automated tests exist and pass; user-visible behaviour is smoke-tested; authorization, validation, and failure cases are considered; documentation is current; no secrets or personal data are committed; and the change is committed on a reviewable feature branch.

## Execution order

Sprint 0 Foundation → Sprint 1 Identity/security → Sprint 2 Plans/goals → Sprint 3 Execution/accountability → Sprint 4 Journaling → Sprint 5 Reviews/analytics → Sprint 6 Local AI → Sprint 7 Provider settings/hardening.

Change this order only when a dependency or test result justifies it. Privacy and security requirements are never optional scope.
