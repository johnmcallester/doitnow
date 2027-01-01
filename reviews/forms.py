from django import forms
from django.utils import timezone
from .models import Review

class ReviewCreateForm(forms.Form):
    period = forms.ChoiceField(choices=Review.Period.choices)
    reference_date = forms.DateField(initial=timezone.localdate, widget=forms.DateInput(attrs={"type": "date"}))
    def clean_reference_date(self):
        value = self.cleaned_data["reference_date"]
        if value > timezone.localdate():
            raise forms.ValidationError("A review period cannot be generated from a future date.")
        return value

class ReviewReflectionForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["reflection", "commitments"]
        widgets = {"reflection": forms.Textarea(attrs={"rows": 5}), "commitments": forms.Textarea(attrs={"rows": 4})}
