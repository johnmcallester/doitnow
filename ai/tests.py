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
        self.user=get_user_model().objects.create_user(username="aiowner",password="A-long-unique-password-2027")
        self.client.force_login(self.user)
    def test_conversations_are_owner_scoped(self):
        conversation=Conversation.objects.create(owner=self.user)
        other=get_user_model().objects.create_user(username="otherai",password="A-long-unique-password-2027")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("ai_conversation",args=[conversation.pk])).status_code,404)
    def test_analyst_context_excludes_journal_content(self):
        plan=AnnualPlan.objects.create(year=2027,title="Plan")
        goal=Goal.objects.create(plan=plan,category="personal",goal_type="qualitative",title="Practice focus")
        JournalEntry.objects.create(content="SECRET JOURNAL SENTENCE",title="Private entry")
        context=analyst_context()
        self.assertIn(goal.title,context)
        self.assertNotIn("SECRET JOURNAL SENTENCE",context)
    @patch("ai.views.stream_chat", return_value=iter([{"provider":"Ollama","remote":False},{"token":"Local "},{"token":"answer."}]))
    def test_chat_stream_persists_user_and_assistant_messages(self, mocked):
        conversation=Conversation.objects.create(owner=self.user)
        response=self.client.post(reverse("ai_conversation_stream",args=[conversation.pk]),data='{"message":"Explain subnetting"}',content_type="application/json")
        self.assertEqual(response.status_code,200)
        body=b"".join(response.streaming_content).decode()
        self.assertIn("Local ",body)
        self.assertEqual(conversation.messages.count(),2)
        self.assertEqual(conversation.messages.filter(role="assistant").get().content,"Local answer.")
    def test_chat_rejects_invalid_method_and_empty_prompt(self):
        conversation=Conversation.objects.create(owner=self.user)
        self.assertEqual(self.client.get(reverse("ai_conversation_stream",args=[conversation.pk])).status_code,405)
        response=self.client.post(reverse("ai_conversation_stream",args=[conversation.pk]),data='{"message":" "}',content_type="application/json")
        self.assertEqual(response.status_code,400)
        malformed=self.client.post(reverse("ai_conversation_stream",args=[conversation.pk]),data="[]",content_type="application/json")
        self.assertEqual(malformed.status_code,400)
    def test_non_loopback_provider_is_rejected(self):
        with self.assertRaises(ValueError): validate_provider_url(Provider.ProviderType.OLLAMA,"http://10.0.0.5:11434/v1")

    def test_conversation_creation_requires_post(self):
        self.assertEqual(self.client.get(reverse("ai_conversation_create")).status_code,405)
        response=self.client.post(reverse("ai_conversation_create"))
        self.assertEqual(response.status_code,302)
        self.assertEqual(Conversation.objects.filter(owner=self.user).count(),1)

    def test_conversation_history_does_not_shadow_django_flash_messages(self):
        conversation=Conversation.objects.create(owner=self.user)
        chat_message=ChatMessage.objects.create(conversation=conversation,role=ChatMessage.Role.ASSISTANT,content="**Formatted answer**")
        response=self.client.get(reverse("ai_conversation",args=[conversation.pk]))
        self.assertEqual(response.status_code,200)
        self.assertEqual(list(response.context["chat_messages"]),[chat_message])
        self.assertIn("messages",response.context)
        self.assertNotContains(response,"ChatMessage object")

    def test_analyst_journal_context_requires_setting_permission(self):
        JournalEntry.objects.create(content="Private journal note")
        response=self.client.post(reverse("ai_analyst_stream"),data='{"message":"Assess this","include_journal":true}',content_type="application/json")
        self.assertEqual(response.status_code,403)
    @patch("ai.views.stream_chat", return_value=iter([{"provider":"Local Ollama","remote":False},{"token":"Analysis"}]))
    def test_analyst_journal_context_requires_per_request_remote_approval(self, mocked):
        JournalEntry.objects.create(content="Selected private journal note")
        config=AIConfiguration.objects.create()
        config.allow_journal_context_local=True
        config.save()
        response=self.client.post(reverse("ai_analyst_stream"),data='{"message":"Assess this","include_journal":true,"approve_remote_journal":true}',content_type="application/json")
        self.assertEqual(response.status_code,200)
        b"".join(response.streaming_content)
        kwargs=mocked.call_args.kwargs
        self.assertEqual(kwargs["operation"],"journal_analysis")
        self.assertTrue(kwargs["approval_granted"])
        self.assertIn("Selected private journal note",mocked.call_args.args[0][0]["content"])
