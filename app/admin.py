"""
admin.py — Admin dashboard (Stage 7). Blueprint "admin": every /admin/* page.

Every route uses @login_required (anonymous -> /login) then @admin_required
(logged-in customers -> 403 flash + redirect home).
"""

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required
from mysql.connector import IntegrityError

from .auth import admin_required, get_user_by_id
from .cart import flash_result
from .db import close_db_connection, fetch_all, fetch_one, get_db_connection
from .images import DEFAULT_PRODUCT_IMAGE, save_product_image
from .orders import _restore_order_stock, get_order_by_id, get_user_orders
from .products import (PRODUCT_COLUMNS, build_page_window, get_category_by_id,
                      get_product_by_id, parse_positive_int)

admin_bp = Blueprint("admin", __name__)


# ---------- Admin helpers ----------

ORDER_STATUSES = ("Pending", "Processing", "Shipped", "Delivered", "Cancelled")


LOW_STOCK_THRESHOLD = 5


MAX_PRICE = Decimal("99999999.99")   # largest value DECIMAL(10,2) can hold


MAX_STOCK = 1_000_000


def _paginate(count_sql, rows_sql, params, page, per_page):
    """Run a COUNT query and a page-of-rows query.

    Returns (rows, total_count, total_pages, page) with page clamped to a real page.
    """
    total_count = fetch_one(count_sql, params)["total"]
    total_pages = max(1, -(-total_count // per_page))  # ceiling division
    page = min(max(1, page), total_pages)
    rows = fetch_all(rows_sql + " LIMIT %s OFFSET %s",
                      tuple(params) + (per_page, (page - 1) * per_page))
    return rows, total_count, total_pages, page


def get_admin_stats():
    """Return the overview numbers for the admin dashboard."""
    row = fetch_one(
        "SELECT "
        " (SELECT COUNT(*) FROM users) AS total_users, "
        " (SELECT COUNT(*) FROM products) AS total_products, "
        " (SELECT COUNT(*) FROM orders) AS total_orders, "
        " (SELECT COALESCE(SUM(total_amount), 0) FROM orders "
        "     WHERE status <> 'Cancelled') AS total_sales"
    )
    return {
        "total_users": int(row["total_users"]),
        "total_products": int(row["total_products"]),
        "total_orders": int(row["total_orders"]),
        "total_sales": Decimal(row["total_sales"]).quantize(Decimal("0.01")),
    }


def admin_list_products(page=1, per_page=20):
    """Return (products, total_count, total_pages, page) for the admin product list."""
    return _paginate(
        "SELECT COUNT(*) AS total FROM products",
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id ORDER BY p.id DESC",
        (), page, per_page,
    )


def admin_get_product(product_id):
    """Return one product (all fields + category name), or None."""
    return get_product_by_id(product_id)


def _parse_decimal(value):
    """Turn a form string or JSON number into a Decimal, or None if it isn't a number."""
    if isinstance(value, bool) or value is None:
        return None   # True/False are not prices
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def _parse_int(value):
    """Turn a form string or JSON number into an int, or None (rejects 2.5, True, 'abc')."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    text = str(value).strip()
    if text.lstrip("-").isdigit():
        return int(text)
    return None


def _is_blank(value):
    return value is None or (isinstance(value, str) and value.strip() == "")


def _parse_product_payload(data, require_all=True, existing=None):
    """Check product fields and convert them to clean Python values.

    Returns (clean_data, errors). Only fields that are present are returned in
    clean_data, so it can be used for partial updates.
    existing: the current product row (partial updates compare discount vs price).
    """
    clean, errors = {}, {}

    def wanted(field):
        return require_all or field in data

    # name: 1-200 characters
    if wanted("name"):
        name = data.get("name")
        if not isinstance(name, str) or name.strip() == "":
            errors["name"] = "Name is required."
        elif len(name.strip()) > 200:
            errors["name"] = "Name must be at most 200 characters."
        else:
            clean["name"] = name.strip()

    # description: 1-2000 characters
    if wanted("description"):
        description = data.get("description")
        if not isinstance(description, str) or description.strip() == "":
            errors["description"] = "Description is required."
        elif len(description.strip()) > 2000:
            errors["description"] = "Description must be at most 2000 characters."
        else:
            clean["description"] = description.strip()

    # price: number > 0
    if wanted("price"):
        price = _parse_decimal(data.get("price"))
        if price is None:
            errors["price"] = "Price is required and must be a number."
        elif price <= 0:
            errors["price"] = "Price must be greater than 0."
        elif price > MAX_PRICE:
            errors["price"] = "Price is too large."
        else:
            clean["price"] = price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # discount_price: optional; if given, > 0 and below the price
    if "discount_price" in data:
        raw = data.get("discount_price")
        if _is_blank(raw):
            clean["discount_price"] = None   # blank / null removes the discount
        else:
            discount = _parse_decimal(raw)
            if discount is None:
                errors["discount_price"] = "Discount price must be a number."
            elif discount <= 0:
                errors["discount_price"] = "Discount price must be greater than 0."
            else:
                clean["discount_price"] = discount.quantize(Decimal("0.01"),
                                                            rounding=ROUND_HALF_UP)

    # Compare discount and price, using the stored value for whichever is missing.
    if "price" not in errors and "discount_price" not in errors:
        price = clean.get("price", existing["price"] if existing else None)
        if "discount_price" in clean:
            discount = clean["discount_price"]
        else:
            discount = existing["discount_price"] if existing else None
        if price is not None and discount is not None and discount >= price:
            errors["discount_price"] = "Discount price must be less than the price."

    # stock: whole number >= 0
    if wanted("stock"):
        stock = _parse_int(data.get("stock"))
        if stock is None:
            errors["stock"] = "Stock is required and must be a whole number."
        elif stock < 0:
            errors["stock"] = "Stock cannot be negative."
        elif stock > MAX_STOCK:
            errors["stock"] = f"Stock cannot be more than {MAX_STOCK:,}."
        else:
            clean["stock"] = stock

    # category_id: must be an existing category
    if wanted("category_id"):
        category_id = _parse_int(data.get("category_id"))
        if category_id is None:
            errors["category_id"] = "Category is required."
        elif get_category_by_id(category_id) is None:
            errors["category_id"] = "Category does not exist."
        else:
            clean["category_id"] = category_id

    # image: optional path string
    if "image" in data and data.get("image") is not None:
        image = data.get("image")
        if not isinstance(image, str):
            errors["image"] = "Image must be a text path."
        elif len(image) > 255:
            errors["image"] = "Image path must be at most 255 characters."
        else:
            clean["image"] = image.strip() or None

    return clean, errors


def validate_product_payload(data, require_all=True, existing=None):
    """Validate product data. Returns (is_valid, errors_dict).

    require_all=False (used by PUT) only checks the fields that are present.
    """
    _, errors = _parse_product_payload(data, require_all, existing)
    return len(errors) == 0, errors


def admin_create_product(data):
    """Insert a product from validated data. Returns (success, message, product_id)."""
    clean, errors = _parse_product_payload(data, require_all=True)
    if errors:
        return False, "Please fix the errors below.", None
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, description, price, discount_price, image, stock, category_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (clean["name"], clean["description"], clean["price"], clean.get("discount_price"),
             clean.get("image") or DEFAULT_PRODUCT_IMAGE, clean["stock"], clean["category_id"]),
        )
        conn.commit()
        return True, "Product created.", cursor.lastrowid
    finally:
        close_db_connection(conn)


# Columns an update may change. Only these names ever go into the SQL text.
UPDATABLE_PRODUCT_FIELDS = ("name", "description", "price", "discount_price",
                            "image", "stock", "category_id")


def admin_update_product(product_id, data):
    """Update only the fields present in data. Returns (success, message)."""
    existing = admin_get_product(product_id)
    if existing is None:
        return False, "Product not found."
    clean, errors = _parse_product_payload(data, require_all=False, existing=existing)
    if errors:
        return False, "Please fix the errors below."

    fields = [f for f in UPDATABLE_PRODUCT_FIELDS if f in clean]
    if not fields:
        return False, "Nothing to update."

    set_sql = ", ".join(f"{field} = %s" for field in fields)   # fixed column names
    values = [clean[field] for field in fields] + [product_id]
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE products SET {set_sql} WHERE id = %s", values)
        conn.commit()
        return True, "Product updated."
    finally:
        close_db_connection(conn)


def admin_delete_product(product_id):
    """Delete a product. Returns (success, message).

    Cart, wishlist, review and recently-viewed rows are removed automatically
    (ON DELETE CASCADE). Products that appear in orders are protected
    (order_items uses ON DELETE RESTRICT) so order history stays complete.
    """
    if admin_get_product(product_id) is None:
        return False, "Product not found."
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
            conn.commit()
        except IntegrityError:
            conn.rollback()
            return False, ("Cannot delete — this product appears in existing orders. "
                           "Set its stock to 0 instead to stop selling it.")
        return True, "Product deleted."
    finally:
        close_db_connection(conn)


def _clean_category_name(name):
    """Return (clean_name, error)."""
    name = (name or "").strip()
    if not name:
        return None, "Category name is required."
    if len(name) > 100:
        return None, "Category name must be at most 100 characters."
    return name, None


def admin_create_category(name):
    """Add a category. Returns (success, message)."""
    name, error = _clean_category_name(name)
    if error:
        return False, error
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO categories (name) VALUES (%s)", (name,))
            conn.commit()
        except IntegrityError:
            conn.rollback()
            return False, f"A category named '{name}' already exists."
        return True, f"Category '{name}' created."
    finally:
        close_db_connection(conn)


def admin_update_category(category_id, name):
    """Rename a category. Returns (success, message)."""
    if get_category_by_id(category_id) is None:
        return False, "Category not found."
    name, error = _clean_category_name(name)
    if error:
        return False, error
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE categories SET name = %s WHERE id = %s", (name, category_id))
            conn.commit()
        except IntegrityError:
            conn.rollback()
            return False, f"A category named '{name}' already exists."
        return True, "Category updated."
    finally:
        close_db_connection(conn)


def admin_delete_category(category_id):
    """Delete a category, but only if no products use it. Returns (success, message)."""
    if get_category_by_id(category_id) is None:
        return False, "Category not found."
    in_use = fetch_one("SELECT COUNT(*) AS total FROM products WHERE category_id = %s",
                        (category_id,))["total"]
    if in_use > 0:
        return False, (f"Cannot delete — category has products ({in_use}). "
                       "Move or delete them first.")
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
        conn.commit()
        return True, "Category deleted."
    finally:
        close_db_connection(conn)


def get_categories_with_counts():
    """Return every category with how many products it has."""
    return fetch_all(
        "SELECT c.id, c.name, COUNT(p.id) AS product_count FROM categories c "
        "LEFT JOIN products p ON p.category_id = c.id GROUP BY c.id, c.name ORDER BY c.id"
    )


def get_all_orders(page=1, per_page=20, status=None):
    """Return (orders, total_count, total_pages, page) for every customer's orders.

    status (optional) filters to one order status.
    """
    where_sql, params = "", ()
    if status in ORDER_STATUSES:
        where_sql, params = "WHERE o.status = %s", (status,)
    return _paginate(
        f"SELECT COUNT(*) AS total FROM orders o {where_sql}",
        "SELECT o.id, o.user_id, o.total_amount, o.status, o.created_at, u.username, "
        "       (SELECT COALESCE(SUM(quantity), 0) FROM order_items WHERE order_id = o.id) "
        "           AS item_count "
        f"FROM orders o JOIN users u ON u.id = o.user_id {where_sql} "
        "ORDER BY o.created_at DESC, o.id DESC",
        params, page, per_page,
    )


def admin_get_order(order_id):
    """Return any order (no ownership check) with its items and customer info."""
    order = get_order_by_id(order_id)
    if order is None:
        return None
    customer = get_user_by_id(order["user_id"])
    order["username"] = customer["username"]
    order["email"] = customer["email"]
    order["coupon_code"] = None
    if order["coupon_id"]:
        coupon = fetch_one("SELECT code FROM coupons WHERE id = %s", (order["coupon_id"],))
        order["coupon_code"] = coupon["code"] if coupon else None
    return order


def admin_update_order_status(order_id, new_status):
    """Change an order's status. Moving to Cancelled restores stock.

    Returns (success, message).
    """
    if new_status not in ORDER_STATUSES:
        return False, "Invalid order status."
    order = get_order_by_id(order_id)
    if order is None:
        return False, "Order not found."
    if order["status"] == new_status:
        return False, f"Order is already {new_status}."
    if order["status"] == "Cancelled":
        # Its stock was already given back; re-opening it could oversell.
        return False, "Cancelled orders cannot be changed."

    conn = get_db_connection()
    try:
        conn.start_transaction()
        cursor = conn.cursor()
        # "status <> 'Cancelled'" guards against two admins cancelling at once.
        cursor.execute(
            "UPDATE orders SET status = %s WHERE id = %s AND status <> 'Cancelled'",
            (new_status, order_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return False, "Cancelled orders cannot be changed."
        if new_status == "Cancelled":
            _restore_order_stock(cursor, order_id)
        conn.commit()
    except Exception:
        conn.rollback()
        current_app.logger.exception("admin_update_order_status failed for order %s", order_id)
        return False, "Status could not be updated. Please try again."
    finally:
        close_db_connection(conn)

    if new_status == "Cancelled":
        return True, "Order cancelled and stock restored."
    return True, f"Order status updated to {new_status}."


def get_all_customers(page=1, per_page=20):
    """Return (customers, total_count, total_pages, page), each with an order count."""
    return _paginate(
        "SELECT COUNT(*) AS total FROM users WHERE role = 'customer'",
        "SELECT u.id, u.username, u.email, u.created_at, "
        "       (SELECT COUNT(*) FROM orders WHERE user_id = u.id) AS order_count "
        "FROM users u WHERE u.role = 'customer' ORDER BY u.id DESC",
        (), page, per_page,
    )


def admin_get_customer(user_id):
    """Return a customer (no password hash) with all their orders, or None."""
    customer = fetch_one(
        "SELECT id, username, email, role, created_at FROM users "
        "WHERE id = %s AND role = 'customer'",
        (user_id,),
    )
    if customer is None:
        return None
    customer["orders"] = get_user_orders(user_id)
    customer["total_spent"] = sum(
        (o["total_amount"] for o in customer["orders"] if o["status"] != "Cancelled"),
        Decimal("0.00"),
    )
    return customer


def get_inventory_products():
    """Every product with its stock, lowest stock first."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id ORDER BY p.stock ASC, p.id ASC"
    )


def get_low_stock_products(threshold=LOW_STOCK_THRESHOLD):
    """Products that are running low: 0 < stock <= threshold."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.stock > 0 AND p.stock <= %s ORDER BY p.stock ASC, p.id ASC",
        (threshold,),
    )


def get_out_of_stock_products():
    """Products with no stock left."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.stock = 0 ORDER BY p.id ASC"
    )


def admin_update_product_stock(product_id, new_stock):
    """Set a product's stock. Returns (success, message)."""
    stock = _parse_int(new_stock)
    if stock is None or stock < 0:
        return False, "Stock must be a whole number of 0 or more."
    if stock > MAX_STOCK:
        return False, f"Stock cannot be more than {MAX_STOCK:,}."
    product = admin_get_product(product_id)
    if product is None:
        return False, "Product not found."
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE products SET stock = %s WHERE id = %s", (stock, product_id))
        conn.commit()
        return True, f"Stock for '{product['name']}' set to {stock}."
    finally:
        close_db_connection(conn)


def get_all_coupons():
    """Every coupon, newest first, with how many orders used it."""
    return fetch_all(
        "SELECT c.id, c.code, c.discount_percentage, c.expiry_date, c.is_active, "
        "       (SELECT COUNT(*) FROM orders WHERE coupon_id = c.id) AS times_used "
        "FROM coupons c ORDER BY c.id DESC"
    )


def _clean_coupon_fields(code, pct, expiry, is_active):
    """Check coupon form values. Returns (clean_dict, error_message)."""
    code = (code or "").strip().upper()
    if not code:
        return None, "Coupon code is required."
    if len(code) > 50 or not code.isalnum():
        return None, "Coupon code must be 1–50 letters or digits (no spaces)."
    percentage = _parse_int(pct)
    if percentage is None or not 1 <= percentage <= 100:
        return None, "Discount must be a whole number from 1 to 100."
    if isinstance(expiry, date):
        expiry_date = expiry
    else:
        try:
            expiry_date = datetime.strptime((expiry or "").strip(), "%Y-%m-%d").date()
        except ValueError:
            return None, "Expiry date is required (YYYY-MM-DD)."
    return {"code": code, "pct": percentage, "expiry": expiry_date,
            "active": bool(is_active)}, None


def admin_create_coupon(code, pct, expiry, is_active):
    """Add a coupon. Returns (success, message)."""
    clean, error = _clean_coupon_fields(code, pct, expiry, is_active)
    if error:
        return False, error
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO coupons (code, discount_percentage, expiry_date, is_active) "
                "VALUES (%s, %s, %s, %s)",
                (clean["code"], clean["pct"], clean["expiry"], clean["active"]),
            )
            conn.commit()
        except IntegrityError:
            conn.rollback()
            return False, f"Coupon '{clean['code']}' already exists."
        return True, f"Coupon '{clean['code']}' created."
    finally:
        close_db_connection(conn)


def admin_update_coupon(coupon_id, code, pct, expiry, is_active):
    """Edit a coupon. Returns (success, message)."""
    if fetch_one("SELECT id FROM coupons WHERE id = %s", (coupon_id,)) is None:
        return False, "Coupon not found."
    clean, error = _clean_coupon_fields(code, pct, expiry, is_active)
    if error:
        return False, error
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE coupons SET code = %s, discount_percentage = %s, expiry_date = %s, "
                "is_active = %s WHERE id = %s",
                (clean["code"], clean["pct"], clean["expiry"], clean["active"], coupon_id),
            )
            conn.commit()
        except IntegrityError:
            conn.rollback()
            return False, f"Coupon '{clean['code']}' already exists."
        return True, f"Coupon '{clean['code']}' updated."
    finally:
        close_db_connection(conn)


def admin_delete_coupon(coupon_id):
    """Delete a coupon. Past orders keep their totals (orders.coupon_id becomes NULL)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM coupons WHERE id = %s", (coupon_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return False, "Coupon not found."
        return True, "Coupon deleted."
    finally:
        close_db_connection(conn)


def read_page_param():
    """Read ?page=N from the URL (defaults to 1)."""
    return parse_positive_int(request.args.get("page"), default=1)


def product_form_values(product=None):
    """Values for the admin product form: the submitted form, else the product."""
    if request.method == "POST":
        return request.form
    if product is None:
        return {}
    return {
        "name": product["name"], "description": product["description"],
        "price": product["price"], "discount_price": product["discount_price"] or "",
        "stock": product["stock"], "category_id": product["category_id"],
    }


def read_product_form(existing=None):
    """Validate the admin product form, then save the uploaded image.

    The image is only saved once every other field is valid, so a failed
    submit never leaves an unused file behind. With no new image, the
    "image" key is left out, which keeps the current image on edit.
    Returns (data, errors).
    """
    data = request.form.to_dict()
    data.pop("image", None)   # the image only ever comes from the file upload
    _, errors = validate_product_payload(data, require_all=True, existing=existing)
    if not errors:
        try:
            image_path = save_product_image(request.files.get("image"))
        except ValueError as error:
            errors["image"] = str(error)
        else:
            if image_path:
                data["image"] = image_path
    return data, errors


@admin_bp.route("/admin")
@login_required
@admin_required
def admin_overview():
    """Admin overview: totals + the 10 newest orders."""
    recent_orders = get_all_orders(page=1, per_page=10)[0]
    return render_template("admin.html", stats=get_admin_stats(), recent_orders=recent_orders)


@admin_bp.route("/admin/products")
@login_required
@admin_required
def admin_products():
    """Paginated product list with edit/delete actions."""
    products_page, total, total_pages, page = admin_list_products(page=read_page_param())
    return render_template("admin_products.html", products=products_page, total_count=total,
                           page=page, total_pages=total_pages,
                           page_window=build_page_window(page, total_pages))


@admin_bp.route("/admin/products/new", methods=["GET", "POST"])
@login_required
@admin_required
def admin_product_new():
    """Create a product (multipart form with optional image)."""
    errors = {}
    if request.method == "POST":
        data, errors = read_product_form()
        if not errors:
            success, message, _ = admin_create_product(data)
            flash_result(success, message)
            if success:
                return redirect(url_for("admin.admin_products"))
        else:
            flash("Please fix the errors below.", "error")

    return render_template("admin_product_form.html", is_edit=False, product=None,
                           values=product_form_values(), errors=errors)


@admin_bp.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def admin_product_edit(product_id):
    """Edit a product. Leaving the image empty keeps the current one."""
    product = admin_get_product(product_id)
    if product is None:
        abort(404)

    errors = {}
    if request.method == "POST":
        data, errors = read_product_form(existing=product)
        if not errors:
            success, message = admin_update_product(product_id, data)
            flash_result(success, message)
            if success:
                return redirect(url_for("admin.admin_products"))
        else:
            flash("Please fix the errors below.", "error")

    return render_template("admin_product_form.html", is_edit=True, product=product,
                           values=product_form_values(product), errors=errors)


@admin_bp.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_product_delete(product_id):
    """Delete a product (refused if it appears in orders)."""
    flash_result(*admin_delete_product(product_id))
    return redirect(url_for("admin.admin_products"))


@admin_bp.route("/admin/categories", methods=["GET", "POST"])
@login_required
@admin_required
def admin_categories():
    """List categories; POST adds a new one."""
    if request.method == "POST":
        flash_result(*admin_create_category(request.form.get("name")))
        return redirect(url_for("admin.admin_categories"))
    return render_template("admin_categories.html", categories=get_categories_with_counts(),
                           editing_id=None)


@admin_bp.route("/admin/categories/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def admin_category_edit(category_id):
    """GET: show the category list with this row in edit mode. POST: save."""
    if get_category_by_id(category_id) is None:
        abort(404)
    if request.method == "POST":
        success, message = admin_update_category(category_id, request.form.get("name"))
        flash_result(success, message)
        if success:
            return redirect(url_for("admin.admin_categories"))
    return render_template("admin_categories.html", categories=get_categories_with_counts(),
                           editing_id=category_id)


@admin_bp.route("/admin/categories/<int:category_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_category_delete(category_id):
    """Delete a category (refused while products use it)."""
    flash_result(*admin_delete_category(category_id))
    return redirect(url_for("admin.admin_categories"))


@admin_bp.route("/admin/orders")
@login_required
@admin_required
def admin_orders():
    """All orders, optionally filtered by ?status=..."""
    status = request.args.get("status", "")
    if status not in ORDER_STATUSES:
        status = ""
    orders_page, total, total_pages, page = get_all_orders(
        page=read_page_param(), status=status or None)
    return render_template("admin_orders.html", orders=orders_page, total_count=total,
                           page=page, total_pages=total_pages, status=status,
                           statuses=ORDER_STATUSES,
                           page_window=build_page_window(page, total_pages))


@admin_bp.route("/admin/orders/<int:order_id>", methods=["GET", "POST"])
@login_required
@admin_required
def admin_order_detail(order_id):
    """Order detail for admins; POST changes the status."""
    if request.method == "POST":
        flash_result(*admin_update_order_status(order_id, request.form.get("status", "")))
        return redirect(url_for("admin.admin_order_detail", order_id=order_id))
    order = admin_get_order(order_id)
    if order is None:
        abort(404)
    return render_template("admin_order_detail.html", order=order, statuses=ORDER_STATUSES)


@admin_bp.route("/admin/customers")
@login_required
@admin_required
def admin_customers():
    """All customer accounts with their order counts."""
    customers, total, total_pages, page = get_all_customers(page=read_page_param())
    return render_template("admin_customers.html", customers=customers, total_count=total,
                           page=page, total_pages=total_pages,
                           page_window=build_page_window(page, total_pages))


@admin_bp.route("/admin/customers/<int:user_id>")
@login_required
@admin_required
def admin_customer_detail(user_id):
    """One customer's profile and full order history."""
    customer = admin_get_customer(user_id)
    if customer is None:
        abort(404)
    return render_template("admin_customer_detail.html", customer=customer)


@admin_bp.route("/admin/inventory")
@login_required
@admin_required
def admin_inventory():
    """Stock overview: all products, low stock and out of stock."""
    return render_template("admin_inventory.html",
                           products=get_inventory_products(),
                           low_stock=get_low_stock_products(),
                           out_of_stock=get_out_of_stock_products(),
                           threshold=LOW_STOCK_THRESHOLD)


@admin_bp.route("/admin/inventory/<int:product_id>/stock", methods=["POST"])
@login_required
@admin_required
def admin_inventory_update(product_id):
    """Set one product's stock from the inventory table."""
    flash_result(*admin_update_product_stock(product_id, request.form.get("stock")))
    return redirect(url_for("admin.admin_inventory"))


def read_coupon_form():
    """The coupon fields from the submitted form, in helper-argument order."""
    return (request.form.get("code"), request.form.get("discount_percentage"),
            request.form.get("expiry_date"), request.form.get("is_active") is not None)


@admin_bp.route("/admin/coupons", methods=["GET", "POST"])
@login_required
@admin_required
def admin_coupons():
    """List coupons; POST creates one."""
    if request.method == "POST":
        flash_result(*admin_create_coupon(*read_coupon_form()))
        return redirect(url_for("admin.admin_coupons"))
    return render_template("admin_coupons.html", coupons=get_all_coupons(), today=date.today())


@admin_bp.route("/admin/coupons/<int:coupon_id>/update", methods=["POST"])
@login_required
@admin_required
def admin_coupon_update(coupon_id):
    """Save the inline edit of one coupon."""
    flash_result(*admin_update_coupon(coupon_id, *read_coupon_form()))
    return redirect(url_for("admin.admin_coupons"))


@admin_bp.route("/admin/coupons/<int:coupon_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_coupon_delete(coupon_id):
    """Delete a coupon."""
    flash_result(*admin_delete_coupon(coupon_id))
    return redirect(url_for("admin.admin_coupons"))
