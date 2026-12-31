from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("ai", "0002_provider_configuration")]
    operations = [migrations.AddField(model_name="provider", name="supports_streaming", field=models.BooleanField(default=True))]
