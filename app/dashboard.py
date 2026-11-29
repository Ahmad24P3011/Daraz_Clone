"""
dashboard.py — Customer dashboard (Stage 6). Blueprint "dashboard": /dashboard
"""

from flask import Blueprint, render_template
from flask_login import current_user, login_required

from .db import fetch_all, fetch_one
from .products import PRODUCT_COLUMNS, get_recently_viewed

dashboard_bp = Blueprint("dashboard", __name__)


def get_dashboard_stats(user_id):
    """Return order, wishlist and recently-viewed counts for the dashboard."""
    row = fetch_one(
        "SELECT "
        " (SELECT COUNT(*) FROM orders WHERE user_id = %s) AS order_count, "
        " (SELECT COUNT(*) FROM wishlist WHERE user_id = %s) AS wishlist_count, "
        " (SELECT COUNT(DISTINCT product_id) FROM recently_viewed WHERE user_id = %s) "
        "     AS recently_viewed_count",
        (user_id, user_id, user_id),
    )
    return {key: int(value) for key, value in row.items()}


def get_recent_orders(user_id, limit=5):
    """Return the user's newest orders (summary only)."""
    return fetch_all(
        "SELECT id, total_amount, status, created_at FROM orders "
        "WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT %s",
        (user_id, limit),
    )


def get_wishlist_preview(user_id, limit=4):
    """Return the user's newest wishlist products, in product-card format."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM wishlist w "
        "JOIN products p ON p.id = w.product_id "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE w.user_id = %s ORDER BY w.id DESC LIMIT %s",
        (user_id, limit),
    )


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    """Customer dashboard: profile, stats, recent orders, wishlist, recently viewed."""
    return render_template(
        "dashboard.html",
        stats=get_dashboard_stats(current_user.id),
        recent_orders=get_recent_orders(current_user.id),
        wishlist_preview=get_wishlist_preview(current_user.id),
        recently_viewed_preview=get_recently_viewed(current_user.id, limit=4),
    )
