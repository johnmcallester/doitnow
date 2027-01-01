import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import ChatMessage, Conversation
from .services import SYSTEM_PROMPT, analyst_context, stream_chat
from .providers import ensure_ai_configuration, get_enabled_provider


def _provider_display_context():
    ensure_ai_configuration()
    provider = get_enabled_provider()
    return {
        "model": provider.model if provider else "No model enabled",
        "provider": provider.name if provider else "No provider enabled",
        "remote": bool(provider and provider.provider_type != "ollama"),
    }


@login_required
def conversation_list(request):
    query = request.GET.get("q", "").strip()[:160]
    conversations = Conversation.objects.filter(owner=request.user).annotate(message_count=Count("messages", distinct=True))
    if query:
        conversations = conversations.filter(
            Q(title__icontains=query) | Q(messages__content__icontains=query)
        ).distinct()
    return render(request, "ai/conversation_list.html", {
        "conversations": conversations,
        "query": query,
        "result_count": conversations.count(),
        **_provider_display_context(),
    })


@login_required
@require_POST
def conversation_create(request):
    conversation = Conversation.objects.create(owner=request.user)
    return redirect("ai_conversation", pk=conversation.pk)


@login_required
def conversation_detail(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    return render(request, "ai/conversation_detail.html", {
        "conversation": conversation,
        "chat_messages": conversation.messages.all(),
        **_provider_display_context(),
    })


@login_required
@require_POST
def conversation_rename(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    title = request.POST.get("title", "").strip()
    if not title:
        messages.error(request, "A conversation title cannot be empty.")
    elif len(title) > 160:
        messages.error(request, "Conversation titles must be 160 characters or fewer.")
    else:
        conversation.title = title
        conversation.save(update_fields=["title", "updated_at"])
        messages.success(request, "Conversation renamed.")
    return redirect("ai_conversations")


@login_required
@require_POST
def conversation_delete(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    conversation.delete()
    messages.success(request, "Conversation and its messages deleted.")
    return redirect("ai_conversations")


@login_required
@require_POST
def conversation_toggle_pin(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    conversation.is_pinned = not conversation.is_pinned
    conversation.save(update_fields=["is_pinned"])
    messages.success(request, "Conversation pinned." if conversation.is_pinned else "Conversation unpinned.")
    return redirect("ai_conversations")


@login_required
def conversation_stream(request, pk):
    conversation = get_object_or_404(Conversation, pk=pk, owner=request.user)
    if request.method != "POST":
        return JsonResponse({"error": "POST required."}, status=405)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"error": "Invalid request body."}, status=400)
    if not isinstance(body, dict) or not isinstance(body.get("message"), str):
        return JsonResponse({"error": "A string message is required."}, status=400)
    prompt = body["message"].strip()
    if not prompt or len(prompt) > 12000:
        return JsonResponse({"error": "Message must contain 1–12,000 characters."}, status=400)
    user_message = ChatMessage.objects.create(conversation=conversation, role=ChatMessage.Role.USER, content=prompt)
    if conversation.title == "New conversation":
        conversation.title = prompt[:70]
    conversation.updated_at = timezone.now()
    conversation.save(update_fields=["title", "updated_at"])
    history = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in conversation.messages.exclude(pk=user_message.pk).order_by("-created_at")[:20][::-1]:
        history.append({"role": item.role, "content": item.content})
    history.append({"role": "user", "content": prompt})

    def generate():
        answer_parts = []
        try:
            for event in stream_chat(history, operation="general_chat"):
                if "token" in event:
                    answer_parts.append(event["token"])
                yield "data: " + json.dumps(event) + "\n\n"
            answer = "".join(answer_parts).strip()
            if answer:
                ChatMessage.objects.create(conversation=conversation, role=ChatMessage.Role.ASSISTANT, content=answer)
                conversation.updated_at = timezone.now()
                conversation.save(update_fields=["updated_at"])
            yield "data: " + json.dumps({"done": True}) + "\n\n"
        except Exception as exc:
            error = str(exc) if isinstance(exc, RuntimeError) else "AI request failed. Check the selected provider and application logs."
            yield "data: " + json.dumps({"error": error}) + "\n\n"
        yield "data: [DONE]\n\n"

    response = StreamingHttpResponse(generate(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


@login_required
def analyst(request):
    return render(request, "ai/analyst.html", _provider_display_context())


@login_required
def analyst_stream(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required."}, status=405)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"error": "Invalid request body."}, status=400)
    if not isinstance(body, dict) or not isinstance(body.get("message"), str):
        return JsonResponse({"error": "A string question is required."}, status=400)
    prompt = body["message"].strip()
    if not prompt or len(prompt) > 8000:
        return JsonResponse({"error": "Question must contain 1–8,000 characters."}, status=400)
    include_journal = body.get("include_journal", False)
    approve_remote_journal = body.get("approve_remote_journal", False)
    if not isinstance(include_journal, bool) or not isinstance(approve_remote_journal, bool):
        return JsonResponse({"error": "Journal privacy options must be boolean values."}, status=400)
    try:
        context = analyst_context(include_journal=include_journal)
    except PermissionError as exc:
        return JsonResponse({"error": str(exc)}, status=403)
    messages_payload = [{"role": "system", "content": SYSTEM_PROMPT + "\n\n" + context}, {"role": "user", "content": prompt}]
    operation = "journal_analysis" if include_journal else "goal_analysis"

    def generate():
        try:
            for event in stream_chat(messages_payload, operation=operation, approval_granted=approve_remote_journal):
                yield "data: " + json.dumps(event) + "\n\n"
            yield "data: " + json.dumps({"done": True}) + "\n\n"
        except Exception as exc:
            error = str(exc) if isinstance(exc, RuntimeError) else "AI request failed. Check the selected provider and application logs."
            yield "data: " + json.dumps({"error": error}) + "\n\n"
        yield "data: [DONE]\n\n"

    response = StreamingHttpResponse(generate(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
