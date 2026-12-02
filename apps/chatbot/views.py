from django.shortcuts import render

from apps.conversations.views import (
    get_or_create_session_key,
    get_owned_conversations_queryset,
)


def new_chat(request, conversation_id=None):
    if not request.user.is_authenticated:
        get_or_create_session_key(request)

    raw_id = conversation_id or request.GET.get('conversation_id')
    initial_conversation_id = None
    if raw_id is not None and str(raw_id).isdigit():
        if get_owned_conversations_queryset(request).filter(id=int(raw_id)).exists():
            initial_conversation_id = int(raw_id)

    return render(
        request,
        "chatbot/new_chat.html",
        {"initial_conversation_id": initial_conversation_id},
    )
