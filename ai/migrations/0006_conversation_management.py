from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("ai", "0005_single_active_provider")]

    operations = [
        migrations.AddField(
            model_name="conversation",
            name="is_pinned",
            field=models.BooleanField(default=False),
        ),
    ]
