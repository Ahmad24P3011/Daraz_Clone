"""
cart.py — Shopping cart and wishlist (Stage 4).

All money values stay as Decimal and are calculated here, never taken from
the browser. Blueprint "cart":
    /cart, /cart/add/<id>, /cart/update/<id>, /cart/remove/<id>
    /wishlist, /wishlist/add/<id>, /wishlist/remove/<id>, /wishlist/move-to-cart/<id>
"""

from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from mysql.connector import IntegrityError

from .auth import get_safe_referrer
from .db import close_db_connection, fetch_all, fetch_one, get_db_connection
from .products import EFFECTIVE_PRICE_SQL

cart_bp = Blueprint("cart", __name__)


# ---------- Cart + wishlist helpers ----------

def _check_stock_for_cart(cursor, user_id, product_id, quantity):
    """Shared stock rules for add_to_cart and move_wishlist_to_cart.

    Uses the caller's cursor so it can run inside the caller's transaction.
    Returns (ok: bool, message: str).
    """
    if quantity < 1:
        return False, "Quantity must be at least 1."

    cursor.execute("SELECT id, stock FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()
    if product is None:
        return False, "Product not found."
    if product["stock"] == 0:
        return False, "This product is out of stock."

    # Count what is already in the cart for this product.
    cursor.execute(
        "SELECT quantity FROM cart_items WHERE user_id = %s AND product_id = %s",
        (user_id, product_id),
    )
    existing = cursor.fetchone()
    already_in_cart = existing["quantity"] if existing else 0

    if already_in_cart + quantity > product["stock"]:
        return False, f"Only {product['stock']} available in stock."
    return True, ""


def _upsert_cart_row(cursor, user_id, product_id, quantity):
    """Insert a cart row, or add to its quantity if the product is already there."""
    # UNIQUE(user_id, product_id) on cart_items makes ON DUPLICATE KEY work.
    cursor.execute(
        "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE quantity = quantity + VALUES(quantity)",
        (user_id, product_id, quantity),
    )


def get_user_cart(user_id):
    """Return the user's cart items with product info, unit price and line total."""
    rows = fetch_all(
        "SELECT ci.id AS cart_item_id, p.id AS product_id, p.name AS product_name, "
        "       p.image AS product_image, p.stock AS available_stock, ci.quantity, "
        f"      {EFFECTIVE_PRICE_SQL} AS unit_price "
        "FROM cart_items ci JOIN products p ON p.id = ci.product_id "
        "WHERE ci.user_id = %s ORDER BY ci.id",
        (user_id,),
    )
    for row in rows:
        # Decimal * int stays an exact Decimal (no floating-point rounding errors).
        row["line_total"] = row["unit_price"] * row["quantity"]
    return rows


def calculate_cart_totals(cart_items):
    """Return {'subtotal': Decimal, 'total': Decimal} for a list of cart items."""
    subtotal = Decimal("0.00")
    for item in cart_items:
        subtotal += Decimal(item["unit_price"]) * item["quantity"]
    subtotal = subtotal.quantize(Decimal("0.01"))
    total = subtotal  # Stage 4: no coupons or adjustments yet
    return {"subtotal": subtotal, "total": total}


def get_cart_count(user_id):
    """Return the total quantity of all items in the user's cart (0 if none)."""
    if user_id is None:
        return 0
    row = fetch_one(
        "SELECT COALESCE(SUM(quantity), 0) AS total FROM cart_items WHERE user_id = %s",
        (user_id,),
    )
    return int(row["total"])


def add_to_cart(user_id, product_id, quantity):
    """Add a product to the cart after checking stock. Returns (success, message)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        ok, message = _check_stock_for_cart(cursor, user_id, product_id, quantity)
        if not ok:
            return False, message
        _upsert_cart_row(cursor, user_id, product_id, quantity)
        conn.commit()
        return True, "Added to cart."
    finally:
        close_db_connection(conn)


def _get_owned_cart_item(cursor, cart_item_id, user_id):
    """Return the cart row only if it belongs to this user (ownership check)."""
    cursor.execute(
        "SELECT id, product_id, quantity FROM cart_items WHERE id = %s AND user_id = %s",
        (cart_item_id, user_id),
    )
    return cursor.fetchone()


def update_cart_item_quantity(cart_item_id, user_id, new_quantity):
    """Set a cart item's quantity after ownership and stock checks."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        item = _get_owned_cart_item(cursor, cart_item_id, user_id)
        if item is None:
            return False, "Not found."
        if new_quantity < 1:
            return False, "Quantity must be at least 1."

        cursor.execute("SELECT stock FROM products WHERE id = %s", (item["product_id"],))
        stock = cursor.fetchone()["stock"]
        if new_quantity > stock:
            return False, f"Only {stock} available in stock."

        cursor.execute("UPDATE cart_items SET quantity = %s WHERE id = %s",
                       (new_quantity, cart_item_id))
        conn.commit()
        return True, "Cart updated."
    finally:
        close_db_connection(conn)


def remove_cart_item(cart_item_id, user_id):
    """Delete a cart item after checking it belongs to the user."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if _get_owned_cart_item(cursor, cart_item_id, user_id) is None:
            return False, "Not found."
        cursor.execute("DELETE FROM cart_items WHERE id = %s AND user_id = %s",
                       (cart_item_id, user_id))
        conn.commit()
        return True, "Removed from cart."
    finally:
        close_db_connection(conn)


def is_product_in_cart(user_id, product_id):
    """Return True if this product is already in the user's cart."""
    return fetch_one(
        "SELECT id FROM cart_items WHERE user_id = %s AND product_id = %s",
        (user_id, product_id),
    ) is not None


def get_user_wishlist(user_id):
    """Return the user's wishlist items with product info and prices."""
    return fetch_all(
        "SELECT w.id AS wishlist_id, p.id AS product_id, p.name AS product_name, "
        "       p.image AS product_image, p.price AS original_price, "
        "       p.discount_price, p.stock, "
        f"      {EFFECTIVE_PRICE_SQL} AS unit_price "
        "FROM wishlist w JOIN products p ON p.id = w.product_id "
        "WHERE w.user_id = %s ORDER BY w.id DESC",
        (user_id,),
    )


def add_to_wishlist(user_id, product_id):
    """Save a product to the wishlist. Returns (success, message)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM products WHERE id = %s", (product_id,))
        if cursor.fetchone() is None:
            return False, "Product not found."
        try:
            cursor.execute("INSERT INTO wishlist (user_id, product_id) VALUES (%s, %s)",
                           (user_id, product_id))
            conn.commit()
        except IntegrityError:
            # UNIQUE(user_id, product_id) stops duplicates at the database level.
            conn.rollback()
            return False, "Already in your wishlist."
        return True, "Added to wishlist."
    finally:
        close_db_connection(conn)


def remove_wishlist_item(wishlist_id, user_id):
    """Delete a wishlist row after checking it belongs to the user."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM wishlist WHERE id = %s AND user_id = %s",
                       (wishlist_id, user_id))
        conn.commit()
        # rowcount 0 means the row doesn't exist or belongs to someone else.
        if cursor.rowcount == 0:
            return False, "Not found."
        return True, "Removed from wishlist."
    finally:
        close_db_connection(conn)


def is_product_in_wishlist(user_id, product_id):
    """Return True if this product is already in the user's wishlist."""
    return fetch_one(
        "SELECT id FROM wishlist WHERE user_id = %s AND product_id = %s",
        (user_id, product_id),
    ) is not None


def move_wishlist_to_cart(wishlist_id, user_id):
    """Move one wishlist item into the cart (quantity 1) in a single transaction.

    Either everything happens (cart row added/incremented AND wishlist row
    deleted) or nothing does.
    """
    conn = get_db_connection()
    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        # 1) Ownership check. FOR UPDATE locks the row until we finish.
        cursor.execute(
            "SELECT id, product_id FROM wishlist WHERE id = %s AND user_id = %s FOR UPDATE",
            (wishlist_id, user_id),
        )
        wish = cursor.fetchone()
        if wish is None:
            conn.rollback()
            return False, "Not found."

        # 2) Same stock rules as add_to_cart.
        ok, message = _check_stock_for_cart(cursor, user_id, wish["product_id"], 1)
        if not ok:
            conn.rollback()
            return False, message

        # 3) Add to cart, 4) remove from wishlist, 5) commit both together.
        _upsert_cart_row(cursor, user_id, wish["product_id"], 1)
        cursor.execute("DELETE FROM wishlist WHERE id = %s", (wishlist_id,))
        conn.commit()
        return True, "Moved to cart."
    except Exception:
        conn.rollback()
        raise
    finally:
        close_db_connection(conn)


def read_quantity_from_form(default=1):
    """Read 'quantity' from the submitted form as an int (default if missing/invalid)."""
    try:
        return int(request.form.get("quantity", default))
    except (TypeError, ValueError):
        return default


def flash_result(success, message):
    """Flash a helper's message in green (success) or red (error)."""
    flash(message, "success" if success else "error")


@cart_bp.route("/cart")
@login_required
def cart():
    """Show the cart with backend-calculated totals."""
    items = get_user_cart(current_user.id)
    totals = calculate_cart_totals(items)
    return render_template("cart.html", items=items, totals=totals)


@cart_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def cart_add(product_id):
    """Add a product to the cart from the product page."""
    quantity = max(1, read_quantity_from_form(default=1))  # floor at 1
    flash_result(*add_to_cart(current_user.id, product_id, quantity))
    return redirect(get_safe_referrer() or url_for("main.product_detail", product_id=product_id))


@cart_bp.route("/cart/update/<int:cart_item_id>", methods=["POST"])
@login_required
def cart_update(cart_item_id):
    """Change the quantity of one cart item (the − and + buttons)."""
    quantity = read_quantity_from_form(default=0)  # invalid -> 0 -> rejected
    flash_result(*update_cart_item_quantity(cart_item_id, current_user.id, quantity))
    return redirect(url_for("cart.cart"))


@cart_bp.route("/cart/remove/<int:cart_item_id>", methods=["POST"])
@login_required
def cart_remove(cart_item_id):
    """Remove one item from the cart."""
    flash_result(*remove_cart_item(cart_item_id, current_user.id))
    if get_cart_count(current_user.id) == 0:
        session.pop("coupon_code", None)  # cart became empty -> forget the coupon
    return redirect(url_for("cart.cart"))


@cart_bp.route("/wishlist")
@login_required
def wishlist():
    """Show the user's saved products."""
    return render_template("wishlist.html", items=get_user_wishlist(current_user.id))


@cart_bp.route("/wishlist/add/<int:product_id>", methods=["POST"])
@login_required
def wishlist_add(product_id):
    """Save a product to the wishlist."""
    flash_result(*add_to_wishlist(current_user.id, product_id))
    return redirect(get_safe_referrer() or url_for("main.product_detail", product_id=product_id))


@cart_bp.route("/wishlist/remove/<int:wishlist_id>", methods=["POST"])
@login_required
def wishlist_remove(wishlist_id):
    """Remove one item from the wishlist."""
    flash_result(*remove_wishlist_item(wishlist_id, current_user.id))
    return redirect(url_for("cart.wishlist"))


@cart_bp.route("/wishlist/move-to-cart/<int:wishlist_id>", methods=["POST"])
@login_required
def wishlist_move_to_cart(wishlist_id):
    """Move a wishlist item into the cart (one transaction)."""
    flash_result(*move_wishlist_to_cart(wishlist_id, current_user.id))
    return redirect(url_for("cart.wishlist"))
