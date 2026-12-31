from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import AIConfiguration, Provider
from execution.models import JournalEntry
from .crypto import decrypt_secret, encrypt_secret
from .providers import ensure_ai_configuration, stream_chat, validate_provider_url, operation_requires_approval
from .services import analyst_context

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
    @patch("ai.providers.socket.getaddrinfo")
    def test_remote_dns_resolution_to_private_ip_is_blocked(self, resolver):
        resolver.return_value=[(2,1,6,"",("192.168.1.20",443))]
        with self.assertRaisesRegex(ValueError,"non-public address"):
            validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE,"https://provider.example.com/v1")
    def test_remote_provider_requires_https_and_public_address(self):
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE,"http://api.example.com/v1",resolve_dns=False)
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE,"https://10.0.0.8/v1",resolve_dns=False)
    @override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
    def test_provider_key_can_be_replaced_and_removed(self):
        payload={"name":"Local test","provider_type":"ollama","base_url":"http://127.0.0.1:11434/v1","model":"qwen3:4b","is_enabled":"on","supports_streaming":"on","api_key":"first-secret"}
        response=self.client.post(reverse("ai_provider_settings"),payload)
        self.assertEqual(response.status_code,302)
        provider=Provider.objects.get(name="Local test")
        self.assertEqual(provider.get_api_key(),"first-secret")
        payload.update({"provider_id":str(provider.pk),"api_key":"replacement-secret"})
        self.client.post(reverse("ai_provider_settings"),payload)
        provider.refresh_from_db()
        self.assertEqual(provider.get_api_key(),"replacement-secret")
        payload.update({"api_key":"","clear_api_key":"on"})
        self.client.post(reverse("ai_provider_settings"),payload)
        provider.refresh_from_db()
        self.assertFalse(provider.has_api_key)
    def test_settings_page_requires_authentication(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("ai_provider_settings")).status_code,302)
    def test_provider_stores_only_encrypted_api_key(self):
        with override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="):
            provider=Provider.objects.create(name="Key test",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
            provider.set_api_key("top-secret-key")
            provider.save()
            provider.refresh_from_db()
            self.assertNotIn("top-secret-key",provider.encrypted_api_key)
            self.assertTrue(provider.has_api_key)
            self.assertEqual(provider.get_api_key(),"top-secret-key")
    def test_sensitive_operation_policy(self):
        local=Provider(name="Local",provider_type="ollama",base_url="http://127.0.0.1:11434/v1",model="qwen3:4b")
        remote=Provider(name="Remote",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        self.assertFalse(operation_requires_approval("journal_analysis",local))
        self.assertTrue(operation_requires_approval("journal_analysis",remote))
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
    def test_remote_fallback_runs_when_enabled_for_general_chat(self, provider_stream):
        config=ensure_ai_configuration()
        fallback=Provider.objects.create(name="Remote",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.fallback_provider=fallback
        config.cloud_fallback_enabled=True
        config.save()
        provider_stream.side_effect=[RuntimeError("primary unavailable"),iter(["fallback response"])]
        events=list(stream_chat([{"role":"user","content":"hello"}],operation="general_chat"))
        self.assertTrue(any(event.get("fallback") for event in events))
        self.assertIn({"token":"fallback response"},events)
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

    def test_clearing_fallback_also_disables_cloud_fallback(self):
        config=ensure_ai_configuration()
        fallback=Provider.objects.create(name="Remote clear",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.fallback_provider=fallback
        config.cloud_fallback_enabled=True
        config.save()
        response=self.client.post(reverse("ai_provider_clear_fallback"))
        self.assertEqual(response.status_code,302)
        config.refresh_from_db()
        self.assertIsNone(config.fallback_provider)
        self.assertFalse(config.cloud_fallback_enabled)

    def test_sensitive_operation_blocks_remote_primary_without_approval(self):
        config=ensure_ai_configuration()
        remote=Provider.objects.create(name="Remote primary",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.primary_provider=remote
        config.save()
        stream=stream_chat([{"role":"user","content":"private"}],operation="journal_analysis")
        with self.assertRaisesRegex(RuntimeError,"explicit approval"):
            next(stream)

    def test_journal_context_requires_setting_and_explicit_selection(self):
        JournalEntry.objects.create(content="Private reflection content",title="Private")
        self.assertNotIn("Private reflection content",analyst_context())
        with self.assertRaises(PermissionError): analyst_context(include_journal=True)
        config=ensure_ai_configuration()
        config.allow_journal_context_local=True
        config.save()
        self.assertIn("Private reflection content",analyst_context(include_journal=True))

    @patch("ai.providers._provider_stream")
    def test_sensitive_remote_fallback_runs_only_after_approval(self, provider_stream):
        config=ensure_ai_configuration()
        fallback=Provider.objects.create(name="Approved remote",provider_type="openai_compatible",base_url="https://api.openai.com/v1",model="gpt-test")
        config.fallback_provider=fallback
        config.cloud_fallback_enabled=True
        config.save()
        provider_stream.side_effect=[RuntimeError("primary unavailable"),iter(["approved remote result"])]
        events=list(stream_chat([{"role":"user","content":"selected journal context"}],operation="journal_analysis",approval_granted=True))
        self.assertTrue(any(event.get("fallback") and event.get("remote") for event in events))
        self.assertIn({"token":"approved remote result"},events)
