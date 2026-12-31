from goals.models import Goal
from execution.models import AccountabilityEvent
from .providers import stream_chat

SYSTEM_PROMPT = ("You are the DO IT NOW execution analyst. Be direct, precise, and evidence-led. "
    "Distinguish recorded facts from hypotheses. Do not invent progress or claim to have changed application data. "
    "You may recommend actions, but users must make changes through the application.")


def analyst_context():
    goals = Goal.objects.select_related("plan").exclude(status=Goal.Status.ARCHIVED).order_by("priority", "deadline")[:80]
    lines = ["CURRENT GOAL AND EXECUTION CONTEXT (journal entries are deliberately excluded):"]
    for goal in goals:
        lines.append(f"- [{goal.plan.year}/{goal.category}/{goal.status}] {goal.title}; type={goal.goal_type}; progress={goal.progress_percent}%; deadline={goal.deadline or 'none'}; current={goal.current_value}; target={goal.target}.")
        for record in goal.progress_records.order_by("-recorded_at")[:3]:
            lines.append(f"  Progress update {record.recorded_at.isoformat()}: {record.value}; note={record.note[:240]}")
    open_events = AccountabilityEvent.objects.exclude(status=AccountabilityEvent.Status.RESOLVED).select_related("goal")[:30]
    for event in open_events:
        lines.append(f"- ACCOUNTABILITY [{event.get_kind_display()}] {event.goal.title}: {event.detail}")
    return "\n".join(lines)
