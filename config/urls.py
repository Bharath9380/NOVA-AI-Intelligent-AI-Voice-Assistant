"""config URL Configuration"""

from django.contrib import admin
from django.urls import path

from apps.dashboard.views import dashboard_index, GenerateImageView, generate_image_ajax
from apps.accounts.views import login_view, register_view, chat_api
from apps.chatbot.views import new_chat
from apps.conversations.views import (
    conversations_list,
    conversation_rename,
    conversation_delete,
    conversation_pin,
    conversation_history,
    conversation_claim_session,
)
from apps.settings_app.views import settings_page

from apps.system_control.views import (
    agent_status,
    volume_up,
    volume_down,
    volume_mute,
    open_app,
    open_folder,
    take_screenshot,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # Main pages
    path("", dashboard_index, name="dashboard"),
    path("chat/new/", new_chat, name="new_chat"),
    path("chat/<int:conversation_id>/", new_chat, name="chat_detail"),
    path("conversations/", conversations_list, name="conversations"),
    path("conversation/rename/", conversation_rename, name="conversation_rename"),
    path("conversation/delete/", conversation_delete, name="conversation_delete"),
    path("conversation/pin/", conversation_pin, name="conversation_pin"),
    path("conversation/history/<int:conversation_id>/", conversation_history, name="conversation_history"),
    path("conversation/claim-session/", conversation_claim_session, name="conversation_claim_session"),
    path("settings/", settings_page, name="settings"),

    # Accounts
    path("accounts/login/", login_view, name="login"),
    path("accounts/register/", register_view, name="register"),
    path("accounts/chat-api/", chat_api, name="chat_api"),

    # System control
    path("system_control/agent_status/", agent_status, name="agent_status"),
    path("system_control/volume_up/", volume_up, name="volume_up"),
    path("system_control/volume_down/", volume_down, name="volume_down"),
    path("system_control/volume_mute/", volume_mute, name="volume_mute"),
    path("system_control/open_app/", open_app, name="open_app"),
    path("system_control/open_folder/", open_folder, name="open_folder"),
    path("system_control/take_screenshot/", take_screenshot, name="take_screenshot"),

    # Existing settings sub-pages
    path("settings/appearance/", lambda r: None, name="appearance"),
    path("settings/voice/", lambda r: None, name="voice"),
    path("settings/ai/", lambda r: None, name="ai"),
    path("settings/persona/", lambda r: None, name="persona"),
    path("settings/memory/", lambda r: None, name="memory"),
    path("settings/security/", lambda r: None, name="security"),

    # AI Image Generation
    path("ai-image/generate/", GenerateImageView.as_view(), name="generate_image"),
    path("api/generate-image/", generate_image_ajax, name="generate_image_ajax"),
]