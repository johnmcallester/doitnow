from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import AIConfiguration, Provider
from .crypto import decrypt_secret, encrypt_secret
from .providers import ensure_ai_configuration, stream_chat, validate_provider_url

class ProviderSettingsTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="providerowner",password="A-long-unique-password-2027")
        self.client.force_login(self.user)
    def test_default_configuration_creates_local_provider(self):
        config=ensure_ai_configuration()
        self.assertEqual(config.primary_provider.provider_type,Provider.ProviderType.OLLAMA)
        self.assertEqual(config.primary_provider.model,"qwen3:4b")
    def test_credential_encryption_round_trip(self):
        with override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="):
            cipher=encrypt_secret("secret-token-123")
            self.assertNotIn("secret-token-123",cipher)
            self.assertEqual(decrypt_secret(cipher),"secret-token-123")
    def test_ollama_requires_loopback(self):
        validate_provider_url(Provider.ProviderType.OLLAMA,"http://127.0.0.1:11434/v1")
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OLLAMA,"http://10.0.0.8:11434/v1")
    def test_remote_provider_requires_https_and_public_address(self):
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE,"http://api.example.com/v1",resolve_dns=False)
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE,"https://10.0.0.8/v1",resolve_dns=False)
    def test_settings_page_requires_authentication(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("ai_provider_settings")).status_code,302)
    def test_cloud_fallback_is_disabled_by_default(self):
        config=ensure_ai_configuration()
        self.assertFalse(config.cloud_fallback_enabled)
    @patch("ai.providers._provider_stream")
    def test_remote_fallback_requires_cloud_toggle(self, provider_stream):
        config=ensure_ai_configuration()
        fallback=Provider.objects.create(name="Remote",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.fallback_provider=fallback
        config.save()
        provider_stream.side_effect=RuntimeError("unavailable")
        stream=stream_chat([{"role":"user","content":"hello"}],operation="general_chat")
        self.assertEqual(next(stream)["provider"],config.primary_provider.name)
        with self.assertRaisesRegex(RuntimeError,"Cloud fallback is disabled"):
            next(stream)
    @patch("ai.providers._provider_stream")
    def test_sensitive_remote_fallback_requires_explicit_approval(self, provider_stream):
        config=ensure_ai_configuration()
        fallback=Provider.objects.create(name="Remote",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.fallback_provider=fallback
        config.cloud_fallback_enabled=True
        config.save()
        provider_stream.side_effect=RuntimeError("unavailable")
        stream=stream_chat([{"role":"user","content":"private"}],operation="journal_analysis")
        next(stream)
        with self.assertRaisesRegex(RuntimeError,"explicit approval"):
            next(stream)
