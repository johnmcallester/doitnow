from django.db import IntegrityError, transaction
from django.utils import timezone
from goals.models import AnnualPlan, Goal, Milestone
from .models import AccountabilityEvent, ProgressRecord


@transaction.atomic
def record_progress(*, goal, value, note="", recorded_at=None):
    # Serialize updates per goal so current_value reflects the last committed update.
    locked_goal = Goal.objects.select_for_update().select_related("plan").get(pk=goal.pk)
    if locked_goal.goal_type != Goal.GoalType.QUANTITATIVE:
        raise ValueError("Progress values can only be recorded for quantitative goals.")
    if locked_goal.status not in (Goal.Status.ACTIVE, Goal.Status.PAUSED) or locked_goal.plan.status != AnnualPlan.Status.ACTIVE:
        raise ValueError("Progress cannot be recorded against an inactive or archived goal.")
    record = ProgressRecord.objects.create(goal=locked_goal, value=value, note=note, recorded_at=recorded_at or timezone.now())
    locked_goal.current_value = value
    locked_goal.save(update_fields=["current_value", "updated_at"])
    return record


def detect_accountability_events(*, today=None, stagnation_days=14):
    """Create deterministic, idempotent accountability events."""
    today = today or timezone.localdate()
    created = []
    goals = Goal.objects.filter(status__in=[Goal.Status.ACTIVE, Goal.Status.PAUSED], plan__status=AnnualPlan.Status.ACTIVE).select_related("plan")
    for goal in goals:
        if goal.deadline and goal.deadline < today:
            key = f"goal:{goal.pk}:overdue:{goal.deadline.isoformat()}"
            event = _create_event(key, goal, AccountabilityEvent.Kind.GOAL_OVERDUE,
                f"Deadline missed: {goal.title}", f"The goal deadline was {goal.deadline.isoformat()}. Review the commitment and decide the next corrective action.")
            if event:
                created.append(event)
        if goal.goal_type == Goal.GoalType.QUANTITATIVE:
            last = goal.progress_records.order_by("-recorded_at").first()
            anchor_dt = last.recorded_at if last else goal.created_at
            local_anchor = timezone.localtime(anchor_dt)
            anchor_date = local_anchor.date()
            if (today - anchor_date).days >= stagnation_days:
                key = f"goal:{goal.pk}:stagnation:{local_anchor.isoformat()}"
                event = _create_event(key, goal, AccountabilityEvent.Kind.STAGNATION,
                    f"No recent progress: {goal.title}", f"No quantitative progress has been recorded for at least {stagnation_days} days. Record a truthful update or revise the execution approach.")
                if event:
                    created.append(event)
    milestones = Milestone.objects.filter(is_completed=False, due_date__lt=today, goal__status__in=[Goal.Status.ACTIVE, Goal.Status.PAUSED], goal__plan__status=AnnualPlan.Status.ACTIVE).select_related("goal")
    for milestone in milestones:
        key = f"milestone:{milestone.pk}:overdue:{milestone.due_date.isoformat()}"
        event = _create_event(key, milestone.goal, AccountabilityEvent.Kind.MILESTONE_OVERDUE,
            f"Milestone overdue: {milestone.title}", f"The milestone due date was {milestone.due_date.isoformat()}. Record evidence, complete it, or explicitly re-plan it.")
        if event:
            created.append(event)
    return created


def _create_event(key, goal, kind, title, detail):
    try:
        with transaction.atomic():
            return AccountabilityEvent.objects.create(condition_key=key, goal=goal, kind=kind, title=title, detail=detail)
    except IntegrityError:
        return None


@transaction.atomic
def respond_to_event(event, *, response, resolve=False):
    event.response = response.strip()
    event.status = AccountabilityEvent.Status.RESOLVED if resolve else AccountabilityEvent.Status.ACKNOWLEDGED
    event.acknowledged_at = event.acknowledged_at or timezone.now()
    event.resolved_at = timezone.now() if resolve else None
    event.save(update_fields=["response", "status", "acknowledged_at", "resolved_at"])
    return event
