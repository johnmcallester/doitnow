from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import ReviewCreateForm, ReviewReflectionForm
from .models import Review
from .services import create_review

@login_required
def review_list(request):
    reviews = Review.objects.filter(owner=request.user)
    return render(request, "reviews/review_list.html", {"reviews": reviews, "form": ReviewCreateForm()})

@login_required
def review_create(request):
    if request.method == "POST":
        form = ReviewCreateForm(request.POST)
        if form.is_valid():
            review, created = create_review(owner=request.user, period=form.cleaned_data["period"], reference=timezone.localdate())
            messages.success(request, "Review generated." if created else "Review metrics refreshed; your written reflections were preserved.")
            return redirect("review_detail", pk=review.pk)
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
    return render(request, "reviews/review_detail.html", {"review": review, "form": form})

@login_required
def review_refresh(request, pk):
    review = get_object_or_404(Review, pk=pk, owner=request.user)
    if request.method == "POST":
        fresh, _ = create_review(owner=request.user, period=review.period, reference=review.start_date)
        # period_window uses the reference date, so this refreshes the same fixed review window.
        messages.success(request, "Deterministic metrics refreshed. Your written reflection remains unchanged.")
        return redirect("review_detail", pk=fresh.pk)
    return redirect("review_detail", pk=review.pk)
