from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("ai", "0003_provider_streaming_capability")]
    operations = [migrations.AddField(model_name="aiconfiguration", name="allow_journal_context_local", field=models.BooleanField(default=False))]
