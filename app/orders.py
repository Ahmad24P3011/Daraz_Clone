"""
orders.py — Checkout, orders and reviews (Stages 5–6).

Contains validate_order(), the designated white-box testing function.
Blueprint "orders":
    /checkout, /checkout/apply-coupon, /checkout/remove-coupon
    /orders, /orders/<id>, /orders/<id>/cancel, /orders/confirmation/<id>
    /products/<id>/reviews
"""

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request,
                   session, url_for)
from flask_login import current_user, login_required
from mysql.connector import IntegrityError

from .cart import flash_result, get_user_cart
from .coupons import apply_coupon_to_totals, validate_coupon_code
from .db import close_db_connection, fetch_all, fetch_one, get_db_connection

orders_bp = Blueprint("orders", __name__)


# ---------- Order helpers ----------

# Orders in these statuses can still be cancelled by the customer.
CANCELLABLE_STATUSES = ("Pending", "Processing")


def get_current_stock(product_id):
    """Return the product's current stock as an int, or None if it doesn't exist."""
    row = fetch_one("SELECT stock FROM products WHERE id = %s", (product_id,))
    if row is None:
        return None
    return int(row["stock"])


# NOTE:
# This function is intentionally structured with clearly separated decision points
# and one loop so it can be used for white-box testing (Control Flow Graph,
# cyclomatic complexity, independent paths) during the user's SQE assignment.
# Do not rewrite it into a single-expression form; readability is required.
def validate_order(user_id, cart_items, delivery_address):
    """Check that an order can be placed. Returns (is_valid, errors)."""
    errors = []

    # Condition 1: the cart must contain at least one item.
    if cart_items is None or len(cart_items) == 0:
        errors.append("Your cart is empty.")
        return False, errors

    # Condition 2: a delivery address must be given.
    if delivery_address is None or delivery_address.strip() == "":
        errors.append("Delivery address is required.")
        return False, errors

    # Condition 3: the address must be long enough to be useful.
    if len(delivery_address.strip()) < 10:
        errors.append("Delivery address must be at least 10 characters.")
        return False, errors

    # Condition 4 (loop): every item must still be available in the requested quantity.
    for item in cart_items:
        stock = get_current_stock(item["product_id"])

        if stock is None:
            errors.append(f"Product '{item['product_name']}' is no longer available.")
        elif stock == 0:
            errors.append(f"'{item['product_name']}' is out of stock.")
        elif item["quantity"] > stock:
            errors.append(f"Only {stock} available for '{item['product_name']}'.")

    # Any stock problem found in the loop makes the order invalid.
    if errors:
        return False, errors

    return True, []


def place_order(user_id, delivery_address, coupon_code=None):
    """Turn the user's cart into a Cash-on-Delivery order.

    coupon_code is optional (Stage 6). It is checked again here, at order
    time, in case it expired or was disabled after it was applied.

    Returns (success, order_id or None, errors).
    Everything inside the transaction happens together or not at all.
    """
    # 1-2) Load the cart and validate it.
    cart_items = get_user_cart(user_id)
    is_valid, errors = validate_order(user_id, cart_items, delivery_address)
    if not is_valid:
        return False, None, errors

    # 3-4) One transaction for the whole order.
    conn = get_db_connection()
    try:
        conn.start_transaction()
        cursor = conn.cursor()

        # 3a) Re-validate the coupon right before the order is written.
        coupon = None
        if coupon_code:
            coupon, coupon_error = validate_coupon_code(coupon_code)
            if coupon is None:
                conn.rollback()
                return False, None, [coupon_error]

        # 3b) Totals come from backend prices (and the backend discount),
        #     never from the browser.
        totals = apply_coupon_to_totals(cart_items, coupon)

        # 4a) The order itself, linked to the coupon if one was used.
        cursor.execute(
            "INSERT INTO orders (user_id, total_amount, delivery_address, status, coupon_id) "
            "VALUES (%s, %s, %s, 'Pending', %s)",
            (user_id, totals["total"], delivery_address.strip(),
             coupon["id"] if coupon else None),
        )
        order_id = cursor.lastrowid

        for item in cart_items:
            # 4b) Snapshot the price used for the totals, so later price
            #     changes never alter this order.
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) "
                "VALUES (%s, %s, %s, %s)",
                (order_id, item["product_id"], item["quantity"], item["unit_price"]),
            )

            # 4c) Take the stock. "AND stock >= qty" makes this safe if someone
            #     else bought the item a moment ago: then no row is updated.
            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s AND stock >= %s",
                (item["quantity"], item["product_id"], item["quantity"]),
            )
            if cursor.rowcount == 0:
                raise RuntimeError(
                    f"Stock changed for product {item['product_id']} during checkout")

        # 4d) Empty the cart and save everything.
        cursor.execute("DELETE FROM cart_items WHERE user_id = %s", (user_id,))
        conn.commit()
        return True, order_id, []
    except Exception:
        # 5) Undo everything. The real error goes to the server log only.
        conn.rollback()
        current_app.logger.exception("place_order failed for user %s", user_id)
        return False, None, ["Order could not be placed. Please try again."]
    finally:
        close_db_connection(conn)


def get_user_orders(user_id):
    """Return the user's orders (newest first) with the number of items in each."""
    return fetch_all(
        "SELECT o.id, o.total_amount, o.status, o.created_at, "
        "       COALESCE(SUM(oi.quantity), 0) AS item_count "
        "FROM orders o LEFT JOIN order_items oi ON oi.order_id = o.id "
        "WHERE o.user_id = %s "
        "GROUP BY o.id, o.total_amount, o.status, o.created_at "
        "ORDER BY o.created_at DESC, o.id DESC",
        (user_id,),
    )


def get_order_by_id(order_id, user_id=None):
    """Return one order with its items, or None.

    If user_id is given, the order must belong to that user (ownership check).
    """
    if user_id is None:
        order = fetch_one("SELECT * FROM orders WHERE id = %s", (order_id,))
    else:
        order = fetch_one("SELECT * FROM orders WHERE id = %s AND user_id = %s",
                           (order_id, user_id))
    if order is None:
        return None

    items = fetch_all(
        "SELECT oi.product_id, oi.quantity, oi.price, "
        "       p.name AS product_name, p.image AS product_image "
        "FROM order_items oi JOIN products p ON p.id = oi.product_id "
        "WHERE oi.order_id = %s ORDER BY oi.id",
        (order_id,),
    )
    for item in items:
        item["line_total"] = item["price"] * item["quantity"]  # snapshotted price
    order["items"] = items
    order["item_count"] = sum(item["quantity"] for item in items)
    return order


def _restore_order_stock(cursor, order_id):
    """Put every item of an order back into stock.

    Runs on the caller's cursor, inside the caller's transaction. Used by
    cancel_order (customer) and admin_update_order_status (admin).
    """
    cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s",
                   (order_id,))
    rows = cursor.fetchall()
    for row in rows:
        # Works with both plain cursors (tuples) and dictionary cursors.
        if isinstance(row, dict):
            product_id, quantity = row["product_id"], row["quantity"]
        else:
            product_id, quantity = row
        cursor.execute("UPDATE products SET stock = stock + %s WHERE id = %s",
                       (quantity, product_id))


def can_cancel_order(order):
    """Return True if the order is still Pending or Processing."""
    return order["status"] in CANCELLABLE_STATUSES


def cancel_order(order_id, user_id):
    """Cancel the user's order and put its items back in stock."""
    order = get_order_by_id(order_id, user_id)
    if order is None:
        return False, "Order not found."
    if not can_cancel_order(order):
        return False, f"Cannot cancel an order in '{order['status']}' status."

    conn = get_db_connection()
    try:
        conn.start_transaction()
        cursor = conn.cursor()

        # Only flip the status if it is still cancellable right now. This stops
        # a double-click from restoring the stock twice.
        cursor.execute(
            "UPDATE orders SET status = 'Cancelled' "
            "WHERE id = %s AND user_id = %s AND status IN ('Pending', 'Processing')",
            (order_id, user_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return False, "This order can no longer be cancelled."

        _restore_order_stock(cursor, order_id)

        conn.commit()
        return True, "Order cancelled and stock restored."
    except Exception:
        conn.rollback()
        current_app.logger.exception("cancel_order failed for order %s", order_id)
        return False, "Order could not be cancelled. Please try again."
    finally:
        close_db_connection(conn)


def has_user_purchased_product(user_id, product_id):
    """True if the user has a non-cancelled order containing this product."""
    return fetch_one(
        "SELECT o.id FROM orders o "
        "JOIN order_items oi ON oi.order_id = o.id "
        "WHERE o.user_id = %s AND oi.product_id = %s AND o.status <> 'Cancelled' "
        "LIMIT 1",
        (user_id, product_id),
    ) is not None


def has_user_reviewed_product(user_id, product_id):
    """True if the user has already reviewed this product."""
    return fetch_one(
        "SELECT id FROM reviews WHERE user_id = %s AND product_id = %s",
        (user_id, product_id),
    ) is not None


def add_review(user_id, product_id, rating, comment):
    """Save a review if all the rules pass. Returns (success, message)."""
    if rating not in range(1, 6):
        return False, "Rating must be between 1 and 5."
    if comment is None or comment.strip() == "":
        return False, "Please write a short comment."
    if not has_user_purchased_product(user_id, product_id):
        return False, "You can only review products you have purchased."
    if has_user_reviewed_product(user_id, product_id):
        return False, "You have already reviewed this product."

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO reviews (user_id, product_id, rating, comment) "
                "VALUES (%s, %s, %s, %s)",
                (user_id, product_id, rating, comment.strip()),
            )
            conn.commit()
        except IntegrityError:
            # UNIQUE(user_id, product_id) catches a double submit.
            conn.rollback()
            return False, "You have already reviewed this product."
        return True, "Review submitted."
    finally:
        close_db_connection(conn)


def get_product_reviews(product_id):
    """Return a product's reviews with the author's username, newest first."""
    return fetch_all(
        "SELECT r.id, r.rating, r.comment, r.created_at, u.username "
        "FROM reviews r JOIN users u ON u.id = r.user_id "
        "WHERE r.product_id = %s ORDER BY r.created_at DESC, r.id DESC",
        (product_id,),
    )


def get_product_rating_summary(product_id):
    """Return {'avg_rating': float or None, 'review_count': int} for a product."""
    row = fetch_one(
        "SELECT AVG(rating) AS avg_rating, COUNT(*) AS review_count "
        "FROM reviews WHERE product_id = %s",
        (product_id,),
    )
    avg = row["avg_rating"]
    return {
        "avg_rating": round(float(avg), 1) if avg is not None else None,
        "review_count": int(row["review_count"]),
    }


def get_session_coupon(show_error=True):
    """Return the coupon saved in the session if it is still valid, else None.

    An applied coupon is remembered in session['coupon_code'] between the
    "Apply" click and "Place Order". If it has since expired or been disabled,
    it is removed from the session (and the reason is flashed once).
    """
    code = session.get("coupon_code")
    if not code:
        return None
    coupon, error = validate_coupon_code(code)
    if coupon is None:
        session.pop("coupon_code", None)
        if show_error:
            flash(error, "error")
    return coupon


@orders_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """GET: show the address form + summary. POST: place the COD order."""
    show_coupon_error = True

    if request.method == "POST":
        delivery_address = request.form.get("delivery_address", "")
        coupon_code = session.get("coupon_code")  # None if no coupon applied
        success, order_id, errors = place_order(current_user.id, delivery_address, coupon_code)
        if success:
            session.pop("coupon_code", None)  # coupon is used up by this order
            flash("Order placed successfully!", "success")
            return redirect(url_for("orders.order_confirmation", order_id=order_id))
        for error in errors:
            flash(error, "error")
        # place_order already reported a coupon problem, so don't repeat it.
        show_coupon_error = False
        # Fall through: re-render the page. The template reads
        # request.form, so the typed address is kept.

    cart_items = get_user_cart(current_user.id)
    if not cart_items:
        session.pop("coupon_code", None)  # empty cart -> forget the coupon
        if request.method == "GET":  # on POST, validate_order already said so
            flash("Your cart is empty.", "error")
        return redirect(url_for("cart.cart"))

    applied_coupon = get_session_coupon(show_error=show_coupon_error)
    totals = apply_coupon_to_totals(cart_items, applied_coupon)
    return render_template("checkout.html", items=cart_items, totals=totals,
                           applied_coupon=applied_coupon)


@orders_bp.route("/checkout/apply-coupon", methods=["POST"])
@login_required
def checkout_apply_coupon():
    """Validate a coupon code and remember it in the session."""
    code = request.form.get("coupon_code", "")
    coupon, error = validate_coupon_code(code)
    if coupon is None:
        flash(error, "error")  # session is left unchanged
    else:
        session["coupon_code"] = code.strip().upper()
        flash(f"Coupon '{coupon['code']}' applied — {coupon['discount_percentage']}% off.",
              "success")
    return redirect(url_for("orders.checkout"))


@orders_bp.route("/checkout/remove-coupon", methods=["POST"])
@login_required
def checkout_remove_coupon():
    """Forget the applied coupon."""
    session.pop("coupon_code", None)
    flash("Coupon removed.", "success")
    return redirect(url_for("orders.checkout"))


@orders_bp.route("/orders/confirmation/<int:order_id>")
@login_required
def order_confirmation(order_id):
    """Thank-you page shown right after placing an order."""
    order = get_order_by_id(order_id, current_user.id)
    if order is None:
        abort(404)
    return render_template("order_confirmation.html", order=order)


@orders_bp.route("/orders")
@login_required
def orders():
    """List the current user's orders."""
    return render_template("orders.html", orders=get_user_orders(current_user.id))


@orders_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    """Full details of one of the user's orders."""
    order = get_order_by_id(order_id, current_user.id)
    if order is None:
        abort(404)
    return render_template("order_detail.html", order=order)


@orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def order_cancel(order_id):
    """Cancel an order (only Pending/Processing) and restore stock."""
    flash_result(*cancel_order(order_id, current_user.id))
    return redirect(url_for("orders.order_detail", order_id=order_id))


@orders_bp.route("/products/<int:product_id>/reviews", methods=["POST"])
@login_required
def product_review_add(product_id):
    """Submit a review for a purchased product."""
    try:
        rating = int(request.form.get("rating", ""))
    except ValueError:
        rating = 0  # not a number -> rejected by add_review
    comment = request.form.get("comment", "")
    flash_result(*add_review(current_user.id, product_id, rating, comment))
    return redirect(url_for("main.product_detail", product_id=product_id) + "#reviews-section")


# Lets order_detail.html decide whether to show the Cancel button.
orders_bp.add_app_template_global(can_cancel_order)
