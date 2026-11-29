# Task 1 — Test Scenarios and Black-Box Testing

## 1. Introduction and Methodology

This section documents the black-box test design for the **Daraz Clone** e-commerce web application. In black-box testing the tester treats the system as a closed box: test cases come from the application's observable behaviour (its pages, forms, validation rules, messages and documented business rules), not from the structure of its source code. Each test case states an input, the steps a user takes through the real user interface, and the single observable outcome that decides whether the test passes or fails.

We applied six black-box design techniques: **Equivalence Partitioning (EP)**, **Boundary Value Analysis (BVA)**, **Decision Table Testing (DT)**, **State Transition Testing (ST)**, **Scenario-Based Testing (SB)** and **Error Guessing (EG)**. Each technique is applied to the feature where it is most effective. For example, BVA suits the numeric cart-quantity/stock limit, and State Transition Testing suits the order status lifecycle. For every technique we first build a supporting artifact (a partitions table, a boundary table, a decision table, a state diagram, an end-to-end walkthrough or a list of error-prone areas). We then derive at least two fully documented test cases from it. Every expected result quotes the exact message text, page element or value the application produces, so the test cases can be executed and checked without interpretation.

All test cases use real seeded data (the admin account, sample coupons and seeded products) and the application's stable HTML selectors (for example `#register-submit`, `#add-to-cart-quantity`, `#place-order-btn`). They can therefore be executed manually in Task 3 and automated with Selenium in Task 4 without changes. Each test case checks exactly one assertion. Test case IDs (`TC-EP-001` … `TC-EG-002`) are permanent and are referenced by the later tasks.

### 1.1 Test environment and data setup

| Item | Value |
|------|-------|
| Base URL | `http://localhost:5000` (started with `python run.py`) |
| Database | MySQL / MariaDB database `daraz_clone`, reset before a test run with `database/schema.sql`, then `python database/seed_admin.py` and `python database/seed_coupons.py` |
| Admin account (seeded) | `admin@daraz.local` / `admin123` |
| Shared test customer | `qa_buyer` / `qa_buyer@example.com` / `Buyer@2024`, registered once through `/register` before execution. Used wherever a precondition says "logged in as the test customer" |
| Valid coupons (seeded) | `WELCOME10` (10%), `SAVE20` (20%), `BIG30` (30%) |
| Invalid coupons (seeded) | `EXPIRED15` (expired yesterday), `INACTIVE25` (inactive) |
| Seeded products used | #1 Wireless Bluetooth Earbuds (Rs. 4,999, discount Rs. 3,999, stock 45) · #9 Professional Cricket Bat (Rs. 12,500, discount Rs. 10,999, stock 8) · #10 Yoga Mat 6mm Anti-Slip (Rs. 2,200, stock 100) · #11 Basmati Rice 5kg (Rs. 2,400, discount Rs. 2,150, stock 70) · #12 Pure Desi Ghee 1kg (Rs. 3,100, stock 25) |
| Messages | Success and error messages appear in `#flash-messages` as `.flash-success` / `.flash-error`; field errors appear as `.field-error[data-field="<input id>"]` under the field |

> Several forms (register, login, checkout, add to cart) use `novalidate`, so the browser never blocks a submission and the server's own validation message is always what the user sees. The expected results below are those server messages.

## 2. Application Under Test

**Daraz Clone** is a full-stack e-commerce web application inspired by Daraz Pakistan, built with Python/Flask, MySQL and hand-written HTML, CSS and JavaScript. Customers can:
- register and log in
- browse, search and filter products
- manage a shopping cart and a wishlist
- place Cash-on-Delivery orders, with an optional percentage discount coupon
- track and cancel their orders
- review products they have purchased

Administrators manage products, categories, orders (including status updates), customers, inventory and coupons from an admin dashboard. All prices, totals, discounts and stock checks are calculated on the server, and order placement runs in a single database transaction.

## 3. Features Selected for Testing

| # | Feature | Justification |
|---|---------|---------------|
| F1 | **User Registration** | The entry point for every customer. Its password rule (minimum 8 characters) gives clear valid and invalid input classes. |
| F2 | **Shopping Cart** (quantity vs. stock) | Directly controls what can be ordered. The stock limit is a precise numeric boundary where off-by-one errors are likely. |
| F3 | **Checkout & Coupons** (`validate_order`, COD order placement, coupon discount) | The revenue-critical flow. It combines several conditions (cart, address, stock) with money calculations. |
| F4 | **Order Status & Cancellation** | Orders move through a fixed lifecycle. Cancelling must only be allowed in certain states, and it restores stock. |
| F5 | **Product Discovery & Reviews** (search, purchase-gated reviews) | Free-text search and review rules (buyers only, one review each) are common places for unexpected input and rule bypasses. |

## 4. Test Scenarios

**Scenario 1 — New User Signs Up.** A visitor opens the registration page and creates an account by entering a username, an email address, a password and a matching confirmation. The password must be at least 8 characters long. Weak or missing passwords must be rejected with a clear message next to the password field, and a valid password must create the account and send the user to the login page. *(Feature F1)*

**Scenario 2 — Customer Fills the Cart up to the Available Stock.** A logged-in customer opens a product page, chooses a quantity and adds the product to the cart. The application must accept any quantity from 1 up to the product's stock and refuse any quantity above it with a message stating how many are available. The cart badge must reflect what was actually added. *(Feature F2)*

**Scenario 3 — Customer Checks Out with Cash on Delivery.** A logged-in customer with items in the cart goes to checkout, optionally applies a discount coupon, enters a delivery address and places the order. The order may only be placed when the cart is not empty, the address is at least 10 characters long and every item is still in stock. A successful order shows the confirmation page with the server-calculated total. *(Feature F3)*

**Scenario 4 — Customer Tracks and Cancels an Order.** After placing an order, the customer follows its status on the order detail page as the admin moves it through Pending → Processing → Shipped → Delivered. The customer may cancel the order only while it is Pending or Processing; cancelling restores the stock. Once shipped, the cancel option must no longer be available. *(Feature F4)*

**Scenario 5 — Customer Searches for Products and Leaves Feedback.** A customer uses the search bar to find products and, after buying one, writes a review. Search must treat any typed text, including SQL-like input, purely as text. Each customer may review a purchased product only once, even if the review form is submitted again from another browser tab. *(Feature F5)*

---

## 5. Equivalence Partitioning (EP)

**Technique.** Equivalence Partitioning splits the possible inputs of a field into classes (partitions) that the system should treat the same way. One representative value from each partition is enough, because any other value from the same partition should behave identically. This reduces the number of tests while still covering every distinct behaviour.

**Feature:** User Registration, `#password` field (`/register`). Rule: required, at least 8 characters, and must match `#confirm_password`.

### 5.1 Partitions table (password field)

| Partition | Example Input | Valid? |
|-----------|---------------|--------|
| P1 — Empty (no characters) | *(blank)* | ❌ Invalid → "Password is required." |
| P2 — Whitespace only (any length) | `"        "` (8 spaces) | ❌ Invalid → "Password is required." |
| P3 — 1 to 7 characters | `Pak123` (6 chars) | ❌ Invalid → "Password must be at least 8 characters." |
| P4 — 8 to 72 characters | `Karachi2024` (11 chars) | ✅ Valid → account created |
| P5 — 73 or more characters | `"A" × 80` | ✅ Valid by the stated rule (no maximum length). ⚠ Flagged for Task 3: the bcrypt library refuses passwords longer than 72 bytes, so this partition may not be handled gracefully. |
| P6 — Valid length, but confirmation differs | `Karachi2024` / `Karachi2025` | ❌ Invalid → "Passwords do not match." (shown under `#confirm_password`) |

The exact boundary values 7, 8 and 9 characters are left to BVA-style checks. EP uses one typical value from inside each partition.

### TC-EP-001 — Registration rejects a password from the 1–7 character partition

| Field | Value |
|-------|-------|
| **Technique** | Equivalence Partitioning |
| **Feature** | User Registration |
| **Scenario** | Scenario 1 — New User Signs Up |
| **Preconditions** | Fresh browser session; no user logged in; email `ep001@example.com` and username `ep_user_one` not yet registered |
| **Test Data** | username=`ep_user_one`, email=`ep001@example.com`, password=`Pak123` (6 characters, partition P3), confirm_password=`Pak123` |
| **Steps** | 1. Navigate to `/register`<br>2. Enter the username in `#username`, the email in `#email`, the password in `#password` and the confirmation in `#confirm_password`<br>3. Click Create Account (`#register-submit`) |
| **Expected Result** | The registration form is shown again with the error "Password must be at least 8 characters." under the password field (`.field-error[data-field="password"]`), and no account is created |
| **Priority** | High |

### TC-EP-002 — Registration accepts a password from the 8–72 character partition

| Field | Value |
|-------|-------|
| **Technique** | Equivalence Partitioning |
| **Feature** | User Registration |
| **Scenario** | Scenario 1 — New User Signs Up |
| **Preconditions** | Fresh browser session; no user logged in; email `ep002@example.com` and username `ep_user_two` not yet registered |
| **Test Data** | username=`ep_user_two`, email=`ep002@example.com`, password=`Karachi2024` (11 characters, partition P4), confirm_password=`Karachi2024` |
| **Steps** | 1. Navigate to `/register`<br>2. Fill in `#username`, `#email`, `#password` and `#confirm_password` with the test data<br>3. Click Create Account (`#register-submit`) |
| **Expected Result** | The browser is redirected to `/login` and shows the success message "Account created. Please log in." (`.flash-success`) |
| **Priority** | High |

---

## 6. Boundary Value Analysis (BVA)

**Technique.** Boundary Value Analysis tests the values at and just around the edges of a valid range, because off-by-one mistakes (`<` instead of `<=`) cluster there. For a range with minimum *min* and maximum *max*, the key values are *min−1, min, max−1, max, max+1*.

**Feature:** Shopping Cart, the quantity added from the product page (`#add-to-cart-quantity`) compared with the product's stock. Valid range: 1 ≤ quantity ≤ stock, counting what is already in the cart.

**BVA setup.** No seeded product has a stock of exactly 10, so the BVA tests set **#9 Professional Cricket Bat** (seeded stock 8) to stock **10** first: as admin, go to `/admin/inventory`, enter `10` in that product's `.admin-stock-input`, and click its `.admin-stock-update-btn`. Each row starts with the test customer's cart **empty**. The quantity field has `max="10"`, but the form uses `novalidate`, so typing a larger number still reaches the server.

### 6.1 Boundary values table (product stock = 10)

| Boundary | Input Value | Expected Result |
|----------|-------------|-----------------|
| min − 1 (below range) | `0` | The Add to Cart route treats any quantity below 1 as **1**: "Added to cart." and the cart holds 1. (If the cart page's `−` button is used to go from 1 to 0, it's disabled, and a direct update to 0 is rejected with "Quantity must be at least 1.") |
| min | `1` | "Added to cart."; `#cart-count` shows 1 |
| stock − 1 | `9` | "Added to cart."; `#cart-count` shows 9 |
| stock (max) | `10` | "Added to cart."; `#cart-count` shows 10 |
| stock + 1 (above range) | `11` | "Only 10 available in stock."; cart unchanged (`#cart-count` stays 0, badge hidden) |
| Cumulative: cart already holds 10, add `1` more | `1` | "Only 10 available in stock." (existing cart quantity is counted) |

### TC-BVA-001 — Adding stock + 1 (11) is rejected

| Field | Value |
|-------|-------|
| **Technique** | Boundary Value Analysis |
| **Feature** | Shopping Cart |
| **Scenario** | Scenario 2 — Customer Fills the Cart up to the Available Stock |
| **Preconditions** | Product #9 "Professional Cricket Bat" stock set to 10 by the admin (see BVA setup); logged in as the test customer `qa_buyer@example.com` / `Buyer@2024`; cart is empty |
| **Test Data** | Quantity = `11` (stock + 1) |
| **Steps** | 1. Navigate to `/products/9`<br>2. Clear `#add-to-cart-quantity` and type `11`<br>3. Click Add to Cart (`#add-to-cart-btn`) |
| **Expected Result** | The product page shows the error message "Only 10 available in stock." (`.flash-error`), and nothing is added to the cart |
| **Priority** | High |

### TC-BVA-002 — Adding exactly the stock quantity (10) is accepted

| Field | Value |
|-------|-------|
| **Technique** | Boundary Value Analysis |
| **Feature** | Shopping Cart |
| **Scenario** | Scenario 2 — Customer Fills the Cart up to the Available Stock |
| **Preconditions** | Product #9 "Professional Cricket Bat" stock set to 10 by the admin (see BVA setup); logged in as the test customer; cart is empty |
| **Test Data** | Quantity = `10` (= stock, the upper boundary) |
| **Steps** | 1. Navigate to `/products/9`<br>2. Clear `#add-to-cart-quantity` and type `10`<br>3. Click Add to Cart (`#add-to-cart-btn`) |
| **Expected Result** | The navbar cart badge `#cart-count` shows `10` |
| **Priority** | High |

---

## 7. Decision Table Testing (DT)

**Technique.** Decision Table Testing lists every combination of the input conditions that affect a decision, together with the action the system must take for each combination (rule). It makes sure no combination is forgotten and exposes rules where one condition overrides the others.

**Feature:** Checkout validation, `validate_order(user_id, cart_items, delivery_address)`, which runs when the customer clicks Place Order (`#place-order-btn`). The checks run in a fixed order and stop at the first failing condition:
1. **C1:** the cart is not empty
2. **C2:** the delivery address is at least 10 characters, after removing leading and trailing spaces
3. **C3:** every item is still in stock in the requested quantity

### 7.1 Full decision table

| Rule | C1: Cart not empty? | C2: Address ≥ 10 chars? | C3: All items in stock? | `validate_order` outcome |
|------|:---:|:---:|:---:|------|
| R1 | N | N | N | ❌ "Your cart is empty." |
| R2 | N | N | Y | ❌ "Your cart is empty." |
| R3 | N | Y | N | ❌ "Your cart is empty." *(C3 can't be false with no items; listed for completeness)* |
| R4 | N | Y | Y | ❌ "Your cart is empty." |
| R5 | Y | N | N | ❌ Address error: "Delivery address is required." (blank or spaces only) **or** "Delivery address must be at least 10 characters." (1–9 characters). The stock check is never reached. |
| R6 | Y | N | Y | ❌ Same address error as R5 |
| R7 | Y | Y | N | ❌ One error per problem item: "Only {stock} available for '{product name}'." / "'{product name}' is out of stock." / "Product '{product name}' is no longer available." |
| R8 | Y | Y | Y | ✅ Pass (`True`, no errors). The order is placed, the customer is redirected to `/orders/confirmation/<id>`, and "Order placed successfully!" is shown. |

*Notes:*
- Rules R1–R4 collapse into one outcome because C1 is checked first.
- In the UI, opening `/checkout` with an empty cart redirects to `/cart` with "Your cart is empty."
- A C3 failure can only happen if the stock drops after the items were added, because Add to Cart already refuses quantities above the stock. The tests produce that situation through the admin inventory page.

### TC-DT-001 — Address shorter than 10 characters is rejected (Rule R6)

| Field | Value |
|-------|-------|
| **Technique** | Decision Table Testing |
| **Feature** | Checkout & Coupons |
| **Scenario** | Scenario 3 — Customer Checks Out with Cash on Delivery |
| **Preconditions** | Logged in as the test customer; cart contains 1 × "Yoga Mat 6mm Anti-Slip" (#10, stock 100), so C1 = Y and C3 = Y; no coupon applied |
| **Test Data** | delivery_address = `Gulberg 3` (9 characters, so C2 = N) |
| **Steps** | 1. Navigate to `/checkout`<br>2. Type `Gulberg 3` into `#checkout-address`<br>3. Click Place Order (`#place-order-btn`) |
| **Expected Result** | The checkout page is shown again with the error message "Delivery address must be at least 10 characters." (`.flash-error`), and no order is created |
| **Priority** | High |

### TC-DT-002 — Item no longer in stock blocks the order (Rule R7)

| Field | Value |
|-------|-------|
| **Technique** | Decision Table Testing |
| **Feature** | Checkout & Coupons |
| **Scenario** | Scenario 3 — Customer Checks Out with Cash on Delivery |
| **Preconditions** | Logged in as the test customer; cart contains 3 × "Professional Cricket Bat" (#9). Then, in a separate admin session, the stock of #9 is set to `2` on `/admin/inventory`. So C1 = Y and C3 = N. |
| **Test Data** | delivery_address = `House 12, Street 4, Gulberg III, Lahore` (C2 = Y) |
| **Steps** | 1. As the test customer, navigate to `/checkout`<br>2. Type the address into `#checkout-address`<br>3. Click Place Order (`#place-order-btn`) |
| **Expected Result** | The checkout page is shown again with the error message "Only 2 available for 'Professional Cricket Bat'." (`.flash-error`), and no order is created |
| **Priority** | High |

---

## 8. State Transition Testing (ST)

**Technique.** State Transition Testing models a feature as a finite set of states and the events that move it from one state to another. Test cases cover valid transitions (which must happen) and invalid ones (which must be refused), so the system can never reach a state it shouldn't.

**Feature:** Order Status & Cancellation. An order starts as **Pending** when it's placed. The admin advances it (Pending → Processing → Shipped → Delivered) with the status form on `/admin/orders/<id>` (`#admin-order-status-select`, `#admin-order-status-update-btn`). The customer can cancel it from `/orders/<id>` with Cancel Order (`#cancel-order-btn`, which asks for confirmation), but only while it is Pending or Processing. Cancelling restores the stock of every item.

### 8.1 State transition diagram

```mermaid
stateDiagram-v2
    [*] --> Pending : customer places order (stock reduced)
    Pending --> Processing : admin sets Processing
    Processing --> Shipped : admin sets Shipped
    Shipped --> Delivered : admin sets Delivered
    Delivered --> [*]
    Pending --> Cancelled : customer cancels (allowed, restores stock)
    Processing --> Cancelled : customer cancels (allowed, restores stock)
    Cancelled --> [*]
    note right of Shipped
        Customer cancel NOT allowed
    end note
    note right of Delivered
        Customer cancel NOT allowed
    end note
```

### 8.2 State transition table

| Current State | Event | Next State | Allowed? |
|---------------|-------|------------|----------|
| *(none)* | Customer places order | Pending | ✅ Yes (stock reduced) |
| Pending | Admin sets status to Processing | Processing | ✅ Yes |
| Processing | Admin sets status to Shipped | Shipped | ✅ Yes |
| Shipped | Admin sets status to Delivered | Delivered | ✅ Yes |
| Pending | Customer clicks Cancel Order | Cancelled | ✅ Yes ("Order cancelled and stock restored.") |
| Processing | Customer clicks Cancel Order | Cancelled | ✅ Yes ("Order cancelled and stock restored.") |
| Shipped | Customer cancels | Shipped (unchanged) | ❌ No. The button is hidden; a direct request is refused with "Cannot cancel an order in 'Shipped' status." |
| Delivered | Customer cancels | Delivered (unchanged) | ❌ No. The button is hidden; a direct request is refused with "Cannot cancel an order in 'Delivered' status." |
| Cancelled | Customer cancels again | Cancelled (unchanged) | ❌ No. "Cannot cancel an order in 'Cancelled' status." (stock is not restored twice) |
| Cancelled | Admin sets any other status | Cancelled (unchanged) | ❌ No. "Cancelled orders cannot be changed." |
| Any state | Admin selects the current status again | Unchanged | ❌ No. "Order is already {status}." |

> **Admin override (observed in the application):** the admin status form can move any order that isn't cancelled to *any* other status. That includes Shipped/Delivered → Cancelled, which restores stock, and backward moves such as Delivered → Pending. The "NOT allowed" rules above apply to the **customer**. Task 3 should record whether this admin freedom is intended.

### TC-ST-001 — Customer cancels a Pending order (Pending → Cancelled)

| Field | Value |
|-------|-------|
| **Technique** | State Transition Testing |
| **Feature** | Order Status & Cancellation |
| **Scenario** | Scenario 4 — Customer Tracks and Cancels an Order |
| **Preconditions** | Logged in as the test customer, who has just placed an order for 1 × "Yoga Mat 6mm Anti-Slip" (#10). The order's status is **Pending**, and its id is noted as `<id>`. |
| **Test Data** | Order `<id>` (status Pending) |
| **Steps** | 1. Navigate to `/orders/<id>`<br>2. Click Cancel Order (`#cancel-order-btn`)<br>3. Accept the browser confirmation dialog ("Are you sure you want to cancel this order?") |
| **Expected Result** | The order status badge `#order-detail-status` shows **Cancelled** |
| **Priority** | Medium |

### TC-ST-002 — Customer can't cancel a Shipped order (Shipped → Cancelled refused)

| Field | Value |
|-------|-------|
| **Technique** | State Transition Testing |
| **Feature** | Order Status & Cancellation |
| **Scenario** | Scenario 4 — Customer Tracks and Cancels an Order |
| **Preconditions** | The test customer has placed an order `<id>` (any in-stock item). The admin (`admin@daraz.local` / `admin123`) moved it Pending → Processing → Shipped on `/admin/orders/<id>`. The test customer is logged in. |
| **Test Data** | Order `<id>` (status Shipped) |
| **Steps** | 1. Navigate to `/orders/<id>`<br>2. Look for the Cancel Order control on the order detail page |
| **Expected Result** | No Cancel Order button (`#cancel-order-btn` is absent). Instead the page shows `#cannot-cancel-note`: "This order is shipped and can no longer be cancelled." |
| **Priority** | Medium |

---

## 9. Scenario-Based Testing (SB)

**Technique.** Scenario-Based Testing follows complete, realistic user journeys from start to finish rather than single fields. It shows whether the individually correct pieces (search, cart, checkout, coupons) work together the way a real customer uses them.

**Feature:** Checkout & Coupons (end to end).

### 9.1 End-to-end scenario walkthroughs

**SB-A — End-to-end checkout with Cash on Delivery**
- The customer logs in at `/login` (`#login-email`, `#login-password`, `#login-submit`).
- They search for `rice` in `#search-input` and click `#search-btn`. "Basmati Rice 5kg" appears in `#products-grid`.
- They open the product card (`.product-card[data-product-id="11"]`), set `#add-to-cart-quantity` to 2 and click `#add-to-cart-btn`. "Added to cart." appears.
- They open the cart (`#cart-icon`). The line total is 2 × Rs. 2,150 = Rs. 4,300, and `#cart-total` shows Rs. 4,300.
- They click Proceed to Checkout (`#checkout-btn`). The order summary `#checkout-total` shows Rs. 4,300, and payment is Cash on Delivery.
- They enter a delivery address in `#checkout-address` and click Place Order (`#place-order-btn`).
- They land on the order confirmation page (`#order-confirmation`) with the order id and total. The cart is empty and the order appears in My Orders (`#orders-link`).

**SB-B — End-to-end coupon application**
- The customer logs in and adds 1 × "Wireless Bluetooth Earbuds" (#1, effective price Rs. 3,999) to the cart.
- They go to `/checkout`. The subtotal and total are Rs. 3,999, and the coupon form `#coupon-form` is shown.
- They type `WELCOME10` into `#coupon-code-input` and click Apply (`#apply-coupon-btn`).
- The page shows "Coupon 'WELCOME10' applied — 10% off." and `#coupon-applied-message`. The discount line `#coupon-discount-line` shows "Discount (10%): − Rs. 399.90", and the total drops to Rs. 3,599.10.
- Optionally, the customer places the order. The confirmation total equals the discounted total, and the coupon is cleared for the next checkout.

### TC-SB-001 — End-to-end Cash on Delivery checkout

| Field | Value |
|-------|-------|
| **Technique** | Scenario-Based Testing |
| **Feature** | Checkout & Coupons |
| **Scenario** | Scenario 3 — Customer Checks Out with Cash on Delivery |
| **Preconditions** | Test customer account exists; the customer's cart is empty; "Basmati Rice 5kg" (#11) has stock ≥ 2; no coupon applied |
| **Test Data** | Login `qa_buyer@example.com` / `Buyer@2024`; search term `rice`; quantity `2`; delivery_address = `House 12, Street 4, Gulberg III, Lahore` |
| **Steps** | 1. Navigate to `/login`, enter the credentials in `#login-email` / `#login-password` and click `#login-submit`<br>2. Type `rice` in `#search-input` and click `#search-btn`<br>3. Click the "Basmati Rice 5kg" card (`.product-card[data-product-id="11"]`)<br>4. Set `#add-to-cart-quantity` to `2` and click `#add-to-cart-btn`<br>5. Click the cart icon `#cart-icon`, then Proceed to Checkout (`#checkout-btn`)<br>6. Type the address into `#checkout-address` and click Place Order (`#place-order-btn`) |
| **Expected Result** | The order confirmation page (`#order-confirmation`) shows the total `#order-confirmation-total` = **Rs. 4,300** |
| **Priority** | High |

### TC-SB-002 — End-to-end coupon application (WELCOME10)

| Field | Value |
|-------|-------|
| **Technique** | Scenario-Based Testing |
| **Feature** | Checkout & Coupons |
| **Scenario** | Scenario 3 — Customer Checks Out with Cash on Delivery |
| **Preconditions** | Logged in as the test customer; cart contains only 1 × "Wireless Bluetooth Earbuds" (#1, effective price Rs. 3,999); no coupon applied; seeded coupon `WELCOME10` is active and not expired |
| **Test Data** | coupon_code = `WELCOME10` |
| **Steps** | 1. Navigate to `/checkout`<br>2. Type `WELCOME10` into `#coupon-code-input`<br>3. Click Apply (`#apply-coupon-btn`) |
| **Expected Result** | The order summary total `#checkout-total` shows **Rs. 3,599.10** (Rs. 3,999 − 10% discount of Rs. 399.90) |
| **Priority** | High |

---

## 10. Error Guessing (EG)

**Technique.** Error Guessing uses the tester's experience of where applications usually break to design inputs and actions that the formal techniques might miss. Typical examples are repeated submissions, stale pages, malicious or unusual text, and rule bypasses. It works best with a written list of likely weak spots.

**Features:** Product Discovery & Reviews (review rules, free-text search).

### 10.1 Error-prone areas list

| # | Error-prone area | Guessed error input / action | What should happen |
|---|------------------|------------------------------|--------------------|
| 1 | Duplicate review | Submit the review form a second time from another tab opened before the first review | Refused: "You have already reviewed this product." |
| 2 | SQL injection in search | `' OR '1'='1` in `#search-input` | Treated as plain text: "No products found." and no error page |
| 3 | SQL `LIKE` wildcards in search | `%` or `_` | Matched literally; `%` must **not** list every product |
| 4 | Expired / inactive coupon | `EXPIRED15`, `INACTIVE25` | "This coupon has expired." / "This coupon is no longer active."; no discount line |
| 5 | Coupon switched off after applying | Apply `BIG30`; the admin deactivates it; then Place Order | Order refused with "This coupon is no longer active."; cart kept |
| 6 | Review without purchase | Direct POST to `/products/<id>/reviews` for a product never bought | "You can only review products you have purchased." |
| 7 | Out-of-range rating | Rating `0` or `6` sent directly | "Rating must be between 1 and 5." |
| 8 | Odd quantities | `-5`, `abc`, `0` in `#add-to-cart-quantity` | Treated as 1 (Add to Cart has a minimum of 1); never a negative cart quantity |
| 9 | Whitespace-only address | 10+ spaces in `#checkout-address` | "Delivery address is required." |
| 10 | Double-click Place Order | Click `#place-order-btn` twice quickly | Only one order created (button disabled while submitting) |
| 11 | Very long password | 73+ characters at `/register` | Should be accepted or rejected with a clear message; risk of a server error because of bcrypt's 72-byte limit |
| 12 | Accessing another user's order | Open `/orders/<id>` belonging to a different customer | 404 page, with no order data shown |

### TC-EG-001 — Second review from a stale tab is refused

| Field | Value |
|-------|-------|
| **Technique** | Error Guessing |
| **Feature** | Product Discovery & Reviews |
| **Scenario** | Scenario 5 — Customer Searches for Products and Leaves Feedback |
| **Preconditions** | Logged in as the test customer, who has a non-cancelled order containing "Pure Desi Ghee 1kg" (#12) and has **not** reviewed it yet. `/products/12` is open in **two** browser tabs (A and B), both showing the review form `#review-form`. |
| **Test Data** | Tab A: rating `5`, comment `Pure and fresh, will buy again.`<br>Tab B: rating `4`, comment `Second attempt at a review.` |
| **Steps** | 1. In tab A, choose `5` in `#review-rating`, type the comment in `#review-comment` and click `#submit-review-btn`<br>2. Switch to tab B, which still shows the old form; choose `4` in `#review-rating`, type its comment in `#review-comment` and click `#submit-review-btn` |
| **Expected Result** | Tab B shows the error message "You have already reviewed this product." (`.flash-error`), and the product still has only one review from this customer |
| **Priority** | Medium |

### TC-EG-002 — SQL-injection-style search text is treated as plain text

| Field | Value |
|-------|-------|
| **Technique** | Error Guessing |
| **Feature** | Product Discovery & Reviews |
| **Scenario** | Scenario 5 — Customer Searches for Products and Leaves Feedback |
| **Preconditions** | Application running with the seeded catalogue of 12 products; any user (login not required) |
| **Test Data** | search = `' OR '1'='1` |
| **Steps** | 1. Navigate to `/`<br>2. Type `' OR '1'='1` into `#search-input`<br>3. Click Search (`#search-btn`) |
| **Expected Result** | The products page loads normally and shows `#no-results-message` "No products found." (no products listed, no error page) |
| **Priority** | High |

---

## 11. Summary of Test Cases

| # | Test Case ID | Title | Technique | Feature | Scenario | Priority |
|---|--------------|-------|-----------|---------|----------|----------|
| 1 | TC-EP-001 | Registration rejects a password from the 1–7 character partition | Equivalence Partitioning | User Registration | S1 | High |
| 2 | TC-EP-002 | Registration accepts a password from the 8–72 character partition | Equivalence Partitioning | User Registration | S1 | High |
| 3 | TC-BVA-001 | Adding stock + 1 (11) is rejected | Boundary Value Analysis | Shopping Cart | S2 | High |
| 4 | TC-BVA-002 | Adding exactly the stock quantity (10) is accepted | Boundary Value Analysis | Shopping Cart | S2 | High |
| 5 | TC-DT-001 | Address shorter than 10 characters is rejected (R6) | Decision Table Testing | Checkout & Coupons | S3 | High |
| 6 | TC-DT-002 | Item no longer in stock blocks the order (R7) | Decision Table Testing | Checkout & Coupons | S3 | High |
| 7 | TC-ST-001 | Customer cancels a Pending order | State Transition Testing | Order Status & Cancellation | S4 | Medium |
| 8 | TC-ST-002 | Customer can't cancel a Shipped order | State Transition Testing | Order Status & Cancellation | S4 | Medium |
| 9 | TC-SB-001 | End-to-end Cash on Delivery checkout | Scenario-Based Testing | Checkout & Coupons | S3 | High |
| 10 | TC-SB-002 | End-to-end coupon application (WELCOME10) | Scenario-Based Testing | Checkout & Coupons | S3 | High |
| 11 | TC-EG-001 | Second review from a stale tab is refused | Error Guessing | Product Discovery & Reviews | S5 | Medium |
| 12 | TC-EG-002 | SQL-injection-style search text is treated as plain text | Error Guessing | Product Discovery & Reviews | S5 | High |

**Totals:** 12 test cases (2 per technique). 8 are High priority and 4 are Medium. They cover all 5 selected features and all 5 scenarios.
