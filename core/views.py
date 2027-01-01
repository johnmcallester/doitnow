from django.contrib.auth.decorators import login_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone


@login_required
def dashboard(request):
    from goals.models import AnnualPlan, Goal

    year = timezone.localdate().year
    plan, _ = AnnualPlan.objects.get_or_create(year=year, defaults={"title": f"{year} Annual Plan"})
    goals = Goal.objects.filter(plan=plan).select_related("plan")
    return render(request, "core/dashboard.html", {
        "current_year": year,
        "plan": plan,
        "goal_count": goals.count(),
        "active_goal_count": goals.filter(status=Goal.Status.ACTIVE).count(),
        "completed_goal_count": goals.filter(status=Goal.Status.COMPLETED).count(),
        "goals": goals.order_by("priority", "deadline")[:5],
    })


def health(request):
    """Minimal readiness endpoint; never expose connection details to clients."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "unavailable", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok", "database": "ok"})


def csrf_failure(request, reason=""):
    return render(request, "errors/403.html", status=403)


def bad_request(request, exception=None):
    return render(request, "errors/400.html", status=400)


def permission_denied(request, exception=None):
    return render(request, "errors/403.html", status=403)


def page_not_found(request, exception=None):
    return render(request, "errors/404.html", status=404)


def server_error(request):
    return render(request, "errors/500.html", status=500)
