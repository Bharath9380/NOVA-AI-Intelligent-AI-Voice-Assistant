"""Django views for system control functionality.

Provides authenticated endpoints for interacting with the local agent,
with proper CSRF protection, validation, and database logging.
"""
import json
import logging
from datetime import datetime
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

logger = logging.getLogger("nova_system_control")

from .models import SystemControlLog, VolumeLevel, ScreenshotHistory
from .services.agent_client import (
    check_agent_status,
    volume_up,
    volume_down,
    volume_mute,
    open_app,
    open_folder,
    take_screenshot,
    AuthError,
    AgentNotAvailableError,
)

# Helper: Log action to database
def _log_action(user, action_type: str, success: bool, details: dict = None):
    try:
        from .models import SystemControlLog
        SystemControlLog.objects.create(
            user=user,
            action_type=action_type,
            action_success=success,
            action_details=details or {},
        )
    except Exception as e:
        logger.error(f"Failed to log system control action: {e}")

def _log_volume(user, volume_level: int, success: bool):
    try:
        from .models import VolumeLevel
        if success:
            VolumeLevel.objects.create(user=user, volume_level=volume_level)
    except Exception as e:
        logger.error(f"Failed to log volume level: {e}")

def _log_screenshot(user, file_path: str, success: bool, area_captured: dict = None):
    try:
        from .models import ScreenshotHistory
        if success:
            ScreenshotHistory.objects.create(
                user=user,
                file_path=file_path,
                filename=file_path.split("/")[-1] if "/" in file_path else file_path,
                area_captured=area_captured or {},
            )
    except Exception as e:
        logger.error(f"Failed to log screenshot: {e}")


# View: Agent health check
@login_required
@require_http_methods(["GET"])
def agent_status(request):
    try:
        status = check_agent_status()
        return JsonResponse(
            {
                "status": "ok",
                "agent": status,
                "agent_url": settings.AGENT_BASE_URL,
                "timestamp": datetime.now().isoformat(),
            }
        )
    except AuthError as e:
        return JsonResponse({"status": "auth_error", "error": str(e)}, status=401)
    except AgentNotAvailableError:
        return JsonResponse(
            {"status": "agent_unavailable", "error": "Local agent is not running"},
            status=503,
        )
    except Exception as e:
        logger.error(f"Unexpected error checking agent status: {e}")
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Volume up
@login_required
@require_http_methods(["POST"])
def volume_up(request):
    try:
        result = volume_up()
        success = result.get("result") == "ok" or result.get("status") == "ok"
        volume_level = result.get("volume_level", 0)
        _log_volume(request.user, volume_level, success)
        _log_action(request.user, "volume_up", success, {"volume_level": volume_level})
        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "volume_up",
                    "volume_level": volume_level,
                    "message": result.get("result", "Volume increased"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "volume_up", "error": result.get("error")},
                status=400,
            )
    except AuthError as e:
        return JsonResponse({"status": "auth_error", "error": str(e)}, status=401)
    except Exception as e:
        logger.error(f"Error in volume_up: {e}")
        _log_action(request.user, "volume_up", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Volume down
@login_required
@require_http_methods(["POST"])
def volume_down(request):
    try:
        result = volume_down()
        success = result.get("result") == "ok" or result.get("status") == "ok"
        volume_level = result.get("volume_level", 0)
        _log_volume(request.user, volume_level, success)
        _log_action(request.user, "volume_down", success, {"volume_level": volume_level})
        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "volume_down",
                    "volume_level": volume_level,
                    "message": result.get("result", "Volume decreased"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "volume_down", "error": result.get("error")},
                status=400,
            )
    except AuthError as e:
        return JsonResponse({"status": "auth_error", "error": str(e)}, status=401)
    except Exception as e:
        logger.error(f"Error in volume_down: {e}")
        _log_action(request.user, "volume_down", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Volume mute
@login_required
@require_http_methods(["POST"])
def volume_mute(request):
    try:
        result = volume_mute()
        success = "unmuted" in result.get("result", "").lower() or "muted" in result.get(
            "result", ""
        ).lower()
        _log_action(request.user, "volume_mute", success, {"result": result.get("result", "")})
        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "volume_mute",
                    "message": result.get("result", "Mute toggled"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "volume_mute", "error": result.get("error")},
                status=400,
            )
    except AuthError as e:
        return JsonResponse({"status": "auth_error", "error": str(e)}, status=401)
    except Exception as e:
        logger.error(f"Error in volume_mute: {e}")
        _log_action(request.user, "volume_mute", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Open application
@login_required
@require_http_methods(["POST"])
def open_app(request):
    try:
        data = json.loads(request.body) if request.body else {}
        app_name = data.get("app_name", "")

        if not app_name:
            _log_action(request.user, "open_app", False, {"error": "No app_name provided"})
            return JsonResponse(
                {"status": "failed", "action": "open_app", "error": "app_name is required"},
                status=400,
            )

        result = open_app(app_name)
        success = "launched" in result.get("result", "").lower() or "refused" not in result.get(
            "result", ""
        ).lower()

        _log_action(request.user, "open_app", success, {"app_name": app_name, "result": result.get("result", "")})

        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "open_app",
                    "app_name": app_name,
                    "message": result.get("result", f"Launched {app_name}"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "open_app", "app_name": app_name, "error": result.get("error")},
                status=400,
            )
    except ValueError as e:
        _log_action(request.user, "open_app", False, {"error": str(e)})
        return JsonResponse({"status": "validation_error", "error": str(e)}, status=400)
    except AuthError as e:
        return JsonResponse({"status": "auth_error", "error": str(e)}, status=401)
    except AgentNotAvailableError as e:
        _log_action(request.user, "open_app", False, {"error": str(e)})
        return JsonResponse({"status": "agent_unavailable", "error": str(e)}, status=503)
    except Exception as e:
        logger.error(f"Error in open_app: {e}")
        _log_action(request.user, "open_app", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Open folder
@login_required
@require_http_methods(["POST"])
def open_folder(request):
    try:
        data = json.loads(request.body) if request.body else {}
        folder_path = data.get("folder_path", "")

        if not folder_path:
            _log_action(request.user, "open_folder", False, {"error": "No folder_path provided"})
            return JsonResponse(
                {"status": "failed", "action": "open_folder", "error": "folder_path is required"},
                status=400,
            )

        result = open_folder(folder_path)
        success = "succeeded" in result.get("result", "").lower() or "opened" in result.get(
            "result", ""
        ).lower()

        _log_action(request.user, "open_folder", success, {"folder_path": folder_path, "result": result.get("result", "")})

        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "open_folder",
                    "folder_path": folder_path,
                    "message": result.get("result", f"Opened folder: {folder_path}"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "open_folder", "folder_path": folder_path, "error": result.get("error")},
                status=400,
            )
    except Exception as e:
        logger.error(f"Error in open_folder: {e}")
        _log_action(request.user, "open_folder", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)


# View: Take screenshot (requires confirmation)
@login_required
@require_http_methods(["POST"])
def take_screenshot(request):
    try:
        data = json.loads(request.body) if request.body else {}
        confirmed = data.get("confirmed", False)

        if not confirmed:
            _log_action(request.user, "take_screenshot", False, {"error": "User did not confirm"})
            return JsonResponse(
                {
                    "status": "pending",
                    "action": "take_screenshot",
                    "message": "Screenshot confirmation required. Set 'confirmed': true to proceed.",
                }
            )

        result = take_screenshot(confirmed=True)
        success = "screenshot" in result.get("result", "").lower()

        area_captured = result.get("details", {}).get("area_captured", None)
        file_path = result.get("result", "").replace("Screenshot saved to ", "") if success else None
        _log_screenshot(request.user, file_path, success, area_captured)
        _log_action(
            request.user,
            "take_screenshot",
            success,
            {"result": result.get("result", ""), "area_captured": area_captured},
        )

        if success:
            return JsonResponse(
                {
                    "status": "success",
                    "action": "take_screenshot",
                    "file_path": file_path,
                    "message": result.get("result", "Screenshot captured"),
                }
            )
        else:
            return JsonResponse(
                {"status": "failed", "action": "take_screenshot", "error": result.get("error")},
                status=400,
            )
    except Exception as e:
        logger.error(f"Error in take_screenshot: {e}")
        _log_action(request.user, "take_screenshot", False, {"error": str(e)})
        return JsonResponse({"status": "error", "error": str(e)}, status=500)