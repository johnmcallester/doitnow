from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import ProviderForm
from .models import Provider
from .providers import ensure_ai_configuration, test_provider_connection

@login_required
def provider_settings(request):
    configuration = ensure_ai_configuration()
    editing = get_object_or_404(Provider, pk=request.GET.get("edit")) if request.GET.get("edit", "").isdigit() else None
    if request.method == "POST":
        provider_id = request.POST.get("provider_id")
        instance = get_object_or_404(Provider, pk=provider_id) if provider_id else None
        form = ProviderForm(request.POST, instance=instance)
        if form.is_valid():
            provider = form.save(commit=False)
            if not provider.is_enabled and provider.pk in {configuration.primary_provider_id, configuration.fallback_provider_id}:
                form.add_error("is_enabled", "Select another provider before disabling a configured primary or fallback.")
            else:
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
    else:
        form = ProviderForm(instance=editing)
    return render(request, "ai/provider_settings.html", {
        "configuration": configuration, "providers": Provider.objects.order_by("name"),
        "form": form, "editing": editing,
    })

@login_required
@require_POST
def provider_select(request, pk, role):
    configuration = ensure_ai_configuration()
    provider = get_object_or_404(Provider, pk=pk, is_enabled=True)
    if role == "primary":
        if provider.pk == configuration.fallback_provider_id:
            messages.error(request, "Primary and fallback providers must be different. Select a different fallback first.")
            return redirect("ai_provider_settings")
        configuration.primary_provider = provider
    elif role == "fallback":
        if provider.pk == configuration.primary_provider_id:
            messages.error(request, "Primary and fallback providers must be different.")
            return redirect("ai_provider_settings")
        configuration.fallback_provider = provider
    else:
        messages.error(request, "Unknown provider role.")
        return redirect("ai_provider_settings")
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
        messages.success(request, f"Connection successful. {len(result['models'])} model identifiers returned; configured model available: {result.get('model_available', False)}.")
    else:
        messages.error(request, result["error"])
    return redirect("ai_provider_settings")

@login_required
@require_POST
def provider_clear_fallback(request):
    configuration = ensure_ai_configuration()
    configuration.fallback_provider = None
    configuration.cloud_fallback_enabled = False
    configuration.save(update_fields=["fallback_provider", "cloud_fallback_enabled", "updated_at"])
    messages.success(request, "Fallback provider removed and cloud fallback disabled.")
    return redirect("ai_provider_settings")

@login_required
@require_POST
def provider_journal_privacy_toggle(request):
    configuration = ensure_ai_configuration()
    configuration.allow_journal_context_local = request.POST.get("enabled") == "yes"
    configuration.save(update_fields=["allow_journal_context_local", "updated_at"])
    messages.success(request, "Local journal-context permission updated. Remote journal processing still requires per-request approval.")
    return redirect("ai_provider_settings")
