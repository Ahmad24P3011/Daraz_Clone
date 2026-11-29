# Task 4 — Selenium Web Automation (JavaScript)

## Overview

Three plain Node.js scripts use **Selenium WebDriver for JavaScript** (`selenium-webdriver` 4.x) to drive a real Chrome browser through the Daraz Clone application. They demonstrate:
- browser navigation and element interaction (typing, clicking, dropdown-free forms, a JavaScript confirm dialog)
- positive and negative tests
- explicit waits on every element before using it
- assertions
- screenshots and a log file

The IDs below come from `testing/task-1-blackbox/test-cases.md`.

| Script | Covers | Cases automated |
|--------|--------|-----------------|
| `tests/test-login.js` | TC-SB-001 (login step), SUPP-LOGIN-01, TC-EP-001 | **Positive:** the seeded admin logs in. **Negative:** wrong password refused ("Invalid email or password."). **Negative:** 6-character password `Pak123` rejected at registration ("Password must be at least 8 characters.") |
| `tests/test-cart.js` | TC-BVA-002, TC-BVA-001 | **Positive:** a valid quantity (2) is added and shown in the cart. **Negative:** "+" is pressed until it's disabled at the stock limit (the upper boundary), then stock + 1 is submitted and refused ("Only <stock> available in stock.") |
| `tests/test-checkout.js` | TC-SB-002 (continuing into the TC-SB-001 flow) | **Positive journey:** register → log in → add to cart → checkout → apply `WELCOME10` (10% discount checked) → place the Cash-on-Delivery order → verify the confirmation → find the order in My Orders → open its detail page |

`SUPP-LOGIN-01` is a supplementary negative case. Task 1 doesn't have a wrong-password test case, so it gets its own label instead of reusing an unrelated ID.

## Prerequisites

- **Node.js 18 or newer** (`node --version`)
- **Google Chrome** installed. You don't need to download ChromeDriver: Selenium Manager, which comes with `selenium-webdriver` 4.x, fetches the matching version on the first run (this needs an internet connection once).
- **Daraz Clone running** at `http://localhost:5000` (`python run.py` from the project root)
- **MySQL seeded** with `database/schema.sql`, `python database/seed_admin.py` (admin `admin@daraz.local` / `admin123`) and `python database/seed_coupons.py` (coupon `WELCOME10`)

## Install

```bash
cd testing/task-4-selenium
npm install
```

## Run

```bash
npm run test:login      # login + registration
npm run test:cart       # add to cart + stock limit
npm run test:checkout   # end-to-end checkout with coupon
npm run test:all        # all three, in order (stops at the first script that fails)
```

Each script prints one result line per test case and a summary line, for example `test-login.js: 3 cases, 3 PASS, 0 FAIL`. It exits with code 0 when everything passed and 1 otherwise.

To run without opening a visible Chrome window (headless):

```bash
HEADLESS=1 npm run test:all                  # macOS / Linux / Git Bash
$env:HEADLESS="1"; npm run test:all          # Windows PowerShell
```

## Environment override

The app's address defaults to `http://localhost:5000`. To use another port or host:

```bash
BASE_URL=http://localhost:5001 npm run test:all                     # macOS / Linux / Git Bash
$env:BASE_URL="http://localhost:5001"; npm run test:all             # Windows PowerShell
```

## Output

- **Screenshots:** `screenshots/` holds one PNG per checkpoint:
  - `login-positive-success.png`
  - `login-negative-wrong-password.png`
  - `register-negative-short-password.png`
  - `cart-positive-added.png`
  - `cart-negative-exceed-stock.png`
  - `checkout-coupon-applied.png`
  - `checkout-order-confirmed.png`
  - `checkout-order-detail.png`

  If a test case fails, a `<name>-FAIL.png` is also saved at the point of failure.
- **Log:** `logs/selenium-run.log` gets one line per step, assertion and result, in the format `[timestamp] [script] [TC-ID] message`. New runs are appended.

## Test data and side effects

- **New test accounts each run.** Every run registers new customers with a timestamp in their names (`selcart_<time>`, `selcheckout_<time>`, `seltestuser_<time>`), so runs never collide. These accounts stay in the database. To start clean, re-run `database/schema.sql` and both seed scripts.
- **Stock isn't permanently reduced.** `test-checkout.js` places a real order and then **cancels it** through the order page (accepting its confirm dialog), which puts the stock back.
- **The cart test leaves items in its own test customer's cart.** This doesn't change any product's stock.
- **The cart test uses the first product shown on the homepage** (the newest product that's in stock). It presses "+" once per unit, so it takes longer for products with a large stock.

## Known issues

- **The scripts rely on the stable HTML selectors** set up during the application build: IDs such as `#login-email`, `#add-to-cart-btn`, `#coupon-code-input` and `#order-confirmation-id`, and classes such as `.cart-item-increase` and `.order-row[data-order-id]`. If those selectors change, the scripts must be updated.
- **The registration form uses `novalidate`,** so the short-password case is checked through the server's error message under `#password`. The script would also accept the browser's own `minlength` check, if `novalidate` were ever removed.
- **No issues are currently open:** the last run passed all cases.
