from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone


def dashboard(request):
    return render(request, "core/dashboard.html", {"current_year": timezone.localdate().year})


def health(request):
    """Minimal readiness endpoint; never expose connection details to clients."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse({"status": "unavailable", "database": "unavailable"}, status=503)

    return JsonResponse({"status": "ok", "database": "ok"})
