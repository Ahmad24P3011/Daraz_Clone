# Task 3 — Test Execution Report

## 1. Introduction

This report records the execution of the 12 black-box test cases designed in Task 1 (`testing/task-1-blackbox/test-cases.md`) against the running Daraz Clone application. Execution took place on **29 November 2026** on a local Windows machine, against the current build of the application (Flask development server started with `python run.py`, database freshly seeded with `schema.sql`, `seed_admin.py` and `seed_coupons.py`). The cases were executed by the QA team member (Person C) with the procedural HTTP runner `testing/task-3-execution/runner.py`. The runner drives the application's real pages and forms with `requests`, including CSRF tokens and login sessions, exactly as a browser would submit them. It records the actual results in `execution-results.json`. The full suite was run twice in a row with identical results, which confirms that execution can be repeated.

## 2. Environment Details

| Item | Value |
|------|-------|
| Operating system | Microsoft Windows 11 Pro (build 10.0.26300) |
| Python | 3.14.4 |
| Flask | 3.1.3 (Werkzeug 3.1.9, Flask-WTF 1.3.0) |
| Database | MariaDB 10.4.32 via XAMPP (MySQL-compatible), `mysql-connector-python` 26.10.0 |
| HTTP client | `requests` 2.34.2 |
| Browser | N/A (HTTP-level execution; visual checks are covered in Task 4 with Selenium) |
| BASE_URL | `http://127.0.0.1:5000` (the same server as `http://localhost:5000`; see note) |
| Test data | Seeded admin `admin@daraz.local`; seeded coupons and products; test customers `qa_buyer`, `ep_user_one` and `ep_user_two`, which the runner creates and deletes on every run |

> **Note on BASE_URL:** on Windows, `localhost` is tried as IPv6 (`::1`) first, while Flask's development server listens only on IPv4. Every request to `localhost` therefore waited about 2.1 s, against 0.04 s for `127.0.0.1`. The runner defaults to `127.0.0.1` for speed. Set `DARAZ_BASE_URL=http://localhost:5000` to use the hostname instead; the results are the same.

## 3. Execution Summary

| Metric | Value |
|--------|-------|
| Total test cases | 12 |
| Passed | **12** |
| Failed | 0 |
| Blocked | 0 |
| Pass rate | **100%** |
| Execution time | about 14 s per full run |
| Runs performed | 2 (identical results) |

## 4. Results

| Test Case ID | Technique | Feature | Input / Test Data | Expected Result | Actual Result | Status | Notes |
|--------------|-----------|---------|-------------------|-----------------|---------------|--------|-------|
| TC-EP-001 | EP | User Registration | password `Pak123` (6 chars) | "Password must be at least 8 characters." under `#password`; no account | Form shown again (HTTP 200); password field error "Password must be at least 8 characters."; no user row created | PASS | Red styling of the message not checked (visual, Task 4) |
| TC-EP-002 | EP | User Registration | password `Karachi2024` (11 chars) | Redirect to `/login` with "Account created. Please log in." | Landed on `/login`; success message "Account created. Please log in." | PASS | — |
| TC-BVA-001 | BVA | Shopping Cart | product #9 stock = 10, quantity `11` | "Only 10 available in stock."; nothing added | Error "Only 10 available in stock."; 0 cart rows | PASS | Stock set to 10 on `/admin/inventory` first, restored afterwards |
| TC-BVA-002 | BVA | Shopping Cart | product #9 stock = 10, quantity `10` | `#cart-count` shows 10 | `#cart-count` shows 10; "Added to cart." | PASS | As above |
| TC-DT-001 | DT | Checkout & Coupons | 1 × Yoga Mat, address `Gulberg 3` (9 chars) | "Delivery address must be at least 10 characters."; no order | That error message shown; orders before/after: 0/0 | PASS | — |
| TC-DT-002 | DT | Checkout & Coupons | 3 × Cricket Bat in cart, stock then lowered to 2 | "Only 2 available for 'Professional Cricket Bat'."; no order | That error message shown; orders before/after: 0/0 | PASS | Stock lowered on `/admin/inventory` after adding, restored afterwards |
| TC-ST-001 | ST | Order Status & Cancellation | new Pending order, Cancel Order | `#order-detail-status` = Cancelled | `#order-detail-status` = Cancelled; "Order cancelled and stock restored." | PASS | The browser confirm() dialog is client-side and not exercised at HTTP level |
| TC-ST-002 | ST | Order Status & Cancellation | order moved Pending → Processing → Shipped by admin | No `#cancel-order-btn`; note "This order is shipped and can no longer be cancelled." | Cancel button absent; note text matches exactly | PASS | — |
| TC-SB-001 | SB | Checkout & Coupons | login, search `rice`, 2 × Basmati Rice 5kg, COD checkout | Confirmation total Rs. 4,300 | Landed on `/orders/confirmation/<id>`; `#order-confirmation-total` = Rs. 4,300 | PASS | — |
| TC-SB-002 | SB | Checkout & Coupons | 1 × Earbuds (Rs. 3,999), coupon `WELCOME10` | `#checkout-total` = Rs. 3,599.10 | `#checkout-total` = Rs. 3,599.10; "Coupon 'WELCOME10' applied — 10% off." | PASS | — |
| TC-EG-001 | EG | Product Discovery & Reviews | two form loads ("tabs") of `/products/12`; review submitted from each | Second: "You have already reviewed this product."; one review stored | Error "You have already reviewed this product."; 1 review in the database | PASS | Tabs simulated as two form loads in the same session |
| TC-EG-002 | EG | Product Discovery & Reviews | search `' OR '1'='1` | Page loads; "No products found." | HTTP 200; `#no-results-message` = "No products found."; 0 product cards | PASS | — |

## 5. Detailed Failures

No test case failed in either run, so no defect reports were raised. `defects/NOTES.md` records this.

## 6. Observations

All 12 black-box test cases passed on both runs, with a 100% pass rate. The core rules behave exactly as specified, with the exact messages:
- password length validation
- stock limits on Add to Cart
- each branch of checkout validation, including stock dropping after items were added
- the customer's order-cancellation rules
- end-to-end Cash-on-Delivery checkout with correct backend totals
- percentage coupons
- the one-review-per-product rule
- safe handling of SQL-like search text

The application also stayed consistent: no rejected action created an order or a cart row, and after each run the database was back in its seeded state. This is a positive result, but **not a guarantee that the application is free of defects**. Twelve cases sample the input space; they don't cover it all. Two risks identified during Task 1 test design were outside this suite and deserve follow-up:
- **Passwords longer than 72 bytes:** partition P5. The bcrypt library refuses them, so registration may produce a server error instead of a clear validation message.
- **The admin status form:** it can move any order that isn't cancelled to any status, including backwards (for example Delivered → Pending), which may or may not be intended.

Visual aspects (message colours, layout, the confirm dialog) weren't checked at the HTTP level and are covered by the Selenium work in Task 4. The `screenshots/` folder is reserved for that.
