from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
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
                messages.success(request, "Provider saved. It remains disabled until you enable it in the provider list. Credentials are stored encrypted.")
                return redirect("ai_provider_settings")
    else:
        form = ProviderForm(instance=editing)
    return render(request, "ai/provider_settings.html", {
        "configuration": configuration,
        "providers": Provider.objects.order_by("name"),
        "enabled_provider": Provider.objects.filter(is_enabled=True).first(),
        "form": form,
        "editing": editing,
    })


@login_required
@require_POST
def provider_toggle_enabled(request, pk):
    ensure_ai_configuration()
    with transaction.atomic():
        # Lock rows in a stable order so concurrent enable requests cannot race.
        providers = list(Provider.objects.select_for_update().order_by("pk"))
        provider = next((item for item in providers if item.pk == pk), None)
        if provider is None:
            messages.error(request, "Provider not found.")
            return redirect("ai_provider_settings")
        if provider.is_enabled:
            provider.is_enabled = False
            provider.save(update_fields=["is_enabled", "updated_at"])
            message = f"{provider.name} disabled. AI requests will be unavailable until a provider is enabled."
        else:
            Provider.objects.exclude(pk=provider.pk).filter(is_enabled=True).update(is_enabled=False)
            provider.is_enabled = True
            provider.save(update_fields=["is_enabled", "updated_at"])
            message = f"{provider.name} enabled. All other providers have been disabled."
    messages.success(request, message)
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
def provider_journal_privacy_toggle(request):
    configuration = ensure_ai_configuration()
    configuration.allow_journal_context_local = request.POST.get("enabled") == "yes"
    configuration.save(update_fields=["allow_journal_context_local", "updated_at"])
    messages.success(request, "Local journal-context permission updated. Remote journal processing still requires per-request approval.")
    return redirect("ai_provider_settings")
