"""
seed_admin.py — Create the default admin account.

Run from the project folder with the venv active:
    python database/seed_admin.py

It reuses the app's own helper functions, so the password is hashed with
exactly the same bcrypt setup the live app uses for login.
"""

import os
import sys

# This file lives in database/, but the app/ package is one folder up.
# Add the project folder to Python's import path so "import app" works.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.auth import create_user, get_user_by_email  # noqa: E402 (import after path setup)

ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@daraz.local"
ADMIN_PASSWORD = "admin123"


def seed_admin():
    """Insert the admin user unless one with the same email already exists."""
    if get_user_by_email(ADMIN_EMAIL):
        print("Admin user already exists")
        return

    # create_user() hashes the password with bcrypt before inserting it.
    new_id = create_user(ADMIN_USERNAME, ADMIN_EMAIL, ADMIN_PASSWORD, role="admin")
    print(f"Admin user created (id {new_id}).")
    print(f"  Email:    {ADMIN_EMAIL}")
    print(f"  Password: {ADMIN_PASSWORD}")
    print("Remember to change this password after your first login "
          "(Profile > Change Password).")


if __name__ == "__main__":
    seed_admin()
