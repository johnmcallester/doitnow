from django import forms
from .models import AnnualPlan, Goal, KeyResult, Milestone


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class AnnualPlanForm(StyledModelForm):
    class Meta:
        model = AnnualPlan
        fields = ["year", "title", "theme"]


class GoalForm(StyledModelForm):
    status = forms.ChoiceField(choices=[
        (Goal.Status.ACTIVE, "Active"),
        (Goal.Status.PAUSED, "Paused"),
        (Goal.Status.COMPLETED, "Completed"),
    ], initial=Goal.Status.ACTIVE)

    class Meta:
        model = Goal
        fields = [
            "plan", "category", "goal_type", "title", "description", "purpose",
            "success_criteria", "priority", "deadline", "status", "baseline", "target",
            "current_value", "unit",
        ]
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
            "purpose": forms.Textarea(attrs={"rows": 2}),
            "success_criteria": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["plan"].queryset = AnnualPlan.objects.filter(status=AnnualPlan.Status.ACTIVE)
        self.fields["success_criteria"].required = True
        for name in ("baseline", "target", "current_value", "unit"):
            self.fields[name].required = False

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("goal_type") == Goal.GoalType.QUANTITATIVE:
            for name in ("baseline", "target", "current_value", "unit"):
                if cleaned.get(name) in (None, ""):
                    self.add_error(name, "This field is required for a quantitative goal.")
            baseline, target = cleaned.get("baseline"), cleaned.get("target")
            if baseline is not None and target is not None and baseline == target:
                self.add_error("target", "Target must differ from baseline.")
        else:
            cleaned["baseline"] = cleaned["target"] = cleaned["current_value"] = None
            cleaned["unit"] = ""
        return cleaned


class KeyResultForm(StyledModelForm):
    class Meta:
        model = KeyResult
        fields = ["title", "baseline", "target", "current_value", "unit", "weight"]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("baseline") is not None and cleaned.get("target") is not None and cleaned.get("target") == cleaned.get("baseline"):
            self.add_error("target", "Target must differ from baseline.")
        return cleaned


class MilestoneForm(StyledModelForm):
    class Meta:
        model = Milestone
        fields = ["title", "description", "due_date", "evidence"]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 2}),
            "evidence": forms.Textarea(attrs={"rows": 2}),
        }
