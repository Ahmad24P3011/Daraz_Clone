# Daraz Clone

A full-stack e-commerce web application inspired by Daraz Pakistan, built with Flask, MySQL and hand-written HTML, CSS and vanilla JavaScript. Customers can browse, search and filter products, manage a cart and a wishlist, check out with Cash on Delivery (with optional discount coupons), track and cancel orders, and review products they bought. Admins manage products, categories, orders, customers, inventory and coupons from a dashboard, and a small JSON REST API exposes the product catalogue. The project is the base application for the **SE3002 Software Quality Engineering, Assignment 3**.

> Educational project. It is not affiliated with Daraz and uses no Daraz branding.

## Features

- **Accounts:** register, log in and log out; view and edit your profile; change your password; customer and admin roles
- **Products:** homepage sections (Featured, Discounted, New Arrivals, Popular, Recently Viewed), product listing with name search, category filter, price and newest sorting, and pagination; product detail page with related products
- **Cart:** add to cart with a quantity picker, increase, decrease and remove items, backend-calculated totals, strict stock checks, and a cart count badge in the navbar
- **Wishlist:** add and remove products; move an item to the cart in a single database transaction
- **Checkout:** Cash on Delivery only; a delivery address is required; the order is placed in one database transaction
- **Orders:** order confirmation, order history, order detail with status tracking (Pending, Processing, Shipped, Delivered, Cancelled), and cancellation of Pending or Processing orders with stock restored
- **Reviews:** 1–5 star ratings with a comment; only customers who bought the product can review it, and only once; average rating per product
- **Coupons:** percentage discount codes, applied at checkout and checked again when the order is placed
- **Customer dashboard:** profile, order, wishlist and recently-viewed counts, recent orders, and wishlist and recently-viewed previews
- **Admin dashboard:** overview stats, product management with image upload, categories, orders and status updates, customers, inventory (low and out of stock) and coupons
- **REST API:** `/api/products` with public reads and admin-only create, update and delete
- **Info pages:** About, Careers, Blog, Sell With Us, Help Center, How to Buy, Returns & Refunds, Privacy Policy, Terms & Conditions, Shipping Policy and Customer Support, all linked from the footer
- **Polish:** custom 404, 403 and 500 pages (JSON on `/api/*`), a mobile hamburger menu, and double-submit protection on every form

## Software Quality Engineering Assignment 3

### Overview

This repository holds two things: the **Daraz Clone** web application described above, and the group's testing work for **SE3002 Software Quality Engineering, Assignment 3 (Practical Testing)**. The application code lives in `app/` and `database/`. Every testing deliverable lives in its own folder under `testing/`, one folder per assignment task. The testing work exercises the running application only; it doesn't change the application code.

### Group members

| Role | Name | Student ID |
|------|------|------------|
| Person A — Test Design Lead | Ahmad | 24P-3040 |
| Person B — Code + Automation Lead, Repo Maintainer, Report Compiler | Ahmad Kazmi | 24P-3011 |
| Person C — QA + Performance Lead | Muhammad Abdullah | 24P-3067 |

### Testing deliverables folder structure

```
testing/
├── task-1-blackbox/       Black-box test cases (12+ cases, 6 techniques)
├── task-2-whitebox/       White-box analysis of validate_order (CFG, V(G), paths)
├── task-3-execution/      Execution runner + report + defect reports
├── task-4-selenium/       Selenium WebDriver (JavaScript) automation
├── task-5-postman/        Postman collection + environment + Newman results
├── task-6-jmeter/         JMeter .jmx test plans + results + comparison
└── task-8-report/         Final consolidated testing report (PDF)
```

### How to run each testing task

Start the application first (`python run.py`, see [Run](#run)) and keep it running in a separate terminal. Run every command below from the project root. Each task folder's own `README.md` has the full details.

| Task | Tool | Prerequisites | Command |
|------|------|---------------|---------|
| Task 3 — Test execution | Python + `requests` | `pip install requests` in the virtual environment | `python testing/task-3-execution/runner.py` |
| Task 4 — Selenium | Node.js 18+, Google Chrome | `cd testing/task-4-selenium` then `npm install` | `npm run test:all` (from `testing/task-4-selenium/`) |
| Task 5 — API testing | Postman or Newman | `npm install -g newman newman-reporter-html` | `newman run testing/task-5-postman/Daraz_Clone_API.postman_collection.json -e testing/task-5-postman/Daraz_Clone_Local.postman_environment.json --reporters cli,html --reporter-html-export testing/task-5-postman/results/newman-report.html` |
| Task 6 — Load testing (5 users) | Apache JMeter 5.6+ | JMeter's `bin` folder on your PATH | `jmeter -n -t testing/task-6-jmeter/products-api-5users.jmx -l testing/task-6-jmeter/results/results-5users.jtl -e -o testing/task-6-jmeter/results/html-5users` |
| Task 6 — Load testing (20 users) | Apache JMeter 5.6+ | JMeter's `bin` folder on your PATH | `jmeter -n -t testing/task-6-jmeter/products-api-20users.jmx -l testing/task-6-jmeter/results/results-20users.jtl -e -o testing/task-6-jmeter/results/html-20users` |

Before re-running JMeter, delete the old `.jtl` files and `html-*` folders in `testing/task-6-jmeter/results/`. JMeter refuses to write a report into a folder that isn't empty. Tasks 1 and 2 are written test designs and need nothing to run.

See `GROUP_CONTRIBUTIONS.md` for the full task ownership breakdown.

## Tech Stack

- **Frontend:** HTML5, CSS3 (hand-written, no frameworks), vanilla JavaScript (only the mobile menu toggle and the form loading state)
- **Backend:** Python 3, Flask, Flask-Login, Flask-Bcrypt, Flask-WTF (CSRF), python-dotenv
- **Database:** MySQL via `mysql-connector-python` (parameterized SQL, no ORM)

## Prerequisites

- Python 3.10+
- MySQL 8+ (the MariaDB 10.4+ bundled with XAMPP also works)
- pip

> **Using XAMPP?** Start **MySQL** in the XAMPP Control Panel. The command-line client is `C:\xampp\mysql\bin\mysql.exe`, and by default `root` has a blank password (leave `DB_PASSWORD=` empty in `.env`).

## Setup

1. Clone the repository.
2. Go into the project folder:
   ```bash
   cd daraz_clone
   ```
3. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
4. Activate it:
   - Windows (PowerShell): `venv\Scripts\Activate.ps1`
   - Windows (cmd): `venv\Scripts\activate.bat`
   - macOS / Linux: `source venv/bin/activate`
5. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
6. Create your environment file, then open `.env` and fill in `SECRET_KEY` and your MySQL credentials:
   ```bash
   cp .env.example .env
   ```
   PowerShell: `Copy-Item .env.example .env`. To generate a key: `python -c "import secrets; print(secrets.token_hex(32))"`
7. Create the MySQL database:
   ```bash
   mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS daraz_clone;"
   ```
8. Create the tables and seed data (6 categories, 12 products):
   ```bash
   mysql -u root -p daraz_clone < database/schema.sql
   ```
   PowerShell doesn't support `<`. Use `Get-Content database/schema.sql | mysql -u root -p daraz_clone`, or run `source database/schema.sql;` inside the `mysql` shell. Note that running `schema.sql` drops and recreates every table.
9. Create the admin account and the sample coupons. Both scripts are safe to run again:
   ```bash
   python database/seed_admin.py
   python database/seed_coupons.py
   ```

## Run

```bash
python run.py
```

Then open <http://localhost:5000/>.

`run.py` starts Flask's development server with `debug=True`. In debug mode, an unexpected error shows Flask's interactive debugger instead of the custom 500 page. To see the 500 page, change `debug=True` to `debug=False` in `run.py`.

## Default admin credentials

| Email | Password |
|-------|----------|
| `admin@daraz.local` | `admin123` |

`python database/seed_admin.py` creates this account. **Change the password after your first login** (Profile → Change Password). Anyone can register a customer account at `/register`; registration never creates admins.

## Sample coupon codes

`python database/seed_coupons.py` creates them. Expiry dates are relative to the day you run the script, and codes are not case-sensitive.

| Code | Discount | Expires | Active | Result at checkout |
|------|----------|---------|--------|--------------------|
| `WELCOME10` | 10% | in 365 days | yes | ✅ valid |
| `SAVE20` | 20% | in 180 days | yes | ✅ valid |
| `BIG30` | 30% | in 90 days | yes | ✅ valid |
| `EXPIRED15` | 15% | yesterday | yes | ❌ "This coupon has expired." (error-path testing) |
| `INACTIVE25` | 25% | in 365 days | **no** | ❌ "This coupon is no longer active." (error-path testing) |

Any other code gives "Invalid coupon code."

## Project structure

```
daraz_clone/
├── README.md
├── requirements.txt
├── .env / .env.example
├── .gitignore
├── run.py                    ← tiny entry point: `python run.py`
├── database/
│   ├── schema.sql
│   ├── seed_admin.py         ← updated to import from `app.*`
│   └── seed_coupons.py       ← updated to import from `app.*`
└── app/
    ├── __init__.py           ← `create_app()` factory: config, extensions, blueprints, context processors, error handlers
    ├── config.py
    ├── db.py                 ← ← renamed from `database.py` to avoid clashing with the `database/` folder
    ├── forms.py
    ├── auth.py               ← User + login_manager + admin_required + auth helpers + auth blueprint
    ├── products.py           ← product helpers + main blueprint (/, /products, /products/<id>)
    ├── cart.py               ← cart + wishlist helpers + routes
    ├── orders.py             ← order + review helpers + checkout/orders/reviews routes (incl. coupon apply/remove routes)
    ├── coupons.py            ← coupon helpers only (no routes)
    ├── dashboard.py          ← dashboard helpers + /dashboard route
    ├── admin.py              ← all admin helpers + /admin/* routes
    ├── api.py                ← API helpers + /api/* routes + CSRF exemption registration
    ├── images.py             ← image upload helper
    ├── pages.py              ← footer info pages (About, Help, Policies, Contact) at /pages/<slug>
    ├── templates/            ← all existing templates (moved from top-level templates/)
    │   ├── base.html
    │   ├── index.html
    │   ├── info_page.html
    │   ├── register.html
    │   ├── login.html
    │   ├── products.html
    │   ├── product_detail.html
    │   ├── cart.html
    │   ├── wishlist.html
    │   ├── checkout.html
    │   ├── order_confirmation.html
    │   ├── orders.html
    │   ├── order_detail.html
    │   ├── dashboard.html
    │   ├── profile.html
    │   ├── profile_edit.html
    │   ├── change_password.html
    │   ├── admin_base.html
    │   ├── admin.html
    │   ├── admin_products.html
    │   ├── admin_product_form.html
    │   ├── admin_categories.html
    │   ├── admin_orders.html
    │   ├── admin_order_detail.html
    │   ├── admin_customers.html
    │   ├── admin_customer_detail.html
    │   ├── admin_inventory.html
    │   ├── admin_coupons.html
    │   ├── 403.html
    │   ├── 404.html
    │   ├── 500.html
    │   ├── _form_helpers.html
    │   └── _macros.html
    └── static/               ← all existing static files (moved from top-level static/)
        ├── css/
        │   ├── base.css        ← ← new split (see CSS section below)
        │   ├── layout.css
        │   ├── catalog.css
        │   ├── commerce.css
        │   ├── account.css
        │   └── admin.css
        ├── js/
        │   └── script.js
        └── images/
            └── products/
```

Blueprint endpoint names are `auth.*`, `main.*` (products), `cart.*`, `orders.*`, `dashboard.*`, `admin.*`, `api.*` and `pages.*`. CSS files load in this order: base, layout, catalog, commerce, account, admin.

## REST API

The API returns JSON and uses standard HTTP status codes. Read endpoints are public. Write endpoints need a logged-in **admin** session (see [Testing the API with Postman](#testing-the-api-with-postman)) and need no CSRF token. `GET /api` returns a short description of all endpoints.

Product fields:
- `name` (1–200 characters)
- `description` (1–2000 characters)
- `price` (greater than 0)
- `discount_price` (optional; greater than 0 and less than `price`; `null` removes it)
- `stock` (whole number ≥ 0)
- `category_id` (must exist)
- `image` (optional path)

Prices in responses are strings with 2 decimals, so they never pick up floating-point rounding errors.

Errors that apply to every endpoint:
- An unknown `/api/...` path returns `404 {"error": "Endpoint or resource not found."}`.
- An unexpected server error returns `500 {"error": "Internal server error."}`.

### GET `/api/products`

- **Auth:** none. This is the recommended JMeter target.
- **200 OK:**
  ```json
  {
    "count": 12,
    "products": [
      {
        "id": 1,
        "name": "Wireless Bluetooth Earbuds",
        "description": "True wireless earbuds with noise isolation, ...",
        "price": "4999.00",
        "discount_price": "3999.00",
        "effective_price": "3999.00",
        "stock": 45,
        "category_id": 1,
        "category_name": "Electronics",
        "image": "/static/images/product1.jpg",
        "created_at": "2026-11-28T10:00:00"
      }
    ]
  }
  ```

### GET `/api/products/<id>`

- **Auth:** none.
- **200 OK:** `{"product": { ...same fields as above... }}`
- **404 Not Found:**
  ```json
  {"error": "Product not found."}
  ```

### POST `/api/products`

- **Auth:** admin session.
- **Request body** (`Content-Type: application/json`):
  ```json
  {
    "name": "Steel Water Bottle",
    "description": "1 litre, keeps drinks cold for 24 hours.",
    "price": 1500,
    "discount_price": 1200,
    "stock": 40,
    "category_id": 5
  }
  ```
- **201 Created:**
  ```json
  {"message": "Product created.", "product": {"id": 13, "name": "Steel Water Bottle", "price": "1500.00", "...": "..."}}
  ```
- **400 Bad Request**, when the body isn't a JSON object (empty, plain text or a list):
  ```json
  {"error": "Invalid JSON body."}
  ```
- **400 Bad Request**, when validation fails. There is one message per invalid field:
  ```json
  {
    "error": "Validation failed.",
    "details": {
      "name": "Name is required.",
      "price": "Price must be greater than 0.",
      "category_id": "Category does not exist."
    }
  }
  ```
- **401 Unauthorized**, when not logged in:
  ```json
  {"error": "Authentication required."}
  ```
- **403 Forbidden**, when logged in as a customer:
  ```json
  {"error": "Admin access required."}
  ```

### PUT `/api/products/<id>`

- **Auth:** admin session.
- **Request body:** any subset of the product fields. Only those fields change.
  ```json
  {"price": 1999}
  ```
- **200 OK:**
  ```json
  {"message": "Product updated.", "product": {"id": 13, "price": "1999.00", "...": "..."}}
  ```
- **400 Bad Request:**
  - `{"error": "Invalid JSON body."}`
  - `{"error": "Validation failed.", "details": {...}}`
  - `{"error": "Validation failed.", "details": {"body": "Provide at least one field to update."}}` for an empty object `{}`

  The discount is checked against the stored price. So `{"price": 999}` on a product whose discount price is 1200 fails with `"discount_price": "Discount price must be less than the price."`
- **401 / 403:** same as for POST.
- **404 Not Found:** `{"error": "Product not found."}`

### DELETE `/api/products/<id>`

- **Auth:** admin session.
- **200 OK:**
  ```json
  {"message": "Product deleted."}
  ```
- **404 Not Found:** `{"error": "Product not found."}`
- **409 Conflict**, when the product appears in an existing order. Order history is protected, so set its stock to 0 instead:
  ```json
  {"error": "Cannot delete — this product appears in existing orders. Set its stock to 0 instead to stop selling it."}
  ```
- **401 / 403:** same as for POST.

## Testing the API with Postman

1. Make sure Postman's automatic cookie jar is enabled. It's on by default.
2. Log in. `/login` is a normal web form protected by CSRF, so this takes two requests:
   1. `GET http://localhost:5000/login`. The response sets a session cookie, and its HTML contains `<input id="csrf_token" name="csrf_token" type="hidden" value="...">`. Copy that `value`.
   2. `POST http://localhost:5000/login` with body `x-www-form-urlencoded` and the keys `email=admin@daraz.local`, `password=admin123` and `csrf_token=<the copied value>`. A successful login redirects to `/` and stores the logged-in session cookie.

   Optional, to skip the copying: put this in the **Tests** tab of the GET request, then use `{{csrf_token}}` as the value in the POST.
   ```js
   const m = pm.response.text().match(/name="csrf_token" type="hidden" value="([^"]+)"/);
   pm.collectionVariables.set("csrf_token", m[1]);
   ```
3. Later requests to `/api/products` (POST, PUT, DELETE) send the cookie automatically. Use Body → raw → JSON.
4. The `/api/*` routes are CSRF-exempt, so the API requests need no CSRF token or header.
5. **401 test:** clear the `localhost` cookies (Postman → Cookies) and send a POST.
6. **403 test:** log in with step 2 as a regular customer account instead of the admin, then send a POST.

## Load testing with JMeter

Use **`GET http://localhost:5000/api/products`** as the target:
- It's lightweight: a single SELECT, with no login and no session.
- It's read-only, with no side effects.
- It returns the same JSON on every call, so it's safe for repeated concurrent requests.

Suggested runs, keeping everything except the user count the same so the comparison is fair:

| Run | Threads (virtual users) | Ramp-up | Loop count |
|-----|-------------------------|---------|------------|
| 1 | 5 | 10 s | 50 |
| 2 | 20 | 10 s | 50 |

Notes:
- Avoid the write endpoints in load tests; they change data and need an admin session.
- `python run.py` is a development server. Very high thread counts can hit its limits, or MySQL's `max_connections` (151 by default), before the application itself.

## Security measures implemented

- Passwords hashed with **Flask-Bcrypt**; plain-text passwords are never stored.
- **CSRF protection** on every browser form via Flask-WTF. Only the three `/api` write endpoints are exempt, and they require an admin session.
- **Parameterized SQL** everywhere (no string concatenation of user input). Sort options come from a fixed allow-list, and `LIKE` wildcards in searches are escaped.
- **Role-based access** with `@login_required` and `@admin_required`. Users can only see and change their own cart, wishlist and orders.
- **Session cookies** are `HttpOnly` and `SameSite=Lax`, with a 24-hour login lifetime and a one-hour CSRF form-token lifetime. Set `SESSION_COOKIE_SECURE = True` in `app/config.py` when serving over HTTPS.
- **Backend-only money logic:** all prices, quantities, totals and discounts are recalculated on the server and never trusted from the client. Order items keep the price paid at checkout.
- **Stock-safe ordering:** one database transaction per order, with a guarded `UPDATE ... WHERE stock >= qty` stock decrement and a full rollback on any failure. Cancelling restores stock exactly once.
- **Upload limits:** 2 MB per request, `secure_filename` for names, only PNG, JPG, JPEG and WEBP accepted, and the file's content must match its extension.
- **API auth:** admin endpoints require an admin session and return `401` when not logged in and `403` for non-admins.
- **Safe redirects:** `?next=` and referrer redirects only go to pages on this site (no open redirects).
- **No stack traces for users:** errors show friendly 404, 403 and 500 pages, or JSON on `/api/*`, while the server log keeps the details.

## White-box testing candidate function

**`validate_order(user_id, cart_items, delivery_address)` in `app/orders.py`** is the function designated for the SQE assignment's white-box analysis: control flow graph, cyclomatic complexity and independent paths. It was chosen because:
- It has several clearly separated decision points: an empty cart, a missing address and a too-short address, each with an early return.
- It has a loop over the cart items with a three-way stock check: product missing, out of stock, or not enough stock.
- After the loop, a final check decides the result.
- It's pure business logic, with no Flask request, session or HTTP code mixed in. It only reads stock through `get_current_stock()`, so it can be called and analysed on its own.

`place_order()` calls it before any database write.

## Project stages

| Stage | Description | Status |
|-------|-------------|--------|
| 1 | Foundation: project skeleton, database schema, base UI | ✅ Complete |
| 2 | Authentication & Profile | ✅ Complete |
| 3 | Products & Discovery | ✅ Complete |
| 4 | Cart & Wishlist | ✅ Complete |
| 5 | Checkout, Orders & Reviews | ✅ Complete |
| 6 | Coupons & User Dashboard | ✅ Complete |
| 7 | Admin Dashboard & REST API | ✅ Complete |
| 8 | Polish & Harden | ✅ Complete |

## Known limitations

- **Cash on Delivery only:** there is no real payment gateway.
- **Local, single-server setup:** Flask's development server and a local MySQL. There is no production deployment configuration (WSGI server, HTTPS, reverse proxy).
- **Simple session-based API auth:** Postman logs in through the web form, which needs a CSRF token. There's no OAuth, JWT or API keys.
- **No automated tests are shipped.** Testing (black-box, white-box, Selenium, Postman, JMeter) is done separately for the SQE assignment.
- **Placeholder product images:** the 12 seed products use generated placeholder pictures (`app/static/images/product1.jpg` … `product12.jpg`: an icon, the product name and its category). Replace a file with a real photo of the same name to change it, or upload a new image from the admin product form.
- **Server-side validation messages by design:** the register, login, edit-profile, change-password, add-to-cart, checkout and admin product forms use `novalidate`. Their HTML5 attributes (`required`, `minlength`, `type="email"`, `pattern`, ...) are present, but the browser doesn't block submission, so the server's own error messages (for example from `validate_order`) can always be seen and tested. Remove `novalidate` from a form to turn on the browser's checks.
- **An upload over 2 MB** redirects back to the form with an error message. The rest of what you typed in that form is not kept, because the server rejects the whole request before reading it.
