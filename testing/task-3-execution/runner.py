"""
runner.py — Task 3 execution of the 12 black-box test cases from
testing/task-1-blackbox/test-cases.md, at the HTTP level.

Run from the project root while the app is running (python run.py):

    python testing/task-3-execution/runner.py

It writes execution-results.json next to this file and prints a one-line summary.

Re-runnable: test users are deleted before and after the run, and the stock of
every product is saved first and restored at the end. The orders placed by the
tests change stock, and the BVA/DT cases change product #9's stock on the
admin inventory page, exactly as the test cases describe. If a previous run
crashed before restoring, the leftover snapshot file is used to restore first.
"""

import html
import json
import os
import re
import sys
from datetime import datetime

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, PROJECT_ROOT)              # so "app.db" can be imported

from app.db import close_db_connection, get_db_connection  # noqa: E402

# The app's address. 127.0.0.1 is the same local server as http://localhost:5000,
# but on Windows "localhost" tries IPv6 (::1) first and Flask's development server
# only listens on IPv4, which adds about 2 seconds to every request.
# Override with:  set DARAZ_BASE_URL=http://localhost:5000
BASE_URL = os.environ.get("DARAZ_BASE_URL", "http://127.0.0.1:5000")
RESULTS_FILE = os.path.join(HERE, "execution-results.json")
SNAPSHOT_FILE = os.path.join(HERE, ".stock-snapshot.json")

ADMIN = ("admin@daraz.local", "admin123")
BUYER = ("qa_buyer", "qa_buyer@example.com", "Buyer@2024")     # shared test customer
EP_USERS = [("ep_user_one", "ep001@example.com"), ("ep_user_two", "ep002@example.com")]
ADDRESS = "House 12, Street 4, Gulberg III, Lahore"

YOGA_MAT, CRICKET_BAT, BASMATI, EARBUDS, GHEE = 10, 9, 11, 1, 12   # seeded product ids


# =====================================================================
# Database helpers (setup / cleanup only — the tests themselves use HTTP)
# =====================================================================

def db_query(sql, params=()):
    """Run one SQL statement; return rows for SELECTs, commit otherwise."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall() if cursor.with_rows else None
        conn.commit()
        return rows
    finally:
        close_db_connection(conn)


def reset_test_user(username, email):
    """Delete a leftover test user (cart, wishlist, orders and reviews cascade)."""
    db_query("DELETE FROM users WHERE (username = %s OR email = %s) AND role = 'customer'",
             (username, email))


def user_id_of(email):
    rows = db_query("SELECT id FROM users WHERE email = %s", (email,))
    return rows[0]["id"] if rows else None


def clear_cart(email):
    """Empty a test user's cart (a precondition of several cases)."""
    db_query("DELETE ci FROM cart_items ci JOIN users u ON u.id = ci.user_id WHERE u.email = %s",
             (email,))


def save_stock_snapshot():
    """Remember every product's stock (restoring a crashed run's snapshot first)."""
    if os.path.exists(SNAPSHOT_FILE):
        restore_stock_snapshot()
    rows = db_query("SELECT id, stock FROM products")
    with open(SNAPSHOT_FILE, "w", encoding="utf-8") as f:
        json.dump({str(r["id"]): r["stock"] for r in rows}, f)


def restore_stock_snapshot():
    """Put every product's stock back to the saved values, then delete the snapshot."""
    if not os.path.exists(SNAPSHOT_FILE):
        return
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        snapshot = json.load(f)
    for product_id, stock in snapshot.items():
        db_query("UPDATE products SET stock = %s WHERE id = %s", (stock, int(product_id)))
    os.remove(SNAPSHOT_FILE)


# =====================================================================
# HTTP helpers
# =====================================================================

def fetch_csrf_token(session, url):
    """GET a page and return the CSRF token from its form (or None)."""
    page = session.get(BASE_URL + url).text
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page)
    return match.group(1) if match else None


def post_form(session, form_page, action, data, referer=None):
    """Submit a form like a browser: read the token from form_page, then POST to action."""
    data = dict(data, csrf_token=fetch_csrf_token(session, form_page))
    headers = {"Referer": BASE_URL + referer} if referer else {}
    return session.post(BASE_URL + action, data=data, headers=headers)


def flashes(page_html):
    """Return the flash messages on a page as (category, text) pairs."""
    found = re.findall(r'class="flash (flash-\w+)" role="alert">\s*(.*?)\s*</div>', page_html, re.S)
    return [(category, html.unescape(text)) for category, text in found]


def login_as(session, email, password):
    """Log in through the real login form. Returns True on success."""
    logout(session)
    response = post_form(session, "/login", "/login", {"email": email, "password": password})
    return "Welcome back" in response.text and not response.url.endswith("/login")


def logout(session):
    session.get(BASE_URL + "/logout")


def register(session, username, email, password):
    """Register an account through the real registration form."""
    return post_form(session, "/register", "/register", {
        "username": username, "email": email, "password": password, "confirm_password": password})


def admin_set_stock(admin_session, product_id, stock):
    """Admin step: set a product's stock on /admin/inventory."""
    return post_form(admin_session, "/admin/inventory", f"/admin/inventory/{product_id}/stock",
                     {"stock": str(stock)})


def add_to_cart(session, product_id, quantity):
    return post_form(session, f"/products/{product_id}", f"/cart/add/{product_id}",
                     {"quantity": str(quantity)}, referer=f"/products/{product_id}")


def place_order(session, address=ADDRESS):
    """Submit the checkout form. Returns the response (after redirects)."""
    return post_form(session, "/checkout", "/checkout", {"delivery_address": address})


def order_id_from(response):
    match = re.search(r"/orders/confirmation/(\d+)$", response.url)
    return int(match.group(1)) if match else None


def buyer_session():
    """A logged-in session for the shared test customer, with an empty cart."""
    session = requests.Session()
    if not login_as(session, BUYER[1], BUYER[2]):
        raise RuntimeError("could not log in as the test customer")
    clear_cart(BUYER[1])
    return session


def admin_session():
    session = requests.Session()
    if not login_as(session, *ADMIN):
        raise RuntimeError("could not log in as the admin")
    return session


def result(tc_id, expected, actual, passed, notes=""):
    return {"id": tc_id, "expected": expected, "actual": actual,
            "status": "PASS" if passed else "FAIL", "notes": notes}


# =====================================================================
# Test cases (one function each, same IDs as Task 1)
# =====================================================================

def tc_ep_001():
    username, email = EP_USERS[0]
    reset_test_user(username, email)
    session = requests.Session()
    response = register(session, username, email, "Pak123")
    errors = [html.unescape(e) for e in
              re.findall(r'class="field-error" data-field="password">([^<]+)<', response.text)]
    created = user_id_of(email) is not None
    passed = "Password must be at least 8 characters." in errors and not created
    return result("TC-EP-001",
                  "Form shown again with 'Password must be at least 8 characters.' under #password; no account created",
                  f"HTTP {response.status_code} on {response.url.replace(BASE_URL, '')}; "
                  f"password field errors: {errors}; account created: {created}",
                  passed, "Visual styling (red text under the field) was not checked programmatically.")


def tc_ep_002():
    username, email = EP_USERS[1]
    reset_test_user(username, email)
    session = requests.Session()
    response = register(session, username, email, "Karachi2024")
    messages = flashes(response.text)
    landed = response.url.replace(BASE_URL, "")
    passed = landed == "/login" and ("flash-success", "Account created. Please log in.") in messages
    return result("TC-EP-002",
                  "Redirect to /login with 'Account created. Please log in.'",
                  f"Landed on {landed}; flash messages: {messages}", passed)


def tc_bva_001():
    admin = admin_session()
    admin_set_stock(admin, CRICKET_BAT, 10)                  # BVA setup
    session = buyer_session()
    response = add_to_cart(session, CRICKET_BAT, 11)
    messages = flashes(response.text)
    in_cart = db_query("SELECT COUNT(*) AS n FROM cart_items WHERE user_id = %s",
                       (user_id_of(BUYER[1]),))[0]["n"]
    passed = ("flash-error", "Only 10 available in stock.") in messages and in_cart == 0
    return result("TC-BVA-001",
                  "'Only 10 available in stock.' and nothing added to the cart",
                  f"Flash messages: {messages}; cart rows: {in_cart}", passed,
                  "Product #9 stock set to 10 through /admin/inventory first (restored after the run).")


def tc_bva_002():
    admin = admin_session()
    admin_set_stock(admin, CRICKET_BAT, 10)                  # BVA setup
    session = buyer_session()
    response = add_to_cart(session, CRICKET_BAT, 10)
    badge = re.search(r'id="cart-count" class="[^"]*">(\d+)<', response.text)
    badge_value = badge.group(1) if badge else None
    passed = badge_value == "10"
    return result("TC-BVA-002", "Navbar cart badge #cart-count shows 10",
                  f"#cart-count shows {badge_value}; flash messages: {flashes(response.text)}", passed,
                  "Product #9 stock set to 10 through /admin/inventory first (restored after the run).")


def tc_dt_001():
    session = buyer_session()
    add_to_cart(session, YOGA_MAT, 1)
    orders_before = db_query("SELECT COUNT(*) AS n FROM orders WHERE user_id = %s",
                             (user_id_of(BUYER[1]),))[0]["n"]
    response = place_order(session, "Gulberg 3")
    orders_after = db_query("SELECT COUNT(*) AS n FROM orders WHERE user_id = %s",
                            (user_id_of(BUYER[1]),))[0]["n"]
    messages = flashes(response.text)
    passed = ("flash-error", "Delivery address must be at least 10 characters.") in messages \
        and orders_after == orders_before
    return result("TC-DT-001",
                  "'Delivery address must be at least 10 characters.'; no order created",
                  f"Flash messages: {messages}; orders before/after: {orders_before}/{orders_after}", passed)


def tc_dt_002():
    admin = admin_session()
    original = db_query("SELECT stock FROM products WHERE id = %s", (CRICKET_BAT,))[0]["stock"]
    if original < 3:
        admin_set_stock(admin, CRICKET_BAT, 8)               # so 3 can be added first
    session = buyer_session()
    add_to_cart(session, CRICKET_BAT, 3)
    admin_set_stock(admin, CRICKET_BAT, 2)                   # stock drops after adding
    orders_before = db_query("SELECT COUNT(*) AS n FROM orders WHERE user_id = %s",
                             (user_id_of(BUYER[1]),))[0]["n"]
    response = place_order(session)
    orders_after = db_query("SELECT COUNT(*) AS n FROM orders WHERE user_id = %s",
                            (user_id_of(BUYER[1]),))[0]["n"]
    messages = flashes(response.text)
    passed = ("flash-error", "Only 2 available for 'Professional Cricket Bat'.") in messages \
        and orders_after == orders_before
    return result("TC-DT-002",
                  "'Only 2 available for 'Professional Cricket Bat'.'; no order created",
                  f"Flash messages: {messages}; orders before/after: {orders_before}/{orders_after}", passed,
                  "Product #9 stock lowered to 2 through /admin/inventory after adding 3 (restored after the run).")


def tc_st_001():
    session = buyer_session()
    add_to_cart(session, YOGA_MAT, 1)
    order_id = order_id_from(place_order(session))
    if order_id is None:
        raise RuntimeError("precondition failed: could not place the Pending order")
    response = post_form(session, f"/orders/{order_id}", f"/orders/{order_id}/cancel", {})
    status = re.search(r'id="order-detail-status" class="[^"]*">([^<]+)<', response.text)
    status_text = status.group(1).strip() if status else None
    passed = status_text == "Cancelled"
    return result("TC-ST-001", "#order-detail-status shows Cancelled",
                  f"Order #{order_id}: #order-detail-status shows {status_text}; "
                  f"flash messages: {flashes(response.text)}", passed,
                  "The browser confirm() dialog is client-side only; at HTTP level the cancel form is posted directly.")


def tc_st_002():
    session = buyer_session()
    add_to_cart(session, YOGA_MAT, 1)
    order_id = order_id_from(place_order(session))
    if order_id is None:
        raise RuntimeError("precondition failed: could not place the order")
    admin = admin_session()
    for status in ("Processing", "Shipped"):
        post_form(admin, f"/admin/orders/{order_id}", f"/admin/orders/{order_id}", {"status": status})
    page = session.get(f"{BASE_URL}/orders/{order_id}").text
    has_button = 'id="cancel-order-btn"' in page
    note = re.search(r'id="cannot-cancel-note"[^>]*>\s*(.*?)\s*</p>', page, re.S)
    note_text = " ".join(note.group(1).split()) if note else None
    passed = not has_button and note_text == "This order is shipped and can no longer be cancelled."
    return result("TC-ST-002",
                  "No #cancel-order-btn; #cannot-cancel-note says 'This order is shipped and can no longer be cancelled.'",
                  f"Order #{order_id}: cancel button present: {has_button}; note: {note_text!r}", passed)


def tc_sb_001():
    session = requests.Session()
    clear_cart(BUYER[1])
    if not login_as(session, BUYER[1], BUYER[2]):                       # step 1
        raise RuntimeError("login step failed")
    search = session.get(BASE_URL + "/products", params={"q": "rice"}).text   # step 2
    if f'data-product-id="{BASMATI}"' not in search:
        raise RuntimeError("search step failed: Basmati Rice 5kg not in the results")
    add_to_cart(session, BASMATI, 2)                                   # steps 3–4
    session.get(BASE_URL + "/cart")                                    # step 5
    response = place_order(session)                                    # step 6
    total = re.search(r'id="order-confirmation-total">([^<]+)<', response.text)
    total_text = total.group(1) if total else None
    passed = total_text == "Rs. 4,300"
    return result("TC-SB-001", "#order-confirmation-total shows Rs. 4,300",
                  f"Landed on {response.url.replace(BASE_URL, '')}; #order-confirmation-total = {total_text}",
                  passed)


def tc_sb_002():
    session = buyer_session()
    post_form(session, "/products/1", "/checkout/remove-coupon", {})   # no coupon applied
    add_to_cart(session, EARBUDS, 1)
    response = post_form(session, "/checkout", "/checkout/apply-coupon", {"coupon_code": "WELCOME10"})
    total = re.search(r'id="checkout-total">([^<]+)<', response.text)
    total_text = total.group(1) if total else None
    passed = total_text == "Rs. 3,599.10"
    session.post(BASE_URL + "/checkout/remove-coupon",                 # tidy the session
                 data={"csrf_token": fetch_csrf_token(session, "/checkout")})
    return result("TC-SB-002", "#checkout-total shows Rs. 3,599.10",
                  f"#checkout-total = {total_text}; flash messages: {flashes(response.text)}", passed)


def tc_eg_001():
    session = buyer_session()
    add_to_cart(session, GHEE, 1)
    if order_id_from(place_order(session)) is None:
        raise RuntimeError("precondition failed: could not place the order for product #12")
    buyer_id = user_id_of(BUYER[1])
    db_query("DELETE FROM reviews WHERE user_id = %s AND product_id = %s", (buyer_id, GHEE))
    # Two "tabs": load the product page twice before either review is submitted.
    token_tab_a = fetch_csrf_token(session, f"/products/{GHEE}")
    token_tab_b = fetch_csrf_token(session, f"/products/{GHEE}")
    session.post(f"{BASE_URL}/products/{GHEE}/reviews",
                 data={"rating": "5", "comment": "Pure and fresh, will buy again.", "csrf_token": token_tab_a})
    response = session.post(f"{BASE_URL}/products/{GHEE}/reviews",
                            data={"rating": "4", "comment": "Second attempt at a review.",
                                  "csrf_token": token_tab_b})
    messages = flashes(response.text)
    reviews = db_query("SELECT COUNT(*) AS n FROM reviews WHERE user_id = %s AND product_id = %s",
                       (buyer_id, GHEE))[0]["n"]
    passed = ("flash-error", "You have already reviewed this product.") in messages and reviews == 1
    return result("TC-EG-001",
                  "Tab B shows 'You have already reviewed this product.'; only one review stored",
                  f"Flash messages after tab B: {messages}; reviews by this customer: {reviews}", passed,
                  "The two tabs are two form loads in one session, each with its own CSRF token.")


def tc_eg_002():
    session = requests.Session()
    response = session.get(BASE_URL + "/products", params={"q": "' OR '1'='1"})
    message = re.search(r'id="no-results-message">([^<]+)<', response.text)
    cards = len(re.findall(r'class="product-card" data-product-id=', response.text))
    passed = response.status_code == 200 and message and message.group(1) == "No products found." and cards == 0
    return result("TC-EG-002", "Page loads (200) and shows #no-results-message 'No products found.'",
                  f"HTTP {response.status_code}; #no-results-message = "
                  f"{message.group(1) if message else None!r}; product cards shown: {cards}", bool(passed))


TEST_CASES = [tc_ep_001, tc_ep_002, tc_bva_001, tc_bva_002, tc_dt_001, tc_dt_002,
              tc_st_001, tc_st_002, tc_sb_001, tc_sb_002, tc_eg_001, tc_eg_002]


# =====================================================================
# Main
# =====================================================================

def setup():
    """Fresh test accounts and a stock snapshot before the run."""
    save_stock_snapshot()
    for username, email in EP_USERS + [BUYER[:2]]:
        reset_test_user(username, email)
    response = register(requests.Session(), *BUYER)
    if user_id_of(BUYER[1]) is None:
        raise RuntimeError(f"could not register the test customer (HTTP {response.status_code})")


def cleanup():
    """Remove test accounts (and their carts/orders/reviews) and restore stock."""
    for username, email in EP_USERS + [BUYER[:2]]:
        reset_test_user(username, email)
    restore_stock_snapshot()


def main():
    try:
        requests.get(BASE_URL + "/", timeout=5)
    except requests.RequestException:
        print(f"The app is not reachable at {BASE_URL}. Start it first with: python run.py")
        sys.exit(1)

    results = []
    setup()
    try:
        for test in TEST_CASES:
            tc_id = test.__name__.replace("tc_", "TC-").replace("_", "-").upper()
            try:
                outcome = test()
            except Exception as error:  # a crashed step is recorded as a failure
                outcome = result(tc_id, "(see test case)", "Exception during execution", False,
                                 f"{type(error).__name__}: {error}")
            results.append(outcome)
            print(f"{outcome['id']:<11} {outcome['status']}", flush=True)
    finally:
        cleanup()

    passed = sum(r["status"] == "PASS" for r in results)
    report = {
        "executed_at": datetime.now().isoformat(timespec="seconds"),
        "base_url": BASE_URL,
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"{len(results)} cases executed — {passed} PASS, {len(results) - passed} FAIL")


if __name__ == "__main__":
    main()
