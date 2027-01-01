from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from goals.models import AnnualPlan, Goal, Milestone
from .models import AccountabilityEvent, JournalEntry, JournalRevision, ProgressRecord
from .services import detect_accountability_events, record_progress

class ExecutionAndJournalTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="owner",password="A-long-unique-password-2027")
        self.client.force_login(self.user)
        self.plan=AnnualPlan.objects.create(year=2027,title="2027 Plan")
        self.goal=Goal.objects.create(plan=self.plan,category="professional",goal_type="quantitative",title="Build skill",baseline=0,target=10,current_value=0,unit="labs",deadline=timezone.localdate()-timedelta(days=1))
    def test_progress_is_append_only_and_updates_current_value(self):
        record_progress(goal=self.goal,value=Decimal("2"),note="First")
        record_progress(goal=self.goal,value=Decimal("4"),note="Second")
        self.goal.refresh_from_db()
        self.assertEqual(self.goal.current_value,Decimal("4"))
        self.assertEqual(ProgressRecord.objects.filter(goal=self.goal).count(),2)
    def test_progress_rejects_qualitative_goal(self):
        goal=Goal.objects.create(plan=self.plan,category="personal",goal_type="qualitative",title="Be present")
        with self.assertRaises(ValueError): record_progress(goal=goal,value=1)
    def test_detection_is_idempotent(self):
        self.assertEqual(len(detect_accountability_events(today=timezone.localdate(),stagnation_days=365)),1)
        self.assertEqual(len(detect_accountability_events(today=timezone.localdate(),stagnation_days=365)),0)
    def test_milestone_overdue_detection(self):
        Milestone.objects.create(goal=self.goal,title="Draft",due_date=timezone.localdate()-timedelta(days=2))
        detect_accountability_events(today=timezone.localdate(),stagnation_days=365)
        self.assertTrue(AccountabilityEvent.objects.filter(kind="milestone_overdue").exists())
    def test_event_response_can_resolve(self):
        event=detect_accountability_events(today=timezone.localdate(),stagnation_days=365)[0]
        response=self.client.post(reverse("accountability_respond",args=[event.pk]),{"response":"Rescope and finish","resolve":"on"})
        self.assertEqual(response.status_code,302)
        event.refresh_from_db()
        self.assertEqual(event.status,AccountabilityEvent.Status.RESOLVED)
    def test_journal_create_links_goal(self):
        response=self.client.post(reverse("journal_create"),{"entry_date":"2027-01-01","entry_type":"event","title":"Difficult day","content":"I paused before responding.","trigger":"Unexpected setback","emotion":"Frustration","response":"Took a walk","consequences":"Returned with clarity","goals":[str(self.goal.pk)]})
        self.assertEqual(response.status_code,302)
        self.assertEqual(JournalEntry.objects.get().goals.get(),self.goal)
    def test_journal_edit_preserves_old_content(self):
        entry=JournalEntry.objects.create(entry_date=timezone.localdate(),content="Original")
        response=self.client.post(reverse("journal_edit",args=[entry.pk]),{"entry_date":str(entry.entry_date),"entry_type":"daily","title":"","content":"Revised","trigger":"","emotion":"","response":"","consequences":""})
        self.assertEqual(response.status_code,302)
        entry.refresh_from_db()
        self.assertEqual(entry.content,"Revised")
        self.assertEqual(JournalRevision.objects.get(entry=entry).content,"Original")
    def test_journal_requires_authentication(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("journal_list")).status_code,302)
