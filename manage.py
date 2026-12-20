#!/usr/bin/env python
"""Comandos de Django (makemigrations, createsuperuser, ...)."""
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "streamkit.web.django_settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
