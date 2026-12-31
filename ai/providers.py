import ipaddress
import json
import logging
import socket
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from .models import AIConfiguration, Provider

logger = logging.getLogger(__name__)

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def _open_without_redirects(request, timeout):
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect).open(request, timeout=timeout)
SENSITIVE_OPERATIONS = {"journal_analysis", "personal_assessment", "periodic_review"}
AUTO_FALLBACK_OPERATIONS = {"general_chat", "goal_analysis"}


def operation_requires_approval(operation, fallback_provider):
    return operation in SENSITIVE_OPERATIONS and fallback_provider.provider_type != Provider.ProviderType.OLLAMA


def validate_provider_url(provider_type, base_url, resolve_dns=True):
    parsed = urlsplit(base_url.strip().rstrip("/"))
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Provider URL must not contain credentials, query parameters, or fragments.")
    if provider_type == Provider.ProviderType.OLLAMA:
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"} or not parsed.port or parsed.path not in {"", "/v1"}:
            raise ValueError("Ollama must use a loopback HTTP URL, for example http://127.0.0.1:11434/v1.")
        return
    if parsed.scheme != "https" or not parsed.hostname or parsed.path not in {"", "/v1"}:
        raise ValueError("OpenAI-compatible remote providers must use HTTPS and a /v1 base path.")
    try:
        literal = ipaddress.ip_address(parsed.hostname)
        addresses = [literal]
    except ValueError:
        if not resolve_dns:
            addresses = []
        else:
            try:
                addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)]
            except OSError as exc:
                raise ValueError("Provider hostname could not be resolved for SSRF validation.") from exc
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Provider URL resolves to a non-public address and is blocked by SSRF protection.")


def ensure_ai_configuration():
    provider, _ = Provider.objects.get_or_create(
        name="Local Ollama",
        defaults={"provider_type": Provider.ProviderType.OLLAMA,
                  "base_url": settings.DOITNOW_OLLAMA_BASE_URL,
                  "model": settings.DOITNOW_OLLAMA_MODEL, "is_enabled": True},
    )
    configuration, _ = AIConfiguration.objects.get_or_create(pk=1, defaults={"primary_provider": provider})
    if configuration.primary_provider_id is None:
        configuration.primary_provider = provider
        configuration.save(update_fields=["primary_provider", "updated_at"])
    return configuration


def _auth_headers(provider):
    headers = {"Content-Type": "application/json"}
    key = provider.get_api_key()
    if key:
        headers["Authorization"] = "Bearer " + key
    return headers


def test_provider_connection(provider):
    try:
        validate_provider_url(provider.provider_type, provider.base_url)
    except ValueError as exc:
        return {"ok": False, "models": [], "error": str(exc)}
    url = provider.base_url.rstrip("/")
    if not url.endswith("/v1"):
        url += "/v1"
    try:
        request = urllib.request.Request(url + "/models", headers=_auth_headers(provider), method="GET")
        with _open_without_redirects(request, timeout=10) as response:
            payload = json.loads(response.read(1024 * 1024).decode("utf-8"))
        models = [item.get("id") for item in payload.get("data", []) if item.get("id")]
        return {"ok": True, "models": models[:50], "model_available": provider.model in models}
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, ImproperlyConfigured) as exc:
        logger.warning("LLM provider connection test failed. provider_id=%s error_type=%s", provider.pk, type(exc).__name__)
        return {"ok": False, "models": [], "error": "Connection failed. Check the endpoint, credentials, model service, and network policy."}


def _provider_stream(provider, messages):
    try:
        validate_provider_url(provider.provider_type, provider.base_url)
    except ValueError as exc:
        raise RuntimeError("Provider endpoint failed URL or network security validation.") from exc
    base = provider.base_url.rstrip("/")
    if not base.endswith("/v1"):
        base += "/v1"
    payload = {"model": provider.model, "messages": messages, "stream": provider.supports_streaming, "temperature": 0.4}
    try:
        headers = _auth_headers(provider)
    except ImproperlyConfigured as exc:
        raise RuntimeError("Provider credentials could not be decrypted. Verify the credential encryption key.") from exc
    request = urllib.request.Request(base + "/chat/completions", data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with _open_without_redirects(request, timeout=120) as response:
            if not provider.supports_streaming:
                result = json.loads(response.read().decode("utf-8"))
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                if content:
                    yield content
                return
            for raw in response:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    content = json.loads(data).get("choices", [{}])[0].get("delta", {}).get("content", "")
                except (ValueError, IndexError, AttributeError):
                    continue
                if content:
                    yield content
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise RuntimeError("The selected LLM provider is unavailable or returned an invalid response.") from exc


def stream_chat(messages, *, operation="general_chat", approval_granted=False):
    if operation not in AUTO_FALLBACK_OPERATIONS and operation not in SENSITIVE_OPERATIONS:
        raise RuntimeError("LLM processing is not enabled for this operation.")
    configuration = ensure_ai_configuration()
    primary = configuration.primary_provider
    if primary is None or not primary.is_enabled:
        raise RuntimeError("No enabled primary LLM provider is configured.")
    if operation_requires_approval(operation, primary) and not approval_granted:
        raise RuntimeError("This operation requires your explicit approval before sending its context to a remote provider.")
    emitted = False
    yield {"provider": primary.name, "remote": primary.provider_type != Provider.ProviderType.OLLAMA, "fallback": False}
    try:
        for token in _provider_stream(primary, messages):
            emitted = True
            yield {"token": token}
        return
    except RuntimeError:
        logger.warning("LLM primary provider failed. operation=%s primary_id=%s", operation, primary.pk)
        if emitted:
            raise RuntimeError("The primary provider stream was interrupted. Retry the request; automatic fallback was not attempted after partial output.")
    fallback = configuration.fallback_provider
    if fallback is None or not fallback.is_enabled:
        raise RuntimeError("The primary provider failed and no enabled fallback provider is configured.")
    if operation_requires_approval(operation, fallback) and not approval_granted:
        raise RuntimeError("This operation requires your explicit approval before sending its context to a remote provider.")
    if operation not in AUTO_FALLBACK_OPERATIONS and operation not in SENSITIVE_OPERATIONS:
        raise RuntimeError("Automatic fallback is not permitted for this operation.")
    if fallback.provider_type != Provider.ProviderType.OLLAMA and not configuration.cloud_fallback_enabled:
        raise RuntimeError("Cloud fallback is disabled. Enable it in Settings or retry with the primary provider.")
    logger.warning("LLM fallback selected after primary failure. operation=%s primary_id=%s fallback_id=%s", operation, primary.pk, fallback.pk)
    yield {"provider": fallback.name, "remote": fallback.provider_type != Provider.ProviderType.OLLAMA, "fallback": True}
    try:
        for token in _provider_stream(fallback, messages):
            yield {"token": token}
    except RuntimeError as exc:
        raise RuntimeError("Both the primary and fallback LLM requests failed. Your message remains saved for retry.") from exc
