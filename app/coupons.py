"""
coupons.py — Discount coupon helpers (Stage 6). Helpers only, no routes.

The /checkout/apply-coupon and /checkout/remove-coupon routes live in
orders.py because they are part of the checkout flow. This module never
imports from orders.py (one-way dependency, no import cycles).
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .cart import calculate_cart_totals
from .db import fetch_one


def get_coupon_by_code(code):
    """Return the coupon with this code (any letter case), or None."""
    return fetch_one(
        "SELECT id, code, discount_percentage, expiry_date, is_active "
        "FROM coupons WHERE UPPER(code) = UPPER(%s)",
        (code.strip(),),
    )


def validate_coupon_code(code):
    """Check a coupon code. Returns (coupon, None) if usable, else (None, error)."""
    if code is None or code.strip() == "":
        return None, "Please enter a coupon code."

    coupon = get_coupon_by_code(code)
    if coupon is None:
        return None, "Invalid coupon code."
    if not coupon["is_active"]:
        return None, "This coupon is no longer active."
    if coupon["expiry_date"] < date.today():
        return None, "This coupon has expired."   # still valid ON the expiry date

    return coupon, None


def calculate_discount(subtotal, coupon):
    """Return the discount amount (Decimal, 2 decimal places) for a coupon."""
    if coupon is None:
        return Decimal("0.00")
    discount = Decimal(subtotal) * Decimal(coupon["discount_percentage"]) / Decimal(100)
    return discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def apply_coupon_to_totals(cart_items, coupon=None):
    """Cart totals with an optional coupon applied.

    Returns {subtotal, discount, total, coupon_code, discount_percentage}.
    Wraps calculate_cart_totals() from Stage 4 without changing it.
    """
    subtotal = calculate_cart_totals(cart_items)["subtotal"]
    discount = calculate_discount(subtotal, coupon)
    total = max(subtotal - discount, Decimal("0.00"))  # never below zero
    return {
        "subtotal": subtotal,
        "discount": discount,
        "total": total,
        "coupon_code": coupon["code"] if coupon else None,
        "discount_percentage": int(coupon["discount_percentage"]) if coupon else None,
    }
