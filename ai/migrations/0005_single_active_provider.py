from django.db import migrations, models
from django.db.models import Q


def select_one_enabled_provider(apps, schema_editor):
    Provider = apps.get_model("ai", "Provider")
    AIConfiguration = apps.get_model("ai", "AIConfiguration")
    database = schema_editor.connection.alias

    configuration = AIConfiguration.objects.using(database).filter(pk=1).first()
    selected_id = configuration.primary_provider_id if configuration else None

    if not selected_id:
        selected = Provider.objects.using(database).filter(is_enabled=True).order_by("pk").first()
        if selected is None:
            selected = Provider.objects.using(database).order_by("pk").first()
        selected_id = selected.pk if selected else None

    Provider.objects.using(database).all().update(is_enabled=False)
    if selected_id:
        Provider.objects.using(database).filter(pk=selected_id).update(is_enabled=True)


class Migration(migrations.Migration):
    dependencies = [("ai", "0004_journal_context_privacy")]

    operations = [
        migrations.RunPython(select_one_enabled_provider, migrations.RunPython.noop),
        migrations.RemoveField(model_name="aiconfiguration", name="primary_provider"),
        migrations.RemoveField(model_name="aiconfiguration", name="fallback_provider"),
        migrations.RemoveField(model_name="aiconfiguration", name="cloud_fallback_enabled"),
        migrations.AlterField(
            model_name="provider",
            name="is_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name="provider",
            constraint=models.UniqueConstraint(
                fields=("is_enabled",),
                condition=Q(is_enabled=True),
                name="one_enabled_ai_provider",
            ),
        ),
    ]
