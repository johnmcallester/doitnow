from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from goals.models import Goal
from .forms import AccountabilityResponseForm, JournalEntryForm, ProgressForm
from .models import AccountabilityEvent, JournalEntry, JournalRevision, ProgressRecord
from .services import detect_accountability_events, record_progress, respond_to_event


@login_required
def progress_add(request, pk):
    goal = get_object_or_404(Goal.objects.select_related("plan"), pk=pk)
    if request.method == "POST":
        form = ProgressForm(request.POST)
        if form.is_valid():
            try:
                record_progress(goal=goal, **form.cleaned_data)
                messages.success(request, "Progress recorded. Previous updates remain in the history.")
            except ValueError as exc:
                messages.error(request, str(exc))
    return redirect("goal_detail", pk=goal.pk)


@login_required
def accountability_list(request):
    detect_accountability_events()
    events = AccountabilityEvent.objects.select_related("goal").exclude(status=AccountabilityEvent.Status.RESOLVED)
    return render(request, "execution/accountability_list.html", {"events": events, "form": AccountabilityResponseForm()})


@login_required
def accountability_respond(request, pk):
    event = get_object_or_404(AccountabilityEvent, pk=pk)
    if request.method == "POST":
        form = AccountabilityResponseForm(request.POST)
        if form.is_valid():
            respond_to_event(event, **form.cleaned_data)
            messages.success(request, "Your response has been recorded.")
    return redirect("accountability_list")


@login_required
def journal_list(request):
    entries = JournalEntry.objects.all().prefetch_related("goals")
    query = request.GET.get("q", "").strip()
    if query:
        from django.db.models import Q
        entries = entries.filter(Q(title__icontains=query) | Q(content__icontains=query) | Q(trigger__icontains=query) | Q(emotion__icontains=query))
    return render(request, "execution/journal_list.html", {"entries": entries, "query": query})


@login_required
def journal_create(request):
    if request.method == "POST":
        form = JournalEntryForm(request.POST)
        if form.is_valid():
            entry = form.save()
            messages.success(request, "Reflection saved.")
            return redirect("journal_detail", pk=entry.pk)
    else:
        form = JournalEntryForm(initial={"entry_date": timezone.localdate()})
    return render(request, "execution/journal_form.html", {"form": form, "heading": "New reflection"})


@login_required
def journal_detail(request, pk):
    entry = get_object_or_404(JournalEntry.objects.prefetch_related("goals", "revisions"), pk=pk)
    return render(request, "execution/journal_detail.html", {"entry": entry})


@login_required
def journal_edit(request, pk):
    entry = get_object_or_404(JournalEntry.objects.prefetch_related("goals"), pk=pk)
    if request.method == "POST":
        form = JournalEntryForm(request.POST, instance=entry)
        if form.is_valid():
            with transaction.atomic():
                changed = any(form.cleaned_data.get(name) != getattr(entry, name) for name in ("title", "content", "trigger", "emotion", "response", "consequences"))
                if changed:
                    JournalRevision.objects.create(entry=entry, title=entry.title, content=entry.content, trigger=entry.trigger, emotion=entry.emotion, response=entry.response, consequences=entry.consequences)
                form.save()
            messages.success(request, "Reflection updated. The previous text is retained in revision history.")
            return redirect("journal_detail", pk=entry.pk)
    else:
        form = JournalEntryForm(instance=entry)
    return render(request, "execution/journal_form.html", {"form": form, "heading": "Edit reflection", "entry": entry})


@login_required
def journal_revision(request, pk, revision_pk):
    entry = get_object_or_404(JournalEntry, pk=pk)
    revision = get_object_or_404(JournalRevision, pk=revision_pk, entry=entry)
    return render(request, "execution/journal_revision.html", {"entry": entry, "revision": revision})
