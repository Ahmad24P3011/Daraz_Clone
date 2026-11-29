"""
api.py — JSON REST API for Postman and JMeter (Stage 7). Blueprint "api".

    GET    /api                    describe the endpoints
    GET    /api/products           public, read-only (JMeter target)
    GET    /api/products/<id>      public
    POST   /api/products           admin session
    PUT    /api/products/<id>      admin session
    DELETE /api/products/<id>      admin session

API routes rely on session auth; CSRF is exempted so Postman can call them
with just the session cookie. (GET routes are read-only and never need CSRF;
the write routes are exempted by register_csrf_exemptions() below, which
create_app() calls once.) Every write calls the same helpers as the admin pages.
"""

from decimal import Decimal

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user

from .admin import (UPDATABLE_PRODUCT_FIELDS, admin_create_product, admin_delete_product,
                   admin_get_product, admin_update_product, validate_product_payload)
from .db import fetch_all
from .products import PRODUCT_COLUMNS, get_effective_price

api_bp = Blueprint("api", __name__)


# ---------- API helpers ----------

def api_json(data, status=200):
    """Return data as a JSON response with the given HTTP status code."""
    response = jsonify(data)
    response.status_code = status
    return response


def api_require_admin():
    """Return an error response if the caller isn't a logged-in admin, else None."""
    if not current_user.is_authenticated:
        return api_json({"error": "Authentication required."}, 401)
    if current_user.role != "admin":
        return api_json({"error": "Admin access required."}, 403)
    return None


def _money(value):
    """Decimal -> '1234.50' (string, so no floating-point rounding in JSON)."""
    return None if value is None else f"{Decimal(value):.2f}"


def serialize_product(product_row):
    """Turn a product row into a JSON-friendly dict."""
    return {
        "id": product_row["id"],
        "name": product_row["name"],
        "description": product_row["description"],
        "price": _money(product_row["price"]),
        "discount_price": _money(product_row["discount_price"]),
        "effective_price": _money(get_effective_price(product_row)),
        "stock": product_row["stock"],
        "category_id": product_row["category_id"],
        "category_name": product_row["category_name"],
        "image": product_row["image"],
        "created_at": product_row["created_at"].isoformat() if product_row["created_at"] else None,
    }


def api_get_all_products():
    """All products for GET /api/products — one read-only query."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id ORDER BY p.id"
    )


def read_json_object():
    """Return the request's JSON body if it is a JSON object, else None."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


@api_bp.route("/api")
def api_index():
    """Describe the API (handy starting point in Postman)."""
    return api_json({
        "endpoints": [
            {"method": "GET", "path": "/api/products", "auth": "none"},
            {"method": "GET", "path": "/api/products/<id>", "auth": "none"},
            {"method": "POST", "path": "/api/products", "auth": "admin session"},
            {"method": "PUT", "path": "/api/products/<id>", "auth": "admin session"},
            {"method": "DELETE", "path": "/api/products/<id>", "auth": "admin session"},
        ],
        "postman_auth": (
            "1) GET /login and copy the csrf_token value from the hidden input in the HTML "
            "(the response also sets the session cookie). "
            "2) POST /login as x-www-form-urlencoded with email, password and csrf_token. "
            "The server then sets a logged-in session cookie that Postman reuses "
            "automatically. /api/* requests themselves need no CSRF token."
        ),
    })


@api_bp.route("/api/products", methods=["GET"])
def api_products_list():
    """List every product. Public, read-only — the JMeter load-test target."""
    try:
        products_list = [serialize_product(p) for p in api_get_all_products()]
    except Exception:
        current_app.logger.exception("GET /api/products failed")
        return api_json({"error": "Internal server error."}, 500)
    return api_json({"count": len(products_list), "products": products_list})


@api_bp.route("/api/products/<int:product_id>", methods=["GET"])
def api_product_get(product_id):
    """One product. Public."""
    try:
        product = admin_get_product(product_id)
    except Exception:
        current_app.logger.exception("GET /api/products/%s failed", product_id)
        return api_json({"error": "Internal server error."}, 500)
    if product is None:
        return api_json({"error": "Product not found."}, 404)
    return api_json({"product": serialize_product(product)})


@api_bp.route("/api/products", methods=["POST"])
def api_product_create():
    """Create a product. Admin only."""
    auth_error = api_require_admin()
    if auth_error:
        return auth_error

    data = read_json_object()
    if data is None:
        return api_json({"error": "Invalid JSON body."}, 400)

    is_valid, errors = validate_product_payload(data, require_all=True)
    if not is_valid:
        return api_json({"error": "Validation failed.", "details": errors}, 400)

    try:
        success, message, product_id = admin_create_product(data)
        if not success:
            return api_json({"error": message}, 400)
        product = admin_get_product(product_id)
    except Exception:
        current_app.logger.exception("POST /api/products failed")
        return api_json({"error": "Internal server error."}, 500)
    return api_json({"message": "Product created.", "product": serialize_product(product)}, 201)


@api_bp.route("/api/products/<int:product_id>", methods=["PUT"])
def api_product_update(product_id):
    """Update some or all fields of a product. Admin only."""
    auth_error = api_require_admin()
    if auth_error:
        return auth_error

    try:
        product = admin_get_product(product_id)
        if product is None:
            return api_json({"error": "Product not found."}, 404)

        data = read_json_object()
        if data is None:
            return api_json({"error": "Invalid JSON body."}, 400)
        if not any(field in data for field in UPDATABLE_PRODUCT_FIELDS):
            return api_json({"error": "Validation failed.",
                             "details": {"body": "Provide at least one field to update."}}, 400)

        is_valid, errors = validate_product_payload(data, require_all=False, existing=product)
        if not is_valid:
            return api_json({"error": "Validation failed.", "details": errors}, 400)

        success, message = admin_update_product(product_id, data)
        if not success:
            return api_json({"error": message}, 400)
        product = admin_get_product(product_id)
    except Exception:
        current_app.logger.exception("PUT /api/products/%s failed", product_id)
        return api_json({"error": "Internal server error."}, 500)
    return api_json({"message": "Product updated.", "product": serialize_product(product)})


@api_bp.route("/api/products/<int:product_id>", methods=["DELETE"])
def api_product_delete(product_id):
    """Delete a product. Admin only."""
    auth_error = api_require_admin()
    if auth_error:
        return auth_error

    try:
        if admin_get_product(product_id) is None:
            return api_json({"error": "Product not found."}, 404)
        success, message = admin_delete_product(product_id)
    except Exception:
        current_app.logger.exception("DELETE /api/products/%s failed", product_id)
        return api_json({"error": "Internal server error."}, 500)
    if not success:
        # The product is referenced by orders (ON DELETE RESTRICT).
        return api_json({"error": message}, 409)
    return api_json({"message": "Product deleted."})



def register_csrf_exemptions(csrf):
    """Exempt the three API write routes from CSRF (called once from create_app())."""
    for view in (api_product_create, api_product_update, api_product_delete):
        csrf.exempt(view)
