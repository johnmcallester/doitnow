from django import forms
from .models import Review

class ReviewCreateForm(forms.Form):
    period = forms.ChoiceField(choices=Review.Period.choices)

class ReviewReflectionForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["reflection", "commitments"]
        widgets = {"reflection": forms.Textarea(attrs={"rows": 5}), "commitments": forms.Textarea(attrs={"rows": 4})}
