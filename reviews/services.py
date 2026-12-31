from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Count, Q
from goals.models import AnnualPlan, Goal
from execution.models import AccountabilityEvent, JournalEntry, ProgressRecord
from .models import Review


def period_window(period, reference=None):
    reference = reference or date.today()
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
    goals = Goal.objects.filter(plan__year__gte=start.year, plan__year__lte=end.year).select_related("plan")
    goal_ids = list(goals.values_list("id", flat=True))
    total = goals.count()
    completed = goals.filter(status=Goal.Status.COMPLETED).count()
    active = goals.filter(status=Goal.Status.ACTIVE).count()
    progress = ProgressRecord.objects.filter(goal_id__in=goal_ids, recorded_at__date__gte=start, recorded_at__date__lte=end)
    events = AccountabilityEvent.objects.filter(goal_id__in=goal_ids, detected_at__date__gte=start, detected_at__date__lte=end)
    journal_count = JournalEntry.objects.filter(entry_date__gte=start, entry_date__lte=end).count()
    category_counts = list(goals.values("category").annotate(total=Count("id")).order_by("category"))
    return {
        "start": start.isoformat(), "end": end.isoformat(),
        "goal_count": total, "active_goals": active, "completed_goals": completed,
        "completion_rate": round((completed / total) * 100, 1) if total else 0,
        "progress_updates": progress.count(), "accountability_events": events.count(),
        "journal_entries": journal_count,
        "category_counts": category_counts,
        "goal_status": [{"status": row["status"], "count": row["count"]} for row in goals.values("status").annotate(count=Count("id")).order_by("status")],
    }


def create_review(*, owner, period, reference=None):
    start, end = period_window(period, reference)
    snapshot = build_snapshot(start=start, end=end)
    review, created = Review.objects.update_or_create(
        owner=owner, period=period, start_date=start, end_date=end,
        defaults={"snapshot": snapshot} if not Review.objects.filter(owner=owner, period=period, start_date=start, end_date=end).exists() else {},
    )
    if not created:
        # Preserve the user's reflection and commitments; refresh only the deterministic snapshot.
        review.snapshot = snapshot
        review.save(update_fields=["snapshot", "updated_at"])
    return review, created
