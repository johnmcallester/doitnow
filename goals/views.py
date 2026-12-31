from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import AnnualPlanForm, GoalForm, KeyResultForm, MilestoneForm
from .models import AnnualPlan, Goal, KeyResult, Milestone


@login_required
def plan_list(request):
    plans = AnnualPlan.objects.all().prefetch_related("goals")
    return render(request, "goals/plan_list.html", {"plans": plans, "form": AnnualPlanForm()})


@login_required
def plan_create(request):
    if request.method != "POST":
        return redirect("plan_list")
    form = AnnualPlanForm(request.POST)
    if form.is_valid():
        try:
            form.save()
            messages.success(request, "Annual plan created.")
        except IntegrityError:
            messages.error(request, "A plan already exists for that year.")
    else:
        messages.error(request, "Please correct the annual plan details.")
    return redirect("plan_list")


@login_required
def plan_archive(request, pk):
    plan = get_object_or_404(AnnualPlan, pk=pk)
    if request.method == "POST":
        if plan.year == timezone.localdate().year:
            messages.error(request, "The current year's plan cannot be archived while that year is active.")
        else:
            plan.status = AnnualPlan.Status.ARCHIVED
            plan.save(update_fields=["status", "updated_at"])
            messages.success(request, "Annual plan archived. Its history remains available.")
    return redirect("plan_list")


@login_required
def goal_list(request):
    selected_year = request.GET.get("year")
    plans = AnnualPlan.objects.all()
    if selected_year and selected_year.isdigit():
        plan = get_object_or_404(AnnualPlan, year=int(selected_year))
    else:
        plan = plans.filter(year=timezone.localdate().year).first() or plans.first()
    goals = Goal.objects.none() if plan is None else Goal.objects.filter(plan=plan).select_related("plan")
    return render(request, "goals/goal_list.html", {
        "plans": plans, "selected_plan": plan, "goals": goals,
    })


@login_required
def goal_create(request):
    initial = {}
    year = request.GET.get("year")
    if year and year.isdigit():
        initial["plan"] = AnnualPlan.objects.filter(year=int(year), status=AnnualPlan.Status.ACTIVE).first()
    elif AnnualPlan.objects.filter(year=timezone.localdate().year, status=AnnualPlan.Status.ACTIVE).exists():
        initial["plan"] = AnnualPlan.objects.get(year=timezone.localdate().year, status=AnnualPlan.Status.ACTIVE)
    if request.method == "POST":
        form = GoalForm(request.POST)
        if form.is_valid():
            goal = form.save()
            messages.success(request, "Goal created.")
            return redirect("goal_detail", pk=goal.pk)
    else:
        form = GoalForm(initial=initial)
    return render(request, "goals/goal_form.html", {"form": form, "heading": "Create a goal"})


@login_required
def goal_edit(request, pk):
    goal = get_object_or_404(Goal.objects.select_related("plan"), pk=pk)
    if goal.plan.status == AnnualPlan.Status.ARCHIVED or goal.status == Goal.Status.ARCHIVED:
        messages.error(request, "Archived plans and goals are read-only.")
        return redirect("goal_detail", pk=goal.pk)
    if request.method == "POST":
        form = GoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            messages.success(request, "Goal updated.")
            return redirect("goal_detail", pk=goal.pk)
    else:
        form = GoalForm(instance=goal)
    return render(request, "goals/goal_form.html", {"form": form, "heading": "Edit goal", "goal": goal})


@login_required
def goal_detail(request, pk):
    goal = get_object_or_404(
        Goal.objects.select_related("plan").prefetch_related("milestones", "key_results"), pk=pk
    )
    return render(request, "goals/goal_detail.html", {
        "goal": goal, "milestone_form": MilestoneForm(), "key_result_form": KeyResultForm(),
    })


@login_required
def goal_archive(request, pk):
    goal = get_object_or_404(Goal, pk=pk)
    if request.method == "POST":
        goal.status = Goal.Status.ARCHIVED
        goal.save(update_fields=["status", "updated_at"])
        messages.success(request, "Goal archived.")
    return redirect("goal_list")


@login_required
def key_result_add(request, pk):
    goal = get_object_or_404(Goal, pk=pk, goal_type=Goal.GoalType.QUANTITATIVE, status__in=[Goal.Status.ACTIVE, Goal.Status.PAUSED], plan__status=AnnualPlan.Status.ACTIVE)
    if request.method == "POST":
        form = KeyResultForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.goal = goal
            item.save()
            messages.success(request, "Key result added.")
        else:
            messages.error(request, "Key result was not saved. Check the submitted values.")
    return redirect("goal_detail", pk=goal.pk)


@login_required
def milestone_add(request, pk):
    goal = get_object_or_404(Goal, pk=pk, goal_type=Goal.GoalType.QUALITATIVE, status__in=[Goal.Status.ACTIVE, Goal.Status.PAUSED], plan__status=AnnualPlan.Status.ACTIVE)
    if request.method == "POST":
        form = MilestoneForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)
            item.goal = goal
            item.save()
            messages.success(request, "Milestone added.")
        else:
            messages.error(request, "Milestone was not saved. Check the submitted values.")
    return redirect("goal_detail", pk=goal.pk)


@login_required
def milestone_toggle(request, pk):
    milestone = get_object_or_404(Milestone.objects.select_related("goal", "goal__plan"), pk=pk, goal__status__in=[Goal.Status.ACTIVE, Goal.Status.PAUSED], goal__plan__status=AnnualPlan.Status.ACTIVE)
    if request.method == "POST":
        milestone.is_completed = not milestone.is_completed
        milestone.save(update_fields=["is_completed", "completed_at"])
    return redirect("goal_detail", pk=milestone.goal_id)
