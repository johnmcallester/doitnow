from datetime import date, datetime
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from goals.models import AnnualPlan, Goal, GoalStatusHistory
from .models import Review
from .services import period_window, create_review, build_snapshot

class ReviewTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="reviewer",password="A-long-unique-password-2027")
        self.client.force_login(self.user)
        plan=AnnualPlan.objects.create(year=2027,title="2027 Plan")
        Goal.objects.create(plan=plan,category="professional",goal_type="qualitative",title="Ship project",status="completed")
    def test_week_starts_monday_and_ends_sunday(self):
        self.assertEqual(period_window("weekly",date(2027,1,1)),(date(2026,12,28),date(2027,1,3)))
    def test_quarter_boundaries(self):
        self.assertEqual(period_window("quarterly",date(2027,5,8)),(date(2027,4,1),date(2027,6,30)))
    def test_snapshot_uses_deterministic_goal_metrics(self):
        review,created=create_review(owner=self.user,period=Review.Period.ANNUAL,reference=date(2027,6,1))
        self.assertTrue(created)
        self.assertEqual(review.snapshot["goal_count"],1)
        self.assertEqual(review.snapshot["completion_rate"],100.0)
    def test_refresh_preserves_written_reflection(self):
        review,_=create_review(owner=self.user,period=Review.Period.MONTHLY,reference=date(2027,1,15))
        review.reflection="Keep the useful routine."
        review.save()
        refreshed,created=create_review(owner=self.user,period=Review.Period.MONTHLY,reference=date(2027,1,15))
        self.assertFalse(created)
        self.assertEqual(refreshed.reflection,"Keep the useful routine.")
    def test_review_is_owner_scoped(self):
        review,_=create_review(owner=self.user,period=Review.Period.ANNUAL,reference=date(2027,1,1))
        other=get_user_model().objects.create_user(username="other",password="A-long-unique-password-2027")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("review_detail",args=[review.pk])).status_code,404)

    def test_review_detail_compares_with_previous_calendar_period(self):
        review,_=create_review(owner=self.user,period=Review.Period.MONTHLY,reference=date(2027,1,15))
        response=self.client.get(reverse("review_detail",args=[review.pk]))
        self.assertEqual(response.status_code,200)
        self.assertContains(response,"PERIOD-OVER-PERIOD")
        self.assertContains(response,"Completion-rate change")

    def test_user_can_generate_a_historical_annual_review(self):
        response=self.client.post(reverse("review_create"),{"period":"annual","reference_date":"2026-12-31"})
        self.assertEqual(response.status_code,302)
        review=Review.objects.get(owner=self.user,period="annual")
        self.assertEqual(review.start_date,date(2026,1,1))
        self.assertEqual(review.end_date,date(2026,12,31))
    def test_future_review_reference_date_is_rejected(self):
        response=self.client.post(reverse("review_create"),{"period":"monthly","reference_date":"2028-01-01"})
        self.assertEqual(response.status_code,400)
        self.assertFalse(Review.objects.exists())

    def test_snapshot_uses_goal_status_as_of_period_end(self):
        plan=AnnualPlan.objects.create(year=2028,title="2028 Plan")
        goal=Goal.objects.create(plan=plan,category="professional",goal_type="qualitative",title="Complete portfolio")
        GoalStatusHistory.objects.filter(goal=goal).delete()
        tz=timezone.get_current_timezone()
        GoalStatusHistory.objects.create(goal=goal,from_status="",to_status="active",changed_at=timezone.make_aware(datetime(2028,1,2,9,0),tz))
        GoalStatusHistory.objects.create(goal=goal,from_status="active",to_status="completed",changed_at=timezone.make_aware(datetime(2028,2,2,9,0),tz))
        january=build_snapshot(start=date(2028,1,1),end=date(2028,1,31))
        february=build_snapshot(start=date(2028,2,1),end=date(2028,2,28))
        self.assertEqual(january["completed_goals"],0)
        self.assertEqual(january["active_goals"],1)
        self.assertEqual(february["completed_goals"],1)
