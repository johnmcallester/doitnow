from django.conf import settings
from django.db import models
from django.utils import timezone
from goals.models import Goal


class ProgressRecord(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.PROTECT, related_name="progress_records")
    value = models.DecimalField(max_digits=14, decimal_places=2)
    note = models.TextField(blank=True)
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_at", "-id"]


class AccountabilityEvent(models.Model):
    class Kind(models.TextChoices):
        GOAL_OVERDUE = "goal_overdue", "Goal deadline missed"
        MILESTONE_OVERDUE = "milestone_overdue", "Milestone deadline missed"
        STAGNATION = "stagnation", "Progress stagnation"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        RESOLVED = "resolved", "Resolved"

    goal = models.ForeignKey(Goal, on_delete=models.PROTECT, related_name="accountability_events")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    condition_key = models.CharField(max_length=160, unique=True)
    title = models.CharField(max_length=180)
    detail = models.TextField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    response = models.TextField(blank=True)
    detected_at = models.DateTimeField(default=timezone.now)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-detected_at"]


class JournalEntry(models.Model):
    class EntryType(models.TextChoices):
        DAILY = "daily", "Daily reflection"
        EVENT = "event", "Event-triggered reflection"

    entry_date = models.DateField(default=timezone.localdate, db_index=True)
    entry_type = models.CharField(max_length=8, choices=EntryType.choices, default=EntryType.DAILY)
    title = models.CharField(max_length=180, blank=True)
    content = models.TextField()
    trigger = models.TextField(blank=True)
    emotion = models.CharField(max_length=120, blank=True)
    response = models.TextField(blank=True)
    consequences = models.TextField(blank=True)
    goals = models.ManyToManyField(Goal, blank=True, related_name="journal_entries")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-entry_date", "-updated_at"]


class JournalRevision(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="revisions")
    title = models.CharField(max_length=180, blank=True)
    content = models.TextField()
    trigger = models.TextField(blank=True)
    emotion = models.CharField(max_length=120, blank=True)
    response = models.TextField(blank=True)
    consequences = models.TextField(blank=True)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at", "-id"]
