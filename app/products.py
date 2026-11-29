"""
products.py — Product catalogue (Stage 3).

Helpers that read products/categories from MySQL, price helpers used by the
templates, pagination helpers, and the "main" blueprint:
    /                       homepage sections
    /products               listing with search, category filter, sort, pagination
    /products/<id>          product detail page
"""

from flask import Blueprint, abort, render_template, request
from flask_login import current_user

from .db import close_db_connection, fetch_all, fetch_one, get_db_connection

main_bp = Blueprint("main", __name__)


# ---------- SQL building blocks shared with cart, dashboard, admin and api ----------

# Columns we select for product cards and detail pages, plus the category name.
PRODUCT_COLUMNS = """
    p.id, p.name, p.description, p.price, p.discount_price, p.image,
    p.stock, p.category_id, p.created_at, c.name AS category_name
"""


# SQL version of get_effective_price(): the discount only counts when it is
# set AND actually lower than the normal price.
EFFECTIVE_PRICE_SQL = """
    CASE WHEN p.discount_price IS NOT NULL AND p.discount_price < p.price
         THEN p.discount_price ELSE p.price END
"""


# Allowed sort options -> ORDER BY clause. Only these fixed strings ever reach
# the SQL, so a user can't inject anything through ?sort=...
# "p.id" is a tie-breaker so pagination order is stable when values are equal.
SORT_OPTIONS = {
    "newest": "p.created_at DESC, p.id DESC",
    "price_asc": EFFECTIVE_PRICE_SQL + " ASC, p.id ASC",
    "price_desc": EFFECTIVE_PRICE_SQL + " DESC, p.id DESC",
}


DEFAULT_SORT = "newest"


def get_all_categories():
    """Return every category as a list of {id, name} dicts, sorted by id."""
    return fetch_all("SELECT id, name FROM categories ORDER BY id")


def get_category_by_id(category_id):
    """Return one category dict, or None if it doesn't exist."""
    return fetch_one("SELECT id, name FROM categories WHERE id = %s", (category_id,))


def get_product_by_id(product_id):
    """Return one product (with its category name), or None."""
    return fetch_one(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.id = %s",
        (product_id,),
    )


def is_discounted(product):
    """True if the product has a discount price lower than its normal price."""
    discount = product.get("discount_price")
    return discount is not None and discount < product["price"]


def get_effective_price(product):
    """Return the price the customer actually pays (discount if valid, else price)."""
    return product["discount_price"] if is_discounted(product) else product["price"]


def get_discount_percent(product):
    """Return the whole-number percentage saved, e.g. 20 for 20% off (0 if none)."""
    if not is_discounted(product) or product["price"] <= 0:
        return 0
    saved = product["price"] - product["discount_price"]
    return round(saved * 100 / product["price"])


def escape_like(text):
    """Escape the LIKE wildcards % and _ so they are searched literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_products(search=None, category_id=None, sort=None, page=1, per_page=12):
    """Return (products_list, total_count, total_pages) for the listing page.

    search      -> case-insensitive match on the product name
    category_id -> only products in that category
    sort        -> 'newest' (default), 'price_asc' or 'price_desc'
    page        -> 1-based page number
    """
    # Build the WHERE clause from fixed pieces; the user's values only ever go
    # into the params list, never into the SQL text itself.
    conditions = []
    params = []
    if search:
        conditions.append("LOWER(p.name) LIKE LOWER(%s)")
        params.append("%" + escape_like(search) + "%")
    if category_id is not None:
        conditions.append("p.category_id = %s")
        params.append(category_id)
    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    order_sql = SORT_OPTIONS.get(sort, SORT_OPTIONS[DEFAULT_SORT])

    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        # 1) How many products match in total? (needed for pagination)
        cursor.execute(f"SELECT COUNT(*) AS total FROM products p {where_sql}", params)
        total_count = cursor.fetchone()["total"]
        total_pages = max(1, -(-total_count // per_page))  # ceiling division

        # 2) Fetch just the rows for the requested page.
        offset = (page - 1) * per_page
        cursor.execute(
            f"SELECT {PRODUCT_COLUMNS} FROM products p "
            "LEFT JOIN categories c ON c.id = p.category_id "
            f"{where_sql} ORDER BY {order_sql} LIMIT %s OFFSET %s",
            params + [per_page, offset],
        )
        products = cursor.fetchall()
    finally:
        close_db_connection(conn)

    return products, total_count, total_pages


def get_featured_products(limit=8):
    """Return the newest in-stock products."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.stock > 0 ORDER BY p.created_at DESC, p.id DESC LIMIT %s",
        (limit,),
    )


def get_new_arrivals(limit=8):
    """Return the most recently added products (in stock or not)."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "ORDER BY p.created_at DESC, p.id DESC LIMIT %s",
        (limit,),
    )


def get_popular_products(limit=8):
    """Return a random selection of in-stock products."""
    # TODO: later replace with order-count-based popularity when we have enough order data
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.stock > 0 ORDER BY RAND() LIMIT %s",
        (limit,),
    )


def get_discounted_products(limit=8):
    """Return products whose discount price is lower than their normal price."""
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.discount_price IS NOT NULL AND p.discount_price < p.price "
        "ORDER BY p.created_at DESC, p.id DESC LIMIT %s",
        (limit,),
    )


def get_related_products(category_id, exclude_product_id, limit=4):
    """Return other products from the same category (excluding the current one)."""
    if category_id is None:
        return []
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM products p "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE p.category_id = %s AND p.id <> %s "
        "ORDER BY p.created_at DESC, p.id DESC LIMIT %s",
        (category_id, exclude_product_id, limit),
    )


def record_recently_viewed(user_id, product_id):
    """Remember that a user viewed a product (refreshes the time if seen before)."""
    if user_id is None:
        return
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # UNIQUE(user_id, product_id) means a repeat view updates the existing
        # row instead of adding a duplicate.
        cursor.execute(
            "INSERT INTO recently_viewed (user_id, product_id) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE viewed_at = CURRENT_TIMESTAMP",
            (user_id, product_id),
        )
        conn.commit()
    finally:
        close_db_connection(conn)


def get_recently_viewed(user_id, limit=8):
    """Return the user's recently viewed products, most recent first."""
    if user_id is None:
        return []
    return fetch_all(
        f"SELECT {PRODUCT_COLUMNS} FROM recently_viewed rv "
        "JOIN products p ON p.id = rv.product_id "
        "LEFT JOIN categories c ON c.id = p.category_id "
        "WHERE rv.user_id = %s ORDER BY rv.viewed_at DESC, rv.id DESC LIMIT %s",
        (user_id, limit),
    )


def parse_positive_int(value, default=None):
    """Turn a query-string value into an int >= 1, or return default."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return number if number >= 1 else default


def build_page_window(current_page, total_pages, radius=2):
    """Return the page numbers to show, with None where '…' should appear.

    Example: current 6 of 12 -> [1, None, 4, 5, 6, 7, 8, None, 12]
    """
    pages = []
    for number in range(1, total_pages + 1):
        is_edge = number == 1 or number == total_pages
        is_near = abs(number - current_page) <= radius
        if is_edge or is_near:
            pages.append(number)
        elif pages and pages[-1] is not None:
            pages.append(None)  # gap marker (only one in a row)
    return pages


@main_bp.app_template_filter("pkr")
def format_pkr(amount):
    """Jinja filter: 3999 -> 'Rs. 3,999' (drops .00, keeps real paisa)."""
    if amount is None:
        return ""
    amount = float(amount)
    if amount.is_integer():
        return f"Rs. {amount:,.0f}"
    return f"Rs. {amount:,.2f}"


@main_bp.route("/")
def index():
    """Homepage with product sections pulled from the database."""
    recently_viewed = []
    if current_user.is_authenticated:
        recently_viewed = get_recently_viewed(current_user.id)

    return render_template(
        "index.html",
        featured=get_featured_products(),
        discounted=get_discounted_products(),
        new_arrivals=get_new_arrivals(),
        popular=get_popular_products(),
        recently_viewed=recently_viewed,
    )


@main_bp.route("/products")
def products():
    """Product listing with search, category filter, sort and pagination."""
    # --- Read and clean the query-string values ---
    search = request.args.get("q", "").strip()[:100]  # cap length
    category_id = parse_positive_int(request.args.get("category"))
    sort = request.args.get("sort", DEFAULT_SORT)
    if sort not in SORT_OPTIONS:
        sort = DEFAULT_SORT
    page = parse_positive_int(request.args.get("page"), default=1)

    product_list, total_count, total_pages = get_products(
        search=search or None, category_id=category_id, sort=sort, page=page)

    # If someone asks for page 99 of 2, show the last real page instead.
    if page > total_pages:
        page = total_pages
        product_list, total_count, total_pages = get_products(
            search=search or None, category_id=category_id, sort=sort, page=page)

    # Page heading depends on what the user is looking at.
    category = get_category_by_id(category_id) if category_id else None
    if search:
        heading = f"Search results for '{search}'"
    elif category:
        heading = category["name"]
    else:
        heading = "All Products"

    return render_template(
        "products.html",
        products=product_list,
        total_count=total_count,
        page=page,
        total_pages=total_pages,
        page_window=build_page_window(page, total_pages),
        heading=heading,
        # current filter state, used to pre-fill the form and build page links
        search=search,
        category_id=category_id,
        sort=sort,
    )


@main_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    """Single product page."""
    # Imported here, not at the top of the file: cart.py and orders.py import
    # from products.py, so a top-level import would be circular.
    from .cart import is_product_in_cart, is_product_in_wishlist
    from .orders import (get_product_rating_summary, get_product_reviews,
                        has_user_purchased_product, has_user_reviewed_product)

    product = get_product_by_id(product_id)
    if product is None:
        abort(404)

    if current_user.is_authenticated:
        record_recently_viewed(current_user.id, product_id)

    related = get_related_products(product["category_id"], product_id)

    # Informational notes under the buttons ("Already in your cart.")
    in_cart = in_wishlist = False
    if current_user.is_authenticated:
        in_cart = is_product_in_cart(current_user.id, product_id)
        in_wishlist = is_product_in_wishlist(current_user.id, product_id)

    # Reviews (Stage 5)
    reviews = get_product_reviews(product_id)
    summary = get_product_rating_summary(product_id)
    already_reviewed = False
    can_review = False
    if current_user.is_authenticated:
        already_reviewed = has_user_reviewed_product(current_user.id, product_id)
        can_review = (not already_reviewed
                      and has_user_purchased_product(current_user.id, product_id))

    return render_template("product_detail.html", product=product, related=related,
                           in_cart=in_cart, in_wishlist=in_wishlist,
                           reviews=reviews, summary=summary,
                           can_review=can_review, already_reviewed=already_reviewed)


# Make the price helpers callable inside every template (including macros).
main_bp.add_app_template_global(is_discounted)
main_bp.add_app_template_global(get_effective_price)
main_bp.add_app_template_global(get_discount_percent)
