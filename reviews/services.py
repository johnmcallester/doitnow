from datetime import date, timedelta
from django.db.models import Count
from django.utils import timezone
from goals.models import Goal, GoalStatusHistory
from execution.models import AccountabilityEvent, JournalEntry, ProgressRecord
from .models import Review


def period_window(period, reference=None):
    reference = reference or timezone.localdate()
    if period == Review.Period.WEEKLY:
        start = reference - timedelta(days=reference.weekday())
        return start, start + timedelta(days=6)
    if period == Review.Period.MONTHLY:
        start = reference.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        return start, next_month - timedelta(days=1)
    if period == Review.Period.QUARTERLY:
        month = ((reference.month - 1) // 3) * 3 + 1
        start = date(reference.year, month, 1)
        next_q_month = month + 3
        end = date(reference.year + (next_q_month > 12), ((next_q_month - 1) % 12) + 1, 1) - timedelta(days=1)
        return start, end
    if period == Review.Period.ANNUAL:
        return date(reference.year, 1, 1), date(reference.year, 12, 31)
    raise ValueError("Unsupported review period.")


def build_snapshot(*, start, end):
    # Include only goals that existed by the review period's final date.
    goals = list(Goal.objects.filter(
        plan__year__gte=start.year, plan__year__lte=end.year,
        created_at__date__lte=end,
    ).select_related("plan"))
    goal_ids = [goal.pk for goal in goals]
    status_by_goal = {}
    history = GoalStatusHistory.objects.filter(
        goal_id__in=goal_ids, changed_at__date__lte=end,
    ).order_by("goal_id", "-changed_at", "-id")
    for event in history:
        status_by_goal.setdefault(event.goal_id, event.to_status)
    status_counts = {}
    for goal in goals:
        status = status_by_goal.get(goal.pk, Goal.Status.ACTIVE)
        status_counts[status] = status_counts.get(status, 0) + 1
    total = len(goals)
    completed = status_counts.get(Goal.Status.COMPLETED, 0)
    active = status_counts.get(Goal.Status.ACTIVE, 0)
    progress = ProgressRecord.objects.filter(goal_id__in=goal_ids, recorded_at__date__gte=start, recorded_at__date__lte=end)
    events = AccountabilityEvent.objects.filter(goal_id__in=goal_ids, detected_at__date__gte=start, detected_at__date__lte=end)
    journal_count = JournalEntry.objects.filter(entry_date__gte=start, entry_date__lte=end).count()
    category_totals = {}
    for goal in goals:
        category_totals[goal.category] = category_totals.get(goal.category, 0) + 1
    category_counts = [{"category": key, "total": value} for key, value in sorted(category_totals.items())]
    return {
        "start": start.isoformat(), "end": end.isoformat(),
        "goal_count": total, "active_goals": active, "completed_goals": completed,
        "completion_rate": round((completed / total) * 100, 1) if total else 0,
        "progress_updates": progress.count(), "accountability_events": events.count(),
        "journal_entries": journal_count,
        "category_counts": category_counts,
        "goal_status": [{"status": key, "count": value} for key, value in sorted(status_counts.items())],
    }


def create_review(*, owner, period, reference=None):
    start, end = period_window(period, reference)
    snapshot = build_snapshot(start=start, end=end)
    review, created = Review.objects.get_or_create(
        owner=owner, period=period, start_date=start, end_date=end,
        defaults={"snapshot": snapshot},
    )
    if not created:
        # Preserve the user's reflection and commitments; refresh only the deterministic snapshot.
        review.snapshot = snapshot
        review.save(update_fields=["snapshot", "updated_at"])
    return review, created
