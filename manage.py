#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

# Project directory (explicit path)
PROJECT_ROOT = 'C:/Users/cbhar/OneDrive/Documents/Desktop/NOVA_AI'

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Add the project root directory to the path
sys.path.insert(0, PROJECT_ROOT)

# Add the apps directory to the path
sys.path.insert(0, os.path.join(PROJECT_ROOT, 'apps'))

try:
    from django.core.management import execute_from_command_line
except ImportError as exc:
    raise ImportError(
        "Couldn't import Django. Are you sure it's installed and "
        "available on your PYTHONPATH environment variable? Did you "
        "forget to activate a virtual environment?"
    ) from exc

if __name__ == '__main__':
    execute_from_command_line(sys.argv)