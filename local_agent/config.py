# Nova Agent Configuration
# 
# Copy this file to .env or set these as environment variables before running the agent.
#
# Security: Keep the agent token secret. Do not share it or commit it to version control.
# The agent binds to 127.0.0.1 only and should never be exposed to the local network.

# Agent binding host (IP address only - bind to localhost for security)
AGENT_HOST = "127.0.0.1"

# Agent binding port (choose a port that's not used by other services)
AGENT_PORT = 9876

# Authentication token (must match the token sent in POST requests)
# Generate a secure random token and keep this secret
AGENT_TOKEN = "nova_agent_secret_2025"

# Action allow-list definitions are in agent.py ACTION_ALLOW_LIST
# Do not add actions that involve arbitrary shell execution or power commands

# Logging configuration
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# Temporary directory for screenshots (relative to agent startup directory)
SCREENSHOT_DIR = "temp"

# Known applications for the open_app action
# Only these applications can be launched via the open_app action
KNOWN_APPS = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "mspaint": "mspaint.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
}