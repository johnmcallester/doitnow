import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("ai", "0001_initial")]
    operations = [
        migrations.CreateModel(name="Provider", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("name", models.CharField(max_length=100, unique=True)), ("provider_type", models.CharField(choices=[("ollama", "Local Ollama"), ("openai_compatible", "OpenAI-compatible")], max_length=24)), ("base_url", models.URLField(max_length=500)), ("model", models.CharField(max_length=160)), ("encrypted_api_key", models.TextField(blank=True)), ("is_enabled", models.BooleanField(default=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True))], options={"ordering": ["name"]}),
        migrations.CreateModel(name="AIConfiguration", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("cloud_fallback_enabled", models.BooleanField(default=False)), ("updated_at", models.DateTimeField(auto_now=True)), ("fallback_provider", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="fallback_for", to="ai.provider")), ("primary_provider", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="primary_for", to="ai.provider"))], options={"verbose_name": "AI configuration", "verbose_name_plural": "AI configuration"}),
    ]
