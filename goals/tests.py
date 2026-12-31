from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from goals.forms import GoalForm
from goals.models import AnnualPlan, Goal, GoalStatusHistory, KeyResult, Milestone


class GoalWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="owner", password="A-long-unique-password-2027"
        )
        self.client.force_login(self.user)
        self.plan = AnnualPlan.objects.create(year=2027, title="2027 Annual Plan")

    def test_goal_pages_require_authentication(self):
        self.client.logout()
        response = self.client.get(reverse("goal_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_only_six_fixed_categories_exist(self):
        self.assertEqual(len(Goal.Category.choices), 6)
        self.assertEqual(
            {choice[0] for choice in Goal.Category.choices},
            {"relationship", "health", "spiritual", "professional", "financial", "personal"},
        )

    def test_quantitative_goal_requires_complete_metric(self):
        form = GoalForm(data={
            "plan": self.plan.pk, "category": "professional", "goal_type": "quantitative",
            "title": "Complete 12 labs", "priority": 2,
        })
        self.assertFalse(form.is_valid())
        self.assertIn("baseline", form.errors)
        self.assertIn("target", form.errors)
        self.assertIn("current_value", form.errors)
        self.assertIn("unit", form.errors)

    def test_quantitative_goal_progress_is_derived(self):
        goal = Goal.objects.create(
            plan=self.plan, category="professional", goal_type="quantitative",
            title="Complete labs", baseline=0, target=10, current_value=4, unit="labs",
        )
        self.assertEqual(goal.progress_percent, 40)
        goal.current_value = Decimal("12")
        goal.save()
        self.assertEqual(goal.progress_percent, 100)

    def test_decreasing_metric_progress_is_supported(self):
        goal = Goal.objects.create(
            plan=self.plan, category="financial", goal_type="quantitative",
            title="Reduce expenses", baseline=100, target=20, current_value=60, unit="percent",
        )
        self.assertEqual(goal.progress_percent, 50)

    def test_qualitative_progress_uses_completed_milestones(self):
        goal = Goal.objects.create(
            plan=self.plan, category="personal", goal_type="qualitative", title="Improve public speaking",
        )
        first = Milestone.objects.create(goal=goal, title="Prepare outline", is_completed=True)
        Milestone.objects.create(goal=goal, title="Deliver practice talk")
        self.assertEqual(goal.progress_percent, 50)
        self.assertIsNotNone(first.completed_at)

    def test_key_results_contribute_weighted_progress(self):
        goal = Goal.objects.create(
            plan=self.plan, category="professional", goal_type="quantitative",
            title="Professional development", baseline=0, target=100, current_value=0, unit="points",
        )
        KeyResult.objects.create(goal=goal, title="KR one", baseline=0, target=10, current_value=10, unit="items", weight=3)
        KeyResult.objects.create(goal=goal, title="KR two", baseline=0, target=10, current_value=0, unit="items", weight=1)
        self.assertEqual(goal.progress_percent, 75)

    def test_create_goal_persists_and_redirects_to_detail(self):
        response = self.client.post(reverse("goal_create"), {
            "plan": self.plan.pk, "category": "health", "goal_type": "quantitative",
            "title": "Run 100 km", "description": "Build consistency", "purpose": "Health",
            "success_criteria": "Log 100 km", "priority": 2, "status": "active",
            "baseline": "0", "target": "100", "current_value": "10", "unit": "km",
        })
        goal = Goal.objects.get(title="Run 100 km")
        self.assertRedirects(response, reverse("goal_detail", args=[goal.pk]))

    def test_qualitative_goal_does_not_require_numeric_fields(self):
        response = self.client.post(reverse("goal_create"), {
            "plan": self.plan.pk, "category": "spiritual", "goal_type": "qualitative",
            "title": "Build a consistent practice", "description": "A qualitative goal",
            "purpose": "Personal conviction", "success_criteria": "Document a sustained practice",
            "priority": 3, "status": "active", "baseline": "", "target": "", "current_value": "", "unit": "",
        })
        goal = Goal.objects.get(title="Build a consistent practice")
        self.assertRedirects(response, reverse("goal_detail", args=[goal.pk]))
        self.assertIsNone(goal.target)

    def test_archiving_plan_preserves_goal_history(self):
        goal = Goal.objects.create(
            plan=self.plan, category="personal", goal_type="qualitative", title="Keep learning",
        )
        response = self.client.post(reverse("plan_archive", args=[self.plan.pk]))
        self.assertRedirects(response, reverse("plan_list"))
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.status, AnnualPlan.Status.ARCHIVED)
        self.assertTrue(Goal.objects.filter(pk=goal.pk).exists())

    def test_duplicate_year_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            AnnualPlan.objects.create(year=2027, title="Duplicate")

    def test_goal_status_transitions_are_append_only(self):
        goal = Goal.objects.create(plan=self.plan, category="personal", goal_type="qualitative", title="Build discipline")
        self.assertEqual(goal.status_history.count(), 1)
        goal.status = Goal.Status.PAUSED
        goal.save()
        goal.status = Goal.Status.ACTIVE
        goal.save()
        history = list(goal.status_history.order_by("changed_at", "id"))
        self.assertEqual(len(history), 3)
        self.assertEqual([item.to_status for item in history], ["active", "paused", "active"])
