from django.conf import settings
from django.db import models

class Review(models.Model):
    class Period(models.TextChoices):
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        QUARTERLY = "quarterly", "Quarterly"
        ANNUAL = "annual", "Annual"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    period = models.CharField(max_length=12, choices=Period.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    snapshot = models.JSONField(default=dict)
    reflection = models.TextField(blank=True)
    commitments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-end_date", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["owner", "period", "start_date", "end_date"], name="unique_review_window_per_owner")]

    def __str__(self):
        return f"{self.get_period_display()} review: {self.start_date} – {self.end_date}"
