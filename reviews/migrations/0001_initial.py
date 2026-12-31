import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name="Review", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("period", models.CharField(choices=[("weekly", "Weekly"), ("monthly", "Monthly"), ("quarterly", "Quarterly"), ("annual", "Annual")], max_length=12)), ("start_date", models.DateField()), ("end_date", models.DateField()), ("snapshot", models.JSONField(default=dict)), ("reflection", models.TextField(blank=True)), ("commitments", models.TextField(blank=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)), ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reviews", to=settings.AUTH_USER_MODEL))], options={"ordering": ["-end_date", "-created_at"], "constraints": [models.UniqueConstraint(fields=("owner", "period", "start_date", "end_date"), name="unique_review_window_per_owner")]} )]
