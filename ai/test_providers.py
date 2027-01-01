from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from execution.models import JournalEntry
from .crypto import decrypt_secret, encrypt_secret
from .models import AIConfiguration, Provider
from .providers import ensure_ai_configuration, get_enabled_provider, operation_requires_approval, stream_chat, validate_provider_url
from .services import analyst_context


class ProviderSettingsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="providerowner", password="A-long-unique-password-2027")
        self.client.force_login(self.user)

    def test_default_configuration_creates_one_enabled_local_provider(self):
        configuration = ensure_ai_configuration()
        provider = get_enabled_provider()
        self.assertIsNotNone(configuration)
        self.assertEqual(provider.provider_type, Provider.ProviderType.OLLAMA)
        self.assertEqual(provider.model, "qwen3:4b")
        self.assertEqual(Provider.objects.filter(is_enabled=True).count(), 1)

    def test_default_local_provider_is_created_disabled_when_remote_is_already_active(self):
        remote = Provider.objects.create(name="Existing remote", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test", is_enabled=True)
        ensure_ai_configuration()
        local = Provider.objects.get(name="Local Ollama")
        self.assertFalse(local.is_enabled)
        self.assertEqual(get_enabled_provider(), remote)

    def test_credential_encryption_round_trip(self):
        with override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="):
            cipher = encrypt_secret("secret-token-123")
            self.assertNotIn("secret-token-123", cipher)
            self.assertEqual(decrypt_secret(cipher), "secret-token-123")

    def test_ollama_requires_loopback(self):
        validate_provider_url(Provider.ProviderType.OLLAMA, "http://127.0.0.1:11434/v1")
        with self.assertRaises(ValueError):
            validate_provider_url(Provider.ProviderType.OLLAMA, "http://10.0.0.8:11434/v1")

    @patch("ai.providers.socket.getaddrinfo")
    def test_remote_dns_resolution_to_private_ip_is_blocked(self, resolver):
        resolver.return_value = [(2, 1, 6, "", ("192.168.1.20", 443))]
        with self.assertRaisesRegex(ValueError, "non-public address"):
            validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE, "https://provider.example.com/v1")

    def test_remote_provider_requires_https_and_public_address(self):
        with self.assertRaises(ValueError):
            validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE, "http://api.example.com/v1", resolve_dns=False)
        with self.assertRaises(ValueError):
            validate_provider_url(Provider.ProviderType.OPENAI_COMPATIBLE, "https://10.0.0.8/v1", resolve_dns=False)

    @override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=")
    def test_provider_key_can_be_replaced_and_removed(self):
        payload = {"name": "Local test", "provider_type": "ollama", "base_url": "http://127.0.0.1:11434/v1", "model": "qwen3:4b", "supports_streaming": "on", "api_key": "first-secret"}
        response = self.client.post(reverse("ai_provider_settings"), payload)
        self.assertEqual(response.status_code, 302)
        provider = Provider.objects.get(name="Local test")
        self.assertFalse(provider.is_enabled)
        self.assertEqual(provider.get_api_key(), "first-secret")
        payload.update({"provider_id": str(provider.pk), "api_key": "replacement-secret"})
        self.client.post(reverse("ai_provider_settings"), payload)
        provider.refresh_from_db()
        self.assertEqual(provider.get_api_key(), "replacement-secret")
        payload.update({"api_key": "", "clear_api_key": "on"})
        self.client.post(reverse("ai_provider_settings"), payload)
        provider.refresh_from_db()
        self.assertFalse(provider.has_api_key)

    def test_settings_page_requires_authentication(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("ai_provider_settings")).status_code, 302)

    def test_provider_stores_only_encrypted_api_key(self):
        with override_settings(DOITNOW_CREDENTIAL_ENCRYPTION_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="):
            provider = Provider.objects.create(name="Key test", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test")
            provider.set_api_key("top-secret-key")
            provider.save()
            provider.refresh_from_db()
            self.assertNotIn("top-secret-key", provider.encrypted_api_key)
            self.assertTrue(provider.has_api_key)
            self.assertEqual(provider.get_api_key(), "top-secret-key")

    def test_database_constraint_allows_at_most_one_enabled_provider(self):
        Provider.objects.create(name="First", provider_type="ollama", base_url="http://127.0.0.1:11434/v1", model="qwen3:4b", is_enabled=True)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Provider.objects.create(name="Second", provider_type="ollama", base_url="http://127.0.0.1:11434/v1", model="qwen3:4b", is_enabled=True)

    def test_enabling_another_provider_disables_the_current_one(self):
        ensure_ai_configuration()
        local = get_enabled_provider()
        remote = Provider.objects.create(name="Remote enabled test", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test")
        response = self.client.post(reverse("ai_provider_toggle_enabled", args=[remote.pk]))
        self.assertEqual(response.status_code, 302)
        local.refresh_from_db()
        remote.refresh_from_db()
        self.assertFalse(local.is_enabled)
        self.assertTrue(remote.is_enabled)
        self.assertEqual(Provider.objects.filter(is_enabled=True).count(), 1)

    def test_disabling_the_only_enabled_provider_leaves_no_active_provider(self):
        ensure_ai_configuration()
        provider = get_enabled_provider()
        response = self.client.post(reverse("ai_provider_toggle_enabled", args=[provider.pk]))
        self.assertEqual(response.status_code, 302)
        provider.refresh_from_db()
        self.assertFalse(provider.is_enabled)
        self.assertIsNone(get_enabled_provider())
        with self.assertRaisesRegex(RuntimeError, "No AI provider is enabled"):
            next(stream_chat([{"role": "user", "content": "hello"}]))

    def test_provider_toggle_requires_post(self):
        ensure_ai_configuration()
        provider = get_enabled_provider()
        self.assertEqual(self.client.get(reverse("ai_provider_toggle_enabled", args=[provider.pk])).status_code, 405)

    def test_stream_uses_only_enabled_provider_and_does_not_fallback(self):
        ensure_ai_configuration()
        local = get_enabled_provider()
        remote = Provider.objects.create(name="Remote disabled", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test")
        with patch("ai.providers._provider_stream", side_effect=RuntimeError("upstream unavailable")) as provider_stream:
            stream = stream_chat([{"role": "user", "content": "hello"}])
            event = next(stream)
            self.assertEqual(event["provider"], local.name)
            with self.assertRaisesRegex(RuntimeError, "No fallback is configured"):
                next(stream)
            self.assertEqual(provider_stream.call_count, 1)
            self.assertEqual(provider_stream.call_args.args[0], local)
        remote.refresh_from_db()
        self.assertFalse(remote.is_enabled)

    def test_no_enabled_provider_returns_clear_error(self):
        ensure_ai_configuration()
        Provider.objects.filter(is_enabled=True).update(is_enabled=False)
        stream = stream_chat([{"role": "user", "content": "hello"}])
        with self.assertRaisesRegex(RuntimeError, "No AI provider is enabled"):
            next(stream)

    def test_sensitive_operation_policy(self):
        local = Provider(name="Local", provider_type="ollama", base_url="http://127.0.0.1:11434/v1", model="qwen3:4b")
        remote = Provider(name="Remote", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test")
        self.assertFalse(operation_requires_approval("journal_analysis", local))
        self.assertTrue(operation_requires_approval("journal_analysis", remote))

    def test_sensitive_operation_blocks_remote_provider_without_approval(self):
        ensure_ai_configuration()
        local = get_enabled_provider()
        local.is_enabled = False
        local.save(update_fields=["is_enabled"])
        remote = Provider.objects.create(name="Remote primary", provider_type="openai_compatible", base_url="https://api.openai.com/v1", model="gpt-test", is_enabled=True)
        stream = stream_chat([{"role": "user", "content": "private"}], operation="journal_analysis")
        with self.assertRaisesRegex(RuntimeError, "explicit approval"):
            next(stream)

    def test_journal_context_requires_setting_and_explicit_selection(self):
        JournalEntry.objects.create(content="Private reflection content", title="Private")
        self.assertNotIn("Private reflection content", analyst_context())
        with self.assertRaises(PermissionError):
            analyst_context(include_journal=True)
        configuration = ensure_ai_configuration()
        configuration.allow_journal_context_local = True
        configuration.save()
        self.assertIn("Private reflection content", analyst_context(include_journal=True))
