import json

from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Conversation


def get_or_create_session_key(request):
    """Return the active Django session key, creating a session if needed."""
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_owned_conversations_queryset(request):
    """
    Scope conversations to the authenticated user, or to the active
    anonymous Django session for local single-user usage.
    """
    if request.user.is_authenticated:
        return Conversation.objects.filter(user=request.user)
    session_key = get_or_create_session_key(request)
    return Conversation.objects.filter(user__isnull=True, session_key=session_key)


@require_http_methods(['POST'])
def conversation_claim_session(request):
    """
    Adopt legacy client-side 'nova_*' localStorage session conversations into
    the active server-side Django session for anonymous users.
    """
    if request.user.is_authenticated:
        return JsonResponse({'success': True, 'migrated': 0})
    try:
        data = json.loads(request.body)
        legacy_key = (data.get('legacy_session_key') or '').strip()
        if not legacy_key or not legacy_key.startswith('nova_') or len(legacy_key) > 40:
            return JsonResponse({'success': True, 'migrated': 0})

        current_key = get_or_create_session_key(request)
        if legacy_key == current_key:
            return JsonResponse({'success': True, 'migrated': 0})

        migrated = Conversation.objects.filter(
            user__isnull=True,
            session_key=legacy_key,
        ).update(session_key=current_key)
        return JsonResponse({'success': True, 'migrated': migrated})
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception:
        return JsonResponse({'error': 'Failed to sync session'}, status=500)


@require_http_methods(['POST'])
def conversation_rename(request):
    try:
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id')
        new_title = data.get('title', '').strip()
        if not conversation_id:
            return JsonResponse({'error': 'Conversation ID required'}, status=400)
        if not new_title:
            return JsonResponse({'error': 'Title required'}, status=400)
        if len(new_title) > 200:
            return JsonResponse({'error': 'Title too long (max 200 characters)'}, status=400)
        conversation = get_object_or_404(
            get_owned_conversations_queryset(request),
            id=conversation_id,
        )
        conversation.title = new_title
        conversation.save()
        return JsonResponse({
            'success': True,
            'conversation_id': conversation.id,
            'title': conversation.title,
        })
    except Http404:
        return JsonResponse({'error': 'Conversation not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception:
        return JsonResponse({'error': 'Failed to rename conversation'}, status=500)


@require_http_methods(['POST'])
def conversation_delete(request):
    try:
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id')
        if not conversation_id:
            return JsonResponse({'error': 'Conversation ID required'}, status=400)
        conversation = get_object_or_404(
            get_owned_conversations_queryset(request),
            id=conversation_id,
        )
        conversation.delete()
        return JsonResponse({'success': True})
    except Http404:
        return JsonResponse({'error': 'Conversation not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception:
        return JsonResponse({'error': 'Failed to delete conversation'}, status=500)


@require_http_methods(['POST'])
def conversation_pin(request):
    try:
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id')
        is_pinned = bool(data.get('is_pinned', False))
        if not conversation_id:
            return JsonResponse({'error': 'Conversation ID required'}, status=400)
        conversation = get_object_or_404(
            get_owned_conversations_queryset(request),
            id=conversation_id,
        )
        conversation.is_pinned = is_pinned
        conversation.save()
        return JsonResponse({'success': True, 'is_pinned': conversation.is_pinned})
    except Http404:
        return JsonResponse({'error': 'Conversation not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception:
        return JsonResponse({'error': 'Failed to update pin status'}, status=500)


def conversations_list(request):
    conversations = get_owned_conversations_queryset(request).order_by('-is_pinned', '-updated_at')
    conv_data = []
    for conv in conversations:
        latest_message = conv.messages.order_by('-timestamp', '-id').first()
        preview = ''
        if latest_message:
            preview = (
                latest_message.content[:60] + '...'
                if len(latest_message.content) > 60
                else latest_message.content
            )
        conv_data.append({
            'conversation': conv,
            'latest_message': preview,
            'latest_role': latest_message.role if latest_message else None,
            'updated': conv.updated_at,
            'is_pinned': conv.is_pinned,
            'message_count': conv.messages.count(),
        })

    selected_id = request.GET.get('conversation_id')
    if selected_id and selected_id.isdigit():
        selected_conversation_id = int(selected_id)
    elif conv_data:
        selected_conversation_id = conv_data[0]['conversation'].id
    else:
        selected_conversation_id = None

    return render(
        request,
        'conversations/list.html',
        {
            'conversations': conv_data,
            'selected_conversation_id': selected_conversation_id,
        },
    )


@require_http_methods(['GET'])
def conversation_history(request, conversation_id):
    try:
        conversation = get_object_or_404(
            get_owned_conversations_queryset(request),
            id=conversation_id,
        )
        msgs = conversation.messages.order_by('timestamp', 'id').values(
            'id', 'role', 'content', 'timestamp'
        )
        messages_list = [
            {
                'id': msg['id'],
                'role': msg['role'],
                'content': msg['content'],
                'timestamp': (
                    msg['timestamp'].isoformat()
                    if hasattr(msg['timestamp'], 'isoformat')
                    else str(msg['timestamp'])
                ),
            }
            for msg in msgs
        ]
        return JsonResponse({
            'success': True,
            'conversation_id': conversation.id,
            'conversation_title': conversation.title,
            'ai_model': conversation.ai_model,
            'persona': conversation.persona,
            'is_pinned': conversation.is_pinned,
            'updated_at': conversation.updated_at.isoformat(),
            'messages': messages_list,
        })
    except Http404:
        return JsonResponse({'error': 'Conversation not found'}, status=404)
    except Exception:
        return JsonResponse({'error': 'Failed to load conversation history'}, status=500)
