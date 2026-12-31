from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.utils import timezone


class AnnualPlan(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ARCHIVED = "archived", "Archived"

    year = models.PositiveSmallIntegerField(unique=True, validators=[MinValueValidator(2000), MaxValueValidator(2200)])
    title = models.CharField(max_length=120)
    theme = models.CharField(max_length=240, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-year"]

    def __str__(self):
        return self.title


class Goal(models.Model):
    class Category(models.TextChoices):
        RELATIONSHIP = "relationship", "Relationship"
        HEALTH = "health", "Health"
        SPIRITUAL = "spiritual", "Spiritual"
        PROFESSIONAL = "professional", "Professional"
        FINANCIAL = "financial", "Financial"
        PERSONAL = "personal", "Personal"

    class GoalType(models.TextChoices):
        QUANTITATIVE = "quantitative", "Quantitative"
        QUALITATIVE = "qualitative", "Qualitative"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        ARCHIVED = "archived", "Archived"

    plan = models.ForeignKey(AnnualPlan, on_delete=models.PROTECT, related_name="goals")
    category = models.CharField(max_length=20, choices=Category.choices)
    goal_type = models.CharField(max_length=16, choices=GoalType.choices)
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    purpose = models.TextField(blank=True)
    success_criteria = models.TextField(blank=True)
    priority = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    baseline = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    target = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    current_value = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    unit = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["priority", "deadline", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        with transaction.atomic():
            update_fields = kwargs.get("update_fields")
            track_status = update_fields is None or "status" in update_fields
            previous_status = None
            if track_status and self.pk:
                previous_status = Goal.objects.filter(pk=self.pk).values_list("status", flat=True).first()
            super().save(*args, **kwargs)
            if track_status and previous_status != self.status:
                GoalStatusHistory.objects.create(
                    goal=self,
                    from_status=previous_status or "",
                    to_status=self.status,
                    changed_at=timezone.now() if previous_status else self.created_at,
                )

    @property
    def progress_percent(self):
        if self.goal_type == self.GoalType.QUANTITATIVE:
            key_results = list(self.key_results.all())
            if key_results:
                total_weight = sum(item.weight for item in key_results)
                weighted = sum(Decimal(item.progress_percent) * item.weight for item in key_results)
                return int(weighted / total_weight) if total_weight else 0
            if self.baseline is None or self.target is None or self.current_value is None or self.target == self.baseline:
                return 0
            if self.target > self.baseline:
                ratio = (self.current_value - self.baseline) / (self.target - self.baseline)
            else:
                ratio = (self.baseline - self.current_value) / (self.baseline - self.target)
            return int(max(Decimal("0"), min(Decimal("100"), ratio * 100)))
        milestones = list(self.milestones.all())
        if not milestones:
            return 0
        return int(sum(1 for item in milestones if item.is_completed) * 100 / len(milestones))


class KeyResult(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="key_results")
    title = models.CharField(max_length=180)
    baseline = models.DecimalField(max_digits=14, decimal_places=2)
    target = models.DecimalField(max_digits=14, decimal_places=2)
    current_value = models.DecimalField(max_digits=14, decimal_places=2)
    unit = models.CharField(max_length=40)
    weight = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(100)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    @property
    def progress_percent(self):
        if self.target == self.baseline:
            return 0
        if self.target > self.baseline:
            ratio = (self.current_value - self.baseline) / (self.target - self.baseline)
        else:
            ratio = (self.baseline - self.current_value) / (self.baseline - self.target)
        return int(max(Decimal("0"), min(Decimal("100"), ratio * 100)))


class Milestone(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    evidence = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_completed", "due_date", "id"]

    def save(self, *args, **kwargs):
        if self.is_completed and self.completed_at is None:
            self.completed_at = timezone.now()
        elif not self.is_completed:
            self.completed_at = None
        super().save(*args, **kwargs)


class GoalStatusHistory(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=12, blank=True)
    to_status = models.CharField(max_length=12)
    changed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["changed_at", "id"]

    def __str__(self):
        return f"{self.goal.title}: {self.from_status or 'created'} → {self.to_status}"
