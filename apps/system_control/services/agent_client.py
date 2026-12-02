"""Service client for communicating with the NOVA AI local agent.

Provides methods for volume control, app launching, and screenshot capture
via authenticated HTTP requests to the local agent running at 127.0.0.1:9876.
"""

import json
import os
import logging
import urllib.request
import urllib.error

from django.conf import settings

logger = logging.getLogger("nova_agent_client")

#: Base URL for the local agent (configured via environment variables)
AGENT_BASE_URL = os.environ.get(
    "NOVA_AGENT_URL", "http://127.0.0.1:9876"
)

#: Authentication token for the local agent (read from environment)
AGENT_TOKEN = os.environ.get("NOVA_AGENT_TOKEN", "nova_agent_secret_2025")


class AuthError(Exception):
    """Raised when the agent rejects the authentication token."""


class AgentNotAvailableError(Exception):
    """Raised when the local agent is not running or reachable."""


class ConnectionError(Exception):
    """Raised when connection to the agent fails."""


def _agent_request(action, parameters=None):
    """Send a POST request to the local agent.

    Args:
        action: The action name (e.g., "volume_up")
        parameters: Optional dict of parameters

    Returns:
        dict: The JSON response from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not reachable
        ConnectionError: If connection fails
    """
    url = f"{AGENT_BASE_URL}/"
    payload = json.dumps({"token": AGENT_TOKEN, "action": action})
    if parameters:
        payload = json.dumps({"token": AGENT_TOKEN, "action": action, **parameters})

    req = urllib.request.Request(
        url,
        data=payload.encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
            if result.get("status") == "ok" or result.get("result") == "ok":
                return result
            elif result.get("error") == "unauthorized":
                raise AuthError("Agent authentication failed")
            elif result.get("status") == "not found" or result.get("result") == "unknown action":
                raise AgentNotAvailableError("Agent does not recognize the action")
            else:
                return result
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8") if e.read() else ""
        if e.code == 401 or e.code == 403:
            raise AuthError(f"Agent rejected request: {body}")
        raise ConnectionError(f"Agent returned error {e.code}: {body}")
    except urllib.error.URLError as e:
        raise AgentNotAvailableError(f"Cannot connect to agent: {e}")
    except json.JSONDecodeError as e:
        raise ConnectionError(f"Invalid JSON from agent: {e}")


def check_agent_status():
    """Check if the local agent is running and healthy.

    Returns:
        dict: Agent status information

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    result = _agent_request("volume_up")  # volume_up is a safe health check
    result["check"] = "health"
    return result


def volume_up():
    """Increase system volume.

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    return _agent_request("volume_up")


def volume_down():
    """Decrease system volume.

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    return _agent_request("volume_down")


def volume_mute():
    """Toggle system mute.

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    return _agent_request("volume_mute")


def open_app(app_name, allowed_apps=None):
    """Launch an approved application.

    Args:
        app_name: Name of the application to launch
        allowed_apps: Optional dict of allowed applications (defaults to KNOWN_APPS)

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
        ValueError: If the app is not in the allowed list
    """
    from .config import KNOWN_APPS as DEFAULT_KNOWN_APPS

    known_apps = allowed_apps or DEFAULT_KNOWN_APPS

    # security: only allow known applications
    exe_name = known_apps.get(app_name)
    if exe_name is None:
        raise ValueError(f"Application '{app_name}' is not in the allowed list")

    parameters = {"app_name": app_name}
    return _agent_request("open_app", parameters)


def open_folder(folder_path):
    """Open an approved folder.

    Args:
        folder_path: Path of the folder to open

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    return _agent_request("open_folder", {"folder_path": folder_path})


def take_screenshot(confirmed=False):
    """Request a screenshot.

    Args:
        confirmed: Whether the user has confirmed the screenshot

    Returns:
        dict: Result from the agent

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    parameters = {"confirmed": confirmed}
    return _agent_request("take_screenshot", parameters)

def get_system_info():
    """Get system information using psutil.

    Returns:
        dict: System information including CPU, RAM, Disk, OS, and Battery.

    Raises:
        AuthError: If authentication fails
        AgentNotAvailableError: If the agent is not running
        ConnectionError: If connection fails
    """
    try:
        import datetime
        import platform
        
        info = {
            'timestamp': datetime.datetime.now().isoformat(),
        }

        # CPU info
        try:
            cpu_percent = psutil.cpu_percent(interval=0.5)
            cpu_count = psutil.cpu_count()
            info['cpu'] = {
                'usage_percent': round(cpu_percent, 1),
                'core_count': cpu_count or 1,
            }
        except Exception:
            info['cpu'] = {'usage_percent': 0, 'core_count': 1}

        # RAM info
        try:
            mem = psutil.virtual_memory()
            info['ram'] = {
                'total_gb': round(mem.total / (1024.0 ** 3), 1),
                'used_gb': round(mem.used / (1024.0 ** 3), 1),
                'available_gb': round(mem.available / (1024.0 ** 3), 1),
                'usage_percent': round(mem.percent, 1),
            }
        except Exception:
            info['ram'] = {'total_gb': 0, 'used_gb': 0, 'available_gb': 0, 'usage_percent': 0}

        # Disk info
        try:
            disk = psutil.disk_usage('/')
            info['disk'] = {
                'total_gb': round(disk.total / (1024.0 ** 3), 1),
                'used_gb': round(disk.used / (1024.0 ** 3), 1),
                'free_gb': round(disk.free / (1024.0 ** 3), 1),
                'usage_percent': round(disk.percent, 1),
            }
        except Exception:
            info['disk'] = {'total_gb': 0, 'used_gb': 0, 'free_gb': 0, 'usage_percent': 0}

        # OS info
        try:
            info['os'] = {
                'name': platform.system(),
                'version': platform.version(),
                'architecture': platform.architecture()[0],
            }
        except Exception:
            info['os'] = {'name': 'Unknown', 'version': 'Unknown', 'architecture': 'Unknown'}

        # Uptime
        try:
            boot_time = psutil.boot_time()
            uptime_seconds = datetime.datetime.now().timestamp() - boot_time
            uptime_min = int(uptime_seconds / 60)
            uptime_h = int(uptime_min / 60)
            info['uptime'] = {
                'seconds': int(uptime_seconds),
                'minutes': uptime_min,
                'hours': uptime_h,
                'formatted': '{0}h {1}m'.format(uptime_h, uptime_min % 60) if uptime_h > 0 else '{0}m'.format(uptime_min),
            }
        except Exception:
            info['uptime'] = {'seconds': 0, 'minutes': 0, 'hours': 0, 'formatted': 'unknown'}

        # Battery info
        try:
            battery = psutil.sensors_battery()
            if battery is not None:
                info['battery'] = {
                    'percentage': battery.percent,
                    'charging': battery.power_plugged,
                }
            else:
                info['battery'] = {'percentage': None, 'charging': None, 'note': 'no_battery'}
        except Exception:
            info['battery'] = {'percentage': None, 'charging': None, 'note': 'error'}

        return {'status': 'ok', 'data': info}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}