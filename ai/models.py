from django.conf import settings
from django.db import models

class Conversation(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_conversations")
    title = models.CharField(max_length=160, default="New conversation")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-updated_at"]

class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=12, choices=Role.choices)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["created_at", "id"]


class Provider(models.Model):
    class ProviderType(models.TextChoices):
        OLLAMA = "ollama", "Local Ollama"
        OPENAI_COMPATIBLE = "openai_compatible", "OpenAI-compatible"

    name = models.CharField(max_length=100, unique=True)
    provider_type = models.CharField(max_length=24, choices=ProviderType.choices)
    base_url = models.URLField(max_length=500)
    model = models.CharField(max_length=160)
    encrypted_api_key = models.TextField(blank=True)
    is_enabled = models.BooleanField(default=True)
    supports_streaming = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    @property
    def has_api_key(self):
        return bool(self.encrypted_api_key)

    def set_api_key(self, value):
        from .crypto import encrypt_secret
        self.encrypted_api_key = encrypt_secret(value)

    def get_api_key(self):
        from .crypto import decrypt_secret
        return decrypt_secret(self.encrypted_api_key)

    def __str__(self):
        return self.name


class AIConfiguration(models.Model):
    primary_provider = models.ForeignKey(Provider, null=True, blank=True, on_delete=models.SET_NULL, related_name="primary_for")
    fallback_provider = models.ForeignKey(Provider, null=True, blank=True, on_delete=models.SET_NULL, related_name="fallback_for")
    cloud_fallback_enabled = models.BooleanField(default=False)
    allow_journal_context_local = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI configuration"
        verbose_name_plural = "AI configuration"

    def save(self, *args, **kwargs):
        self.pk = 1
        if self.primary_provider_id and self.primary_provider_id == self.fallback_provider_id:
            raise ValueError("Primary and fallback providers must be different.")
        super().save(*args, **kwargs)
