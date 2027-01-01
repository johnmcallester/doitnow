from goals.models import Goal
from execution.models import AccountabilityEvent, JournalEntry
from .providers import ensure_ai_configuration, stream_chat

SYSTEM_PROMPT = ("You are the DO IT NOW execution analyst. Be direct, precise, and evidence-led. "
    "Distinguish recorded facts from hypotheses. Do not invent progress or claim to have changed application data. "
    "You may recommend actions, but users must make changes through the application.")


def analyst_context(*, include_journal=False):
    configuration = ensure_ai_configuration()
    if include_journal and not configuration.allow_journal_context_local:
        raise PermissionError("Journal context is disabled in AI Settings. Enable the local journal permission first.")
    goals = Goal.objects.select_related("plan").exclude(status=Goal.Status.ARCHIVED).order_by("priority", "deadline")[:80]
    lines = ["CURRENT GOAL AND EXECUTION CONTEXT:"]
    for goal in goals:
        lines.append(f"- [{goal.plan.year}/{goal.category}/{goal.status}] {goal.title}; type={goal.goal_type}; progress={goal.progress_percent}%; deadline={goal.deadline or 'none'}; current={goal.current_value}; target={goal.target}.")
        for record in goal.progress_records.order_by("-recorded_at")[:3]:
            lines.append(f"  Progress update {record.recorded_at.isoformat()}: {record.value}; note={record.note[:240]}")
    open_events = AccountabilityEvent.objects.exclude(status=AccountabilityEvent.Status.RESOLVED).select_related("goal")[:30]
    for event in open_events:
        lines.append(f"- ACCOUNTABILITY [{event.get_kind_display()}] {event.goal.title}: {event.detail}")
    if include_journal:
        lines.append("USER-APPROVED JOURNAL CONTEXT — up to 10 most recent entries:")
        entries = JournalEntry.objects.order_by("-entry_date", "-updated_at")[:10]
        for entry in entries:
            lines.append(f"- [{entry.entry_date}] {entry.title or 'Reflection'}: {entry.content[:1200]}")
            if entry.emotion:
                lines.append(f"  Emotion: {entry.emotion[:160]}")
            if entry.trigger:
                lines.append(f"  Trigger: {entry.trigger[:300]}")
            if entry.response:
                lines.append(f"  Response: {entry.response[:300]}")
            if entry.consequences:
                lines.append(f"  Consequences: {entry.consequences[:300]}")
    else:
        lines.append("Journal entries are excluded from this request.")
    return "\n".join(lines)
