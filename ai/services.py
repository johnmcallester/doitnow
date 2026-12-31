import json
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from django.conf import settings
from goals.models import Goal
from execution.models import AccountabilityEvent, ProgressRecord

SYSTEM_PROMPT = ("You are the DO IT NOW execution analyst. Be direct, precise, and evidence-led. "
    "Distinguish recorded facts from hypotheses. Do not invent progress or claim to have changed application data. "
    "You may recommend actions, but users must make changes through the application.")


def analyst_context():
    goals = Goal.objects.select_related("plan").exclude(status=Goal.Status.ARCHIVED).order_by("priority", "deadline")[:80]
    lines = ["CURRENT GOAL AND EXECUTION CONTEXT (journal entries are deliberately excluded):"]
    for goal in goals:
        lines.append(f"- [{goal.plan.year}/{goal.category}/{goal.status}] {goal.title}; type={goal.goal_type}; progress={goal.progress_percent}%; deadline={goal.deadline or 'none'}; current={goal.current_value}; target={goal.target}.")
        for record in goal.progress_records.order_by("-recorded_at")[:3]:
            lines.append(f"  Progress update {record.recorded_at.isoformat()}: {record.value}; note={record.note[:240]}")
    open_events = AccountabilityEvent.objects.exclude(status=AccountabilityEvent.Status.RESOLVED).select_related("goal")[:30]
    for event in open_events:
        lines.append(f"- ACCOUNTABILITY [{event.get_kind_display()}] {event.goal.title}: {event.detail}")
    return "\n".join(lines)


def _endpoint():
    base = getattr(settings, "DOITNOW_OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"} or parsed.username or parsed.password or not parsed.port:
        raise ValueError("The initial local AI adapter only permits an HTTP loopback Ollama endpoint.")
    if parsed.path not in {"", "/v1"} or parsed.query or parsed.fragment:
        raise ValueError("Configure the Ollama base URL as http://127.0.0.1:11434/v1.")
    if parsed.path == "":
        base += "/v1"
    return base + "/chat/completions"


def stream_chat(messages):
    payload = {"model": settings.DOITNOW_OLLAMA_MODEL, "messages": messages, "stream": True, "temperature": 0.4}
    request = urllib.request.Request(_endpoint(), data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            for raw in response:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    content = chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                except (ValueError, IndexError, AttributeError):
                    continue
                if content:
                    yield content
    except urllib.error.URLError as exc:
        raise RuntimeError("Ollama is unavailable. Confirm that the local Ollama service is running and the configured model is installed.") from exc
