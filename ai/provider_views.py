from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import ProviderForm
from .models import AIConfiguration, Provider
from .providers import ensure_ai_configuration, test_provider_connection

@login_required
def provider_settings(request):
    configuration = ensure_ai_configuration()
    providers = Provider.objects.order_by("name")
    form = ProviderForm()
    if request.method == "POST":
        form = ProviderForm(request.POST)
        if form.is_valid():
            provider = form.save(commit=False)
            secret = form.cleaned_data.get("api_key", "")
            try:
                if secret:
                    provider.set_api_key(secret)
                elif form.cleaned_data.get("clear_api_key"):
                    provider.encrypted_api_key = ""
                provider.save()
            except ImproperlyConfigured as exc:
                form.add_error("api_key", str(exc))
            else:
                messages.success(request, "Provider saved. Credentials are stored encrypted.")
                return redirect("ai_provider_settings")
    return render(request, "ai/provider_settings.html", {"configuration": configuration, "providers": providers, "form": form})

@login_required
@require_POST
def provider_select(request, pk, role):
    configuration = ensure_ai_configuration()
    provider = get_object_or_404(Provider, pk=pk, is_enabled=True)
    if role == "primary":
        configuration.primary_provider = provider
    elif role == "fallback":
        if provider.pk == configuration.primary_provider_id:
            messages.error(request, "Primary and fallback providers must be different.")
            return redirect("ai_provider_settings")
        configuration.fallback_provider = provider
    configuration.save()
    messages.success(request, f"{provider.name} selected as {role} provider.")
    return redirect("ai_provider_settings")

@login_required
@require_POST
def provider_cloud_toggle(request):
    configuration = ensure_ai_configuration()
    configuration.cloud_fallback_enabled = request.POST.get("enabled") == "yes"
    configuration.save(update_fields=["cloud_fallback_enabled", "updated_at"])
    messages.success(request, "Cloud fallback setting updated.")
    return redirect("ai_provider_settings")

@login_required
@require_POST
def provider_test(request, pk):
    provider = get_object_or_404(Provider, pk=pk)
    result = test_provider_connection(provider)
    if result["ok"]:
        messages.success(request, f"Connection successful. {len(result['models'])} model identifiers returned.")
    else:
        messages.error(request, result["error"])
    return redirect("ai_provider_settings")
