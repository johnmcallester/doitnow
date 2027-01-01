import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


def backfill_status_history(apps, schema_editor):
    Goal = apps.get_model("goals", "Goal")
    GoalStatusHistory = apps.get_model("goals", "GoalStatusHistory")
    for goal in Goal.objects.all().iterator():
        GoalStatusHistory.objects.create(goal_id=goal.pk, from_status="", to_status="active", changed_at=goal.created_at)
        if goal.status != "active":
            GoalStatusHistory.objects.create(goal_id=goal.pk, from_status="active", to_status=goal.status, changed_at=goal.updated_at)

class Migration(migrations.Migration):
    dependencies = [("goals", "0001_initial")]
    operations = [
        migrations.CreateModel(name="GoalStatusHistory", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("from_status", models.CharField(blank=True, max_length=12)), ("to_status", models.CharField(max_length=12)), ("changed_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)), ("goal", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="status_history", to="goals.goal"))], options={"ordering": ["changed_at", "id"]}),
        migrations.RunPython(backfill_status_history, migrations.RunPython.noop),
    ]
