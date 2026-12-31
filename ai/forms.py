from django import forms
from django.core.exceptions import ValidationError
from .models import Provider
from .providers import validate_provider_url

class ProviderForm(forms.ModelForm):
    api_key = forms.CharField(required=False, max_length=4096, widget=forms.PasswordInput(render_value=False), help_text="Leave blank to keep the existing key. The key is encrypted before storage.")
    clear_api_key = forms.BooleanField(required=False, label="Remove the stored API key")
    class Meta:
        model = Provider
        fields = ["name", "provider_type", "base_url", "model", "is_enabled", "supports_streaming"]
    def clean_base_url(self):
        value = self.cleaned_data["base_url"].strip().rstrip("/")
        provider_type = self.cleaned_data.get("provider_type")
        try:
            validate_provider_url(provider_type, value)
        except (ValueError, OSError) as exc:
            raise ValidationError(str(exc)) from exc
        return value
    def clean(self):
        cleaned = super().clean()
        if cleaned.get("clear_api_key") and cleaned.get("api_key"):
            raise ValidationError("Choose either a replacement API key or removal, not both.")
        return cleaned
