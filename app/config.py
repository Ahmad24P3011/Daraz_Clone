"""
config.py — Central place for application settings.

All secret or machine-specific values (passwords, keys) live in the .env file,
which is NOT committed to git. This module reads them so the rest of the app
can simply use Config.SOME_VALUE.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# Read the .env file (if present) and put its values into the environment.
load_dotenv()


class Config:
    """Settings used by Flask and by our database helper."""

    # Used by Flask to sign session cookies and by Flask-WTF for CSRF tokens.
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-insecure-key")

    # MySQL connection settings.
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))  # port must be a number
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "daraz_clone")

    # ---------- Session cookie security (Stage 8) ----------
    # JavaScript in the page can't read the session cookie (blocks cookie theft via XSS).
    SESSION_COOKIE_HTTPONLY = True
    # The cookie isn't sent on cross-site POSTs (a second layer against CSRF).
    SESSION_COOKIE_SAMESITE = "Lax"
    # SESSION_COOKIE_SECURE should be True in production (HTTPS).
    # Kept False for local http://localhost development.
    SESSION_COOKIE_SECURE = False
    # A login lasts at most 24 hours (the session is marked permanent at login).
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    # A form's CSRF token is valid for one hour; older forms must be reloaded.
    WTF_CSRF_TIME_LIMIT = 3600
