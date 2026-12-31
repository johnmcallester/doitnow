from django import forms
from goals.models import Goal
from .models import JournalEntry


class ProgressForm(forms.Form):
    value = forms.DecimalField(max_digits=14, decimal_places=2)
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))


class AccountabilityResponseForm(forms.Form):
    response = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), min_length=3)
    resolve = forms.BooleanField(required=False, label="Mark this challenge resolved")


class JournalEntryForm(forms.ModelForm):
    goals = forms.ModelMultipleChoiceField(queryset=Goal.objects.none(), required=False, widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = JournalEntry
        fields = ["entry_date", "entry_type", "title", "content", "trigger", "emotion", "response", "consequences", "goals"]
        widgets = {
            "entry_date": forms.DateInput(attrs={"type": "date"}),
            "content": forms.Textarea(attrs={"rows": 10}),
            "trigger": forms.Textarea(attrs={"rows": 2}),
            "response": forms.Textarea(attrs={"rows": 2}),
            "consequences": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["goals"].queryset = Goal.objects.filter(plan__status="active").order_by("title")
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
