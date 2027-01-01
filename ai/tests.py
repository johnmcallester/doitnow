from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from execution.models import JournalEntry
from goals.models import AnnualPlan, Goal
from .models import AIConfiguration, ChatMessage, Conversation, Provider
from .services import analyst_context
from .providers import validate_provider_url


class LocalAITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="aiowner", password="A-long-unique-password-2027")
        self.client.force_login(self.user)

    def test_conversations_are_owner_scoped(self):
        conversation = Conversation.objects.create(owner=self.user)
        other = get_user_model().objects.create_user(username="otherai", password="A-long-unique-password-2027")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("ai_conversation", args=[conversation.pk])).status_code, 404)

    def test_analyst_context_excludes_journal_content(self):
        plan = AnnualPlan.objects.create(year=2027, title="Plan")
        goal = Goal.objects.create(plan=plan, category="personal", goal_type="qualitative", title="Practice focus")
        JournalEntry.objects.create(content="SECRET JOURNAL SENTENCE", title="Private entry")
        context = analyst_context()
        self.assertIn(goal.title, context)
        self.assertNotIn("SECRET JOURNAL SENTENCE", context)

    @patch("ai.views.stream_chat", return_value=iter([{"provider": "Ollama", "remote": False}, {"token": "Local "}, {"token": "answer."}]))
    def test_chat_stream_persists_user_and_assistant_messages(self, mocked):
        conversation = Conversation.objects.create(owner=self.user)
        response = self.client.post(
            reverse("ai_conversation_stream", args=[conversation.pk]),
            data='{"message":"Explain subnetting"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode()
        self.assertIn("Local ", body)
        self.assertEqual(conversation.messages.count(), 2)
        self.assertEqual(conversation.messages.filter(role="assistant").get().content, "Local answer.")

    def test_chat_rejects_invalid_method_and_empty_prompt(self):
        conversation = Conversation.objects.create(owner=self.user)
        self.assertEqual(self.client.get(reverse("ai_conversation_stream", args=[conversation.pk])).status_code, 405)
        response = self.client.post(
            reverse("ai_conversation_stream", args=[conversation.pk]),
            data='{"message":" "}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        malformed = self.client.post(
            reverse("ai_conversation_stream", args=[conversation.pk]),
            data="[]",
            content_type="application/json",
        )
        self.assertEqual(malformed.status_code, 400)

    def test_non_loopback_provider_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_provider_url(Provider.ProviderType.OLLAMA, "http://10.0.0.5:11434/v1")

    def test_conversation_creation_requires_post(self):
        self.assertEqual(self.client.get(reverse("ai_conversation_create")).status_code, 405)
        response = self.client.post(reverse("ai_conversation_create"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Conversation.objects.filter(owner=self.user).count(), 1)

    def test_conversation_history_does_not_shadow_django_flash_messages(self):
        conversation = Conversation.objects.create(owner=self.user)
        chat_message = ChatMessage.objects.create(conversation=conversation, role=ChatMessage.Role.ASSISTANT, content="**Formatted answer**")
        response = self.client.get(reverse("ai_conversation", args=[conversation.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["chat_messages"]), [chat_message])
        self.assertIn("messages", response.context)
        self.assertNotContains(response, "ChatMessage object")

    def test_analyst_journal_context_requires_setting_permission(self):
        JournalEntry.objects.create(content="Private journal note")
        response = self.client.post(
            reverse("ai_analyst_stream"),
            data='{"message":"Assess this","include_journal":true}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    @patch("ai.views.stream_chat", return_value=iter([{"provider": "Local Ollama", "remote": False}, {"token": "Analysis"}]))
    def test_analyst_journal_context_requires_per_request_remote_approval(self, mocked):
        JournalEntry.objects.create(content="Selected private journal note")
        config = AIConfiguration.objects.create()
        config.allow_journal_context_local = True
        config.save()
        response = self.client.post(
            reverse("ai_analyst_stream"),
            data='{"message":"Assess this","include_journal":true,"approve_remote_journal":true}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        b"".join(response.streaming_content)
        kwargs = mocked.call_args.kwargs
        self.assertEqual(kwargs["operation"], "journal_analysis")
        self.assertTrue(kwargs["approval_granted"])
        self.assertIn("Selected private journal note", mocked.call_args.args[0][0]["content"])

    def test_thread_search_matches_title_and_message_content(self):
        title_match = Conversation.objects.create(owner=self.user, title="Network architecture")
        message_match = Conversation.objects.create(owner=self.user, title="Research notes")
        other = get_user_model().objects.create_user(username="thirdai", password="A-long-unique-password-2027")
        private_match = Conversation.objects.create(owner=other, title="Network architecture private")
        ChatMessage.objects.create(conversation=message_match, role=ChatMessage.Role.USER, content="Review OSPF convergence")
        ChatMessage.objects.create(conversation=private_match, role=ChatMessage.Role.USER, content="OSPF convergence")
        response = self.client.get(reverse("ai_conversations"), {"q": "OSPF"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["conversations"]), [message_match])
        self.assertNotContains(response, private_match.title)
        response = self.client.get(reverse("ai_conversations"), {"q": "Network"})
        self.assertEqual(set(response.context["conversations"]), {title_match})

    def test_pinned_threads_appear_before_unpinned_threads(self):
        older_pinned = Conversation.objects.create(owner=self.user, title="Pinned", is_pinned=True)
        newer_unpinned = Conversation.objects.create(owner=self.user, title="Recent")
        response = self.client.get(reverse("ai_conversations"))
        self.assertEqual(list(response.context["conversations"]), [older_pinned, newer_unpinned])

    def test_rename_requires_post_and_valid_nonempty_title(self):
        conversation = Conversation.objects.create(owner=self.user)
        url = reverse("ai_conversation_rename", args=[conversation.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {"title": "  Network lab  "})
        conversation.refresh_from_db()
        self.assertEqual(conversation.title, "Network lab")
        self.client.post(url, {"title": "   "})
        conversation.refresh_from_db()
        self.assertEqual(conversation.title, "Network lab")
        self.client.post(url, {"title": "x" * 161})
        conversation.refresh_from_db()
        self.assertEqual(conversation.title, "Network lab")

    def test_pin_and_delete_are_post_only_and_owner_scoped(self):
        conversation = Conversation.objects.create(owner=self.user)
        pin_url = reverse("ai_conversation_pin", args=[conversation.pk])
        self.assertEqual(self.client.get(pin_url).status_code, 405)
        self.client.post(pin_url)
        conversation.refresh_from_db()
        self.assertTrue(conversation.is_pinned)
        delete_url = reverse("ai_conversation_delete", args=[conversation.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 405)
        other = get_user_model().objects.create_user(username="other-owner", password="A-long-unique-password-2027")
        self.client.force_login(other)
        self.assertEqual(self.client.post(delete_url).status_code, 404)
        self.client.force_login(self.user)
        self.client.post(delete_url)
        self.assertFalse(Conversation.objects.filter(pk=conversation.pk).exists())
