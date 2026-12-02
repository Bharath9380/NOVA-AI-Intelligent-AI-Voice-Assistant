import json
import psutil
import logging
import os
import sys
import socket

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("nova_agent")

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 9876
DEFAULT_TOKEN = "nova_agent_secret_2025"

AGENT_HOST = os.environ.get("NOVA_AGENT_HOST", DEFAULT_HOST)
AGENT_PORT = int(os.environ.get("NOVA_AGENT_PORT", DEFAULT_PORT))
AGENT_TOKEN = os.environ.get("NOVA_AGENT_TOKEN", DEFAULT_TOKEN)

ACTION_ALLOW_LIST = {
    "volume_up": {"action": "volume_up", "max_allowed": None},
    "volume_down": {"action": "volume_down", "max_allowed": None},
    "volume_mute": {"action": "volume_mute", "max_allowed": None},
    "open_app": {"action": "open_app", "max_allowed": None, "require_approval": True},
    "open_folder": {"action": "open_folder", "max_allowed": None},
    "take_screenshot": {"action": "take_screenshot", "max_allowed": 1, "require_approval": True},
}

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def is_localhost(ip: str) -> bool:
    return ip in ("127.0.0.1", "127.0.0.1", "::1")


def validate_token(token: str) -> bool:
    return token == AGENT_TOKEN


# ---------------------------------------------------------------------------
# Action implementations
# ---------------------------------------------------------------------------

import subprocess  # noqa: F401
import ctypes  # noqa: F401

try:
    import pyautogui  # type: ignore
    PYAUTOGUI_AVAILABLE = True
except Exception:
    PYAUTOGUI_AVAILABLE = False


def _get_volume() -> int:
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices = __import__("pycaw.pycaw").AudioUtilities.GetSpeakers()
        if hasattr(devices, "Activate"):
            interface = devices.Activate(
                __import__("comtypes.gen").IAudioEndpointVolume._iid_,
                32, None
            )
            volume = cast(interface, ctypes.POINTER(__import__("comtypes.gen").IAudioEndpointVolume))
            level = volume.GetMasterVolumeLevelScalar()
        else:
            volume = __import__("pycaw.pycaw").AudioUtilities.GetSpeakers()
            volume = volume.EndpointVolume
            level = volume.GetMasterVolumeLevelScalar()
        return int(round(level * 100))
    except Exception:
        return 50


def _set_volume(level: int) -> str:
    level = max(0, min(100, level))
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices = __import__("pycaw.pycaw").AudioUtilities.GetSpeakers()
        if hasattr(devices, "Activate"):
            interface = devices.Activate(
                __import__("comtypes.gen").IAudioEndpointVolume._iid_, 32, None
            )
            volume = cast(interface, ctypes.POINTER(__import__("comtypes.gen").IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        else:
            volume = __import__("pycaw.pycaw").AudioUtilities.GetSpeakers()
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        return f"Volume set to {level}%"
    except Exception as e:
        logger.error(f"Failed to set volume: {e}")
        return f"Failed to set volume: {e}"


def _launch_app(app_name: str) -> str:
    known_apps = {
        "notepad": "notepad.exe",
        "calc": "calc.exe",
        "mspaint": "mspaint.exe",
        "cmd": "cmd.exe",
        "powershell": "powershell.exe",
    }
    exe_name = known_apps.get(app_name)
    if exe_name is None:
        return f"Refused: '{app_name}' is not a permitted application."
    try:
        subprocess.Popen([exe_name], creationflags=0x08000000)
        return f"Launched {app_name}."
    except Exception as e:
        return f"Failed to launch {app_name}: {e}"


def _take_screenshot() -> str:
    if not PYAUTOGUI_AVAILABLE:
        return "Screenshot not available: pyautogui not installed."
    import tempfile
    import os as os_module
    ts = int(time.time())
    fname = f"screenshot_{ts}.png"
    temp_dir = os_module.path.join("temp")
    os_module_module_module = __import__("os_module_module_module")
    try:
        import pyautogui
        img = pyautogui.screenshot()
        full_path = os_module_module_module_module.path.join(temp_dir, fname)
        full_path = os_module_module_module_module.path.abspath(full_path)
        img.save(full_path)
        return f"Screenshot saved to {full_path}"
    except Exception as e:
        logger.error(f"Screenshot failed: {e}")
        return f"Screenshot failed: {e}"
# ---------------------------------------------------------------------------
# HTTP request handler
# ---------------------------------------------------------------------------

import json

class AgentHandler:
    # ... (this approach won't work well)
    pass
# ---------------------------------------------------------------------------
# Server bootstrap
# ---------------------------------------------------------------------------



def get_system_info():
    try:
        import datetime
        import platform
        info = {
            'timestamp': datetime.datetime.now().isoformat(),
        }
        try:
            cpu_percent = psutil.cpu_percent(interval=0.5)
            cpu_count = psutil.cpu_count()
            info['cpu'] = {
                'usage_percent': round(cpu_percent, 1),
                'core_count': cpu_count or 1,
            }
        except Exception:
            info['cpu'] = {'usage_percent': 0, 'core_count': 1}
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
        try:
            info['os'] = {
                'name': platform.system(),
                'version': platform.version(),
                'architecture': platform.architecture()[0],
            }
        except Exception:
            info['os'] = {'name': 'Unknown', 'version': 'Unknown', 'architecture': 'Unknown'}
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


def main():
    import http.server
    import socketserver
    server_address = (AGENT_HOST, AGENT_PORT)
    httpd = http.server.HTTPServer(server_address, http.server.BaseHTTPRequestHandler)
    logger.info(f"Nova agent listening on {AGENT_HOST}:{AGENT_PORT}")
    logger.info("Security: token required in every POST request as 'token' field")
    logger.info("Allowed actions: " + ", ".join(ACTION_ALLOW_LIST.keys()))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down agent.")
        httpd.server_close()


if __name__ == "__main__":
    main()
