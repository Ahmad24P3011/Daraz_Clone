"""
seed_coupons.py — Insert the sample coupons used to try out the checkout.

Run from the project folder with the venv active:
    python database/seed_coupons.py

Safe to run again: coupons that already exist are skipped.
EXPIRED15 and INACTIVE25 are broken on purpose, so the error messages
("This coupon has expired." / "This coupon is no longer active.") can be tested.
"""

import os
import sys
from datetime import date, timedelta

# This file lives in database/, but the app/ package is one folder up.
# Add the project folder to Python's import path so "import app" works.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import close_db_connection, get_db_connection  # noqa: E402

TODAY = date.today()

# (code, discount %, expiry date, is_active)
SAMPLE_COUPONS = [
    ("WELCOME10", 10, TODAY + timedelta(days=365), True),
    ("SAVE20", 20, TODAY + timedelta(days=180), True),
    ("BIG30", 30, TODAY + timedelta(days=90), True),
    ("EXPIRED15", 15, TODAY - timedelta(days=1), True),     # already expired
    ("INACTIVE25", 25, TODAY + timedelta(days=365), False),  # switched off
]


def seed_coupons():
    """Insert each sample coupon unless a coupon with that code already exists."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        for code, percent, expiry, active in SAMPLE_COUPONS:
            cursor.execute("SELECT id FROM coupons WHERE code = %s", (code,))
            if cursor.fetchone():
                print(f"  {code}: already exists, skipped")
                continue
            cursor.execute(
                "INSERT INTO coupons (code, discount_percentage, expiry_date, is_active) "
                "VALUES (%s, %s, %s, %s)",
                (code, percent, expiry, active),
            )
            status = "active" if active else "INACTIVE"
            print(f"  {code}: created ({percent}% off, expires {expiry}, {status})")
        conn.commit()
    finally:
        close_db_connection(conn)


if __name__ == "__main__":
    print("Seeding sample coupons...")
    seed_coupons()
    print("Done.")
