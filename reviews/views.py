from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from datetime import timedelta
from django.utils import timezone
from .forms import ReviewCreateForm, ReviewReflectionForm
from .models import Review
from .services import build_snapshot, create_review, period_window

@login_required
def review_list(request):
    reviews = Review.objects.filter(owner=request.user)
    return render(request, "reviews/review_list.html", {"reviews": reviews, "form": ReviewCreateForm()})

@login_required
def review_create(request):
    if request.method == "POST":
        form = ReviewCreateForm(request.POST)
        if form.is_valid():
            review, created = create_review(owner=request.user, period=form.cleaned_data["period"], reference=form.cleaned_data["reference_date"])
            messages.success(request, "Review generated." if created else "Review metrics refreshed; your written reflections were preserved.")
            return redirect("review_detail", pk=review.pk)
        return render(request, "reviews/review_list.html", {
            "reviews": Review.objects.filter(owner=request.user),
            "form": form,
        }, status=400)
    return redirect("review_list")

@login_required
def review_detail(request, pk):
    review = get_object_or_404(Review, pk=pk, owner=request.user)
    if request.method == "POST":
        form = ReviewReflectionForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, "Your review reflection was saved.")
            return redirect("review_detail", pk=review.pk)
    else:
        form = ReviewReflectionForm(instance=review)
    previous_start, previous_end = period_window(review.period, review.start_date - timedelta(days=1))
    previous_review = Review.objects.filter(owner=request.user, period=review.period, start_date=previous_start, end_date=previous_end).first()
    previous_snapshot = previous_review.snapshot if previous_review else build_snapshot(start=previous_start, end=previous_end)
    comparison = {
        "start": previous_start, "end": previous_end,
        "completion_change": round(review.snapshot.get("completion_rate", 0) - previous_snapshot.get("completion_rate", 0), 1),
        "progress_change": review.snapshot.get("progress_updates", 0) - previous_snapshot.get("progress_updates", 0),
        "events_change": review.snapshot.get("accountability_events", 0) - previous_snapshot.get("accountability_events", 0),
    }
    return render(request, "reviews/review_detail.html", {"review": review, "form": form, "comparison": comparison})

@login_required
def review_refresh(request, pk):
    review = get_object_or_404(Review, pk=pk, owner=request.user)
    if request.method == "POST":
        fresh, _ = create_review(owner=request.user, period=review.period, reference=review.start_date)
        # period_window uses the reference date, so this refreshes the same fixed review window.
        messages.success(request, "Deterministic metrics refreshed. Your written reflection remains unchanged.")
        return redirect("review_detail", pk=fresh.pk)
    return redirect("review_detail", pk=review.pk)
