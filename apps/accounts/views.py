from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
import json
import logging

from .models import APIKey, UserPreference
from apps.conversations.models import Conversation, Message
from apps.conversations.views import get_or_create_session_key, get_owned_conversations_queryset
from apps.ai_models.services import OpenRouterService, get_openrouter_service, HuggingFaceImageService
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
import json

from .models import APIKey, UserPreference
from apps.conversations.models import Conversation, Message
from apps.conversations.views import get_or_create_session_key, get_owned_conversations_queryset
from apps.ai_models.services import OpenRouterService, get_openrouter_service, HuggingFaceImageService

@csrf_exempt
def image_generate(request):
    """Generate an image from a text prompt using Hugging Face API."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        data = json.loads(request.body)
        prompt = data.get("prompt", "").strip()
        if not prompt:
            return JsonResponse({"error": "Prompt required"}, status=400)

        try:
            image_service = HuggingFaceImageService(token=os.environ.get("HF_TOKEN"))
            result = image_service.generate_image(prompt)

            if result and "image_base64" in result:
                import base64
                from django.http import HttpResponse
                import mimetypes

                # Determine MIME type
                mime_type = mimetypes.guess_type(result.get("format", "png"))[0] or "image/png"

                # Decode base64 image data
                img_data = base64.b64decode(result["image_base64"])

                # Return image as HTTP response
                return HttpResponse(img_data, content_type=mime_type)
            else:
                return JsonResponse(
                    {"error": "Failed to generate image", "details": result}, status=500
                )
        except ValueError as e:
            logger.error(f"HF token error: {e}")
            return JsonResponse({"error": str(e)}, status=400)
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return JsonResponse(
                {"error": "Image generation service unavailable"}, status=500
            )

    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

import os
from typing import List, Dict, Optional, Any

import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

logger = logging.getLogger(__name__)
from apps.voice_assistant.services.vosk_service import VoskService, get_vosk_service

# Remove @login_required from chat_api
def chat_api(request):
    """API endpoint for AI chat with OpenRouter."""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            message = data.get("message", "").strip()
            model = data.get("model", "meta-llama/llama-3.2-3b-instruct").strip()
            conversation_id = data.get("conversation_id", None)
            persona = data.get("persona", "normal")
            session_key = data.get("session_key", None)

            if not message:
                return JsonResponse({"error": "Message required"}, status=400)

            if not model:
                return JsonResponse({"error": "Model required"}, status=400)

            valid_personas = {choice[0] for choice in Conversation._meta.get_field("persona").choices}
            if persona not in valid_personas:
                persona = "normal"

            # Migrate legacy localStorage session if provided by anonymous browser
            if not request.user.is_authenticated:
                active_session_key = get_or_create_session_key(request)
                if (
                    session_key
                    and isinstance(session_key, str)
                    and session_key.startswith("nova_")
                    and len(session_key) <= 40
                    and session_key != active_session_key
                ):
                    Conversation.objects.filter(
                        user__isnull=True,
                        session_key=session_key,
                    ).update(session_key=active_session_key)
                session_key = active_session_key

            owned_conversations = get_owned_conversations_queryset(request)

            # Get existing conversation or create a brand-new one
            if conversation_id:
                try:
                    conversation = owned_conversations.get(id=conversation_id)
                except Conversation.DoesNotExist:
                    return JsonResponse(
                        {"error": "Conversation not found"}, status=404
                    )
                conversation.ai_model = model
                conversation.persona = persona
                if conversation.title == "New Conversation" or conversation.title.startswith("Chat "):
                    conversation.title = truncate_message(message)
                conversation.save()
            else:
                conversation = Conversation.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    session_key=None if request.user.is_authenticated else session_key,
                    title=truncate_message(message),
                    ai_model=model,
                    persona=persona,
                )

            # Save user message
            user_msg = Message.objects.create(
                conversation=conversation,
                role="user",
                content=message,
            )

            # Generate AI response
            service = get_openrouter_service()
            system_prompt = get_system_prompt(persona)

            # Build messages list: system prompt + recent conversation history + current user message
            messages = [{"role": "system", "content": system_prompt}]

            previous_messages = list(
                conversation.messages.filter(role__in=("user", "assistant"))
                .exclude(id=user_msg.id)
                .order_by("-timestamp", "-id")[:20]
            )
            for msg in reversed(previous_messages):
                messages.append({"role": msg.role, "content": msg.content})

            # Add the current user message
            messages.append({"role": "user", "content": message})

            response = service.generate_response(
                model_id=model,
                messages=messages,
                system_prompt="",  # Already included in messages list above
                max_tokens=2048,
                temperature=0.7,
                timeout=30,
            )

            # Save assistant response
            if response and response.strip():
                Message.objects.create(
                    conversation=conversation,
                    role="assistant",
                    content=response,
                )

                # Update conversation title if needed and bump updated_at
                if conversation.title == "New Conversation" or conversation.title.startswith("Chat "):
                    conversation.title = truncate_message(message)
                conversation.save()

                return JsonResponse(
                    {
                        "success": True,
                        "response": response,
                        "conversation_id": conversation.id,
                        "conversation_title": conversation.title,
                    }
                )
            else:
                return JsonResponse(
                    {
                        "success": False,
                        "error": "AI service returned no response",
                    },
                    status=500,
                )

        except ValueError as e:
            # API key or validation errors
            logger.error(f"OpenRouter value error: {e}")
            return JsonResponse({"error": str(e)}, status=400)
        except Exception as e:
            logger.error(f"Chat API error: {e}")
            return JsonResponse(
                {"error": "Service unavailable. Please try again."}, status=500
            )

    return JsonResponse({"error": "Method not allowed"}, status=405)


def get_system_prompt(persona: str) -> str:
    """Get system prompt based on persona."""
    prompts = {
        "normal": "You are a helpful AI assistant. Provide clear and concise answers.",
        "coding": "You are an expert programming assistant. Help with code, debugging, and technical questions. Provide code examples when appropriate.",
        "interview": "You are an interview coach. Help with interview preparation, behavioral questions, and technical interviews. Ask follow-up questions to help the user prepare.",
        "problem_solving": "You are a problem-solving expert. Help users break down complex problems into manageable steps and provide logical solutions.",
        "career_productivity": "You are a career and productivity coach. Help with time management, goal setting, career development, and productivity tips.",
    }
    return prompts.get(persona, prompts["normal"])


def build_messages(conversation, system_prompt):
    """Build messages list for OpenRouter API from conversation."""
    messages = [{"role": "system", "content": system_prompt}]

    # Add previous messages from the conversation
    for msg in conversation.messages.all()[:20]:
        if msg.role in ("user", "assistant"):
            messages.append({"role": msg.role, "content": msg.content})

    return messages


def truncate_message(message, max_length=50):
    """Truncate a message to create a conversation title."""
    if len(message) <= max_length:
        return message
    return message[:max_length - 3] + "..."


logger = logging.getLogger(__name__)


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Logged in successfully!")
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password.")
    return render(request, "accounts/login.html")


def register_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registered successfully!")
            return redirect("dashboard")
        else:
            for error in form.errors.values():
                messages.error(request, error)
    else:
        form = UserCreationForm()
    return render(request, "accounts/register.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect("dashboard")


@csrf_exempt
def voice_recognize(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        data = json.loads(request.body)
        message = data.get("message", "")
        conversation_id = data.get("conversation_id", None)
        model = data.get("model", "meta-llama/llama-3.2-3b-instruct")
        if not message:
            return JsonResponse({"error": "Message required"}, status=400)
        service = get_openrouter_service()
        response = service.generate_response(message, model=model)
        return JsonResponse({"success": True, "response": response})
    except Exception as e:
        logger.error(f"Voice recognition error: {e}")
        return JsonResponse({"error": str(e)}, status=500)