# Task 2 — White-box Testing: `validate_order`

## 1. Introduction

White-box (structural) testing designs test cases from the **internal structure of the code** rather than from its external specification. The tester reads the source, models its control flow as a **Control Flow Graph (CFG)**, measures its logical complexity with **McCabe's cyclomatic complexity V(G)**, and then derives a set of **independent (basis) paths**. Each basis path becomes a test case. Executing all of them guarantees that every statement and every branch outcome in the function runs at least once.

For this assignment we analysed `validate_order(user_id, cart_items, delivery_address)` from `app/orders.py` in the Daraz Clone application. It is the business rule that decides whether a customer's cart can become an order. `place_order()` calls it before any database write, so a mistake in any of its branches would let invalid orders through or wrongly block valid ones.

## 2. Function Selection Rationale

`validate_order` is a strong white-box candidate:
- **Several clearly separated decision points:** two compound conditions joined with `or`, a simple length check, an `if`/`elif`/`elif` chain and a final `if`.
- **One loop:** the `for` loop over the cart items, which gives the CFG a back edge and makes the number of loop iterations part of path selection.
- **Deterministic:** for the same inputs and the same stock levels it always returns the same `(is_valid, errors)` tuple.
- **No side effects:** it only reads, and the only outside dependency is `get_current_stock(product_id)`. That function returns an `int` or `None`, is easy to reason about, and is easy to stub during testing.
- **No Flask request, session or HTTP code mixed in,** so it can be called and tested on its own.

## 3. Selected Function — Source Code

Copied verbatim from `app/orders.py`, lines 37–76. The comment block on lines 37–41 sits directly above the function. All line numbers below refer to this file.

```python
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
```

**Line reference:**
- 42 `def validate_order(...)`
- 44 `errors = []`
- 47–49 Condition 1
- 52–54 Condition 2
- 57–59 Condition 3
- 62 `for`
- 63 `get_current_stock`
- 65–70 the `if`/`elif`/`elif` chain
- 73–74 `if errors`
- 76 `return True, []`

> **Observation:** the parameter `user_id` is accepted but **never used** inside the function. It has no effect on any path, so the test cases pass a fixed value.

### 3.1 Inputs the function reads

`cart_items` normally comes from `get_user_cart(user_id)` in `app/cart.py`. Each item there is a dict with the keys:
- `cart_item_id`, `product_id`, `product_name`, `product_image`
- `available_stock`, `quantity`, `unit_price`, `line_total`

`validate_order` reads **only** `product_id`, `product_name` and `quantity`, so the test inputs below contain just those three keys. The live stock is fetched separately through `get_current_stock(product_id)`, which returns the product's stock as an `int`, or `None` if the product doesn't exist.

## 4. Basic Block Breakdown

**Predicate-counting convention** (applied the same way in the CFG and all three complexity methods):
- Each `if`, `elif` and `for` counts as **one predicate**.
- Each short-circuit `or` / `and` inside a condition counts as an **additional predicate**. The condition is split into one decision node per operand, because Python evaluates the operands separately and can skip the second one.
- So line 47 (`cart_items is None or len(cart_items) == 0`) becomes **D1a** and **D1b**, and line 52 (`delivery_address is None or delivery_address.strip() == ""`) becomes **D2a** and **D2b**.

| Node | Source line(s) | Code | Role |
|------|----------------|------|------|
| START | 42 | `def validate_order(user_id, cart_items, delivery_address):` | Entry |
| N1 | 44 | `errors = []` | Statement |
| D1a | 47 (left operand) | `cart_items is None` | Predicate |
| D1b | 47 (right operand) | `len(cart_items) == 0` | Predicate |
| N2 | 48–49 | `errors.append("Your cart is empty.")` · `return False, errors` | Statement + return |
| D2a | 52 (left operand) | `delivery_address is None` | Predicate |
| D2b | 52 (right operand) | `delivery_address.strip() == ""` | Predicate |
| N3 | 53–54 | `errors.append("Delivery address is required.")` · `return False, errors` | Statement + return |
| D3 | 57 | `len(delivery_address.strip()) < 10` | Predicate |
| N4 | 58–59 | `errors.append("Delivery address must be at least 10 characters.")` · `return False, errors` | Statement + return |
| D4 | 62 | `for item in cart_items:` (is there a next item?) | Predicate (loop) |
| N5 | 63 | `stock = get_current_stock(item["product_id"])` | Statement |
| D5 | 65 | `if stock is None:` | Predicate |
| N6 | 66 | `errors.append(f"Product '{...}' is no longer available.")` | Statement |
| D6 | 67 | `elif stock == 0:` | Predicate |
| N7 | 68 | `errors.append(f"'{...}' is out of stock.")` | Statement |
| D7 | 69 | `elif item["quantity"] > stock:` | Predicate |
| N8 | 70 | `errors.append(f"Only {stock} available for '{...}'.")` | Statement |
| D8 | 73 | `if errors:` | Predicate |
| N9 | 74 | `return False, errors` | Return |
| N10 | 76 | `return True, []` | Return |
| END | — | single exit point that all five `return` statements flow into | Exit |

**Totals:** 22 nodes. That's 10 predicate nodes (D1a, D1b, D2a, D2b, D3, D4, D5, D6, D7, D8), 10 statement/return nodes (N1–N10), plus START and END.

## 5. Control Flow Graph

```mermaid
flowchart TD
    START(["START"])
    N1["N1: errors = []"]
    D1A{"D1a: cart_items is None?"}
    D1B{"D1b: len(cart_items) == 0?"}
    N2["N2: append 'Your cart is empty.'<br/>return False, errors"]
    D2A{"D2a: delivery_address is None?"}
    D2B{"D2b: address.strip() == empty string?"}
    N3["N3: append 'Delivery address is required.'<br/>return False, errors"]
    D3{"D3: stripped address shorter than 10?"}
    N4["N4: append 'Delivery address must be at least 10 characters.'<br/>return False, errors"]
    D4{"D4: for item in cart_items - next item?"}
    N5["N5: stock = get_current_stock(item product_id)"]
    D5{"D5: stock is None?"}
    N6["N6: append 'Product ... is no longer available.'"]
    D6{"D6: stock == 0?"}
    N7["N7: append '... is out of stock.'"]
    D7{"D7: quantity greater than stock?"}
    N8["N8: append 'Only stock available for ...'"]
    D8{"D8: errors not empty?"}
    N9["N9: return False, errors"]
    N10["N10: return True, empty list"]
    END(["END"])

    START --> N1
    N1 --> D1A
    D1A -->|Yes| N2
    D1A -->|No| D1B
    D1B -->|Yes| N2
    D1B -->|No| D2A
    D2A -->|Yes| N3
    D2A -->|No| D2B
    D2B -->|Yes| N3
    D2B -->|No| D3
    D3 -->|Yes| N4
    D3 -->|No| D4
    D4 -->|Yes| N5
    D4 -->|No| D8
    N5 --> D5
    D5 -->|Yes| N6
    D5 -->|No| D6
    D6 -->|Yes| N7
    D6 -->|No| D7
    D7 -->|Yes| N8
    D7 -->|No| D4
    N6 --> D4
    N7 --> D4
    N8 --> D4
    D8 -->|Yes| N9
    D8 -->|No| N10
    N2 --> END
    N3 --> END
    N4 --> END
    N9 --> END
    N10 --> END
```

*How the shapes map:* rectangles are statement nodes, diamonds are predicate nodes, and stadium ovals are START and END. All four ends of the loop body loop back to the `for` decision **D4**: after N6, N7 or N8, and from D7's "No" branch when the item is fine. D4's "No" edge leaves the loop once every item has been checked.

### 5.1 Edge list

| # | Edge | # | Edge | # | Edge | # | Edge |
|---|------|---|------|---|------|---|------|
| 1 | START → N1 | 9 | D2b → N3 (Yes) | 17 | D5 → D6 (No) | 25 | D8 → N9 (Yes) |
| 2 | N1 → D1a | 10 | D2b → D3 (No) | 18 | D6 → N7 (Yes) | 26 | D8 → N10 (No) |
| 3 | D1a → N2 (Yes) | 11 | D3 → N4 (Yes) | 19 | D6 → D7 (No) | 27 | N2 → END |
| 4 | D1a → D1b (No) | 12 | D3 → D4 (No) | 20 | D7 → N8 (Yes) | 28 | N3 → END |
| 5 | D1b → N2 (Yes) | 13 | D4 → N5 (Yes, next item) | 21 | D7 → D4 (No, back edge) | 29 | N4 → END |
| 6 | D1b → D2a (No) | 14 | D4 → D8 (No, loop done) | 22 | N6 → D4 (back edge) | 30 | N9 → END |
| 7 | D2a → N3 (Yes) | 15 | N5 → D5 | 23 | N7 → D4 (back edge) | 31 | N10 → END |
| 8 | D2a → D2b (No) | 16 | D5 → N6 (Yes) | 24 | N8 → D4 (back edge) | | |

## 6. Cyclomatic Complexity

The convention from Section 4 applies to all three methods: each `if`, `elif` and `for` is one predicate, and each `or` adds a further predicate. The two `or` conditions are already split into separate nodes, so the graph, the predicate count and the regions all reflect the same decision structure.

### Method 1 — Edge/Node formula

- **E** (edges) = **31** (see the edge list in 5.1)
- **N** (nodes) = **22** (START, N1–N10, D1a, D1b, D2a, D2b, D3–D8, END)

**V(G) = E − N + 2 = 31 − 22 + 2 = 11**

### Method 2 — Predicate count

| # | Predicate node | Source |
|---|----------------|--------|
| 1 | D1a | line 47: `cart_items is None` |
| 2 | D1b | line 47: `len(cart_items) == 0` (second operand of `or`) |
| 3 | D2a | line 52: `delivery_address is None` |
| 4 | D2b | line 52: `delivery_address.strip() == ""` (second operand of `or`) |
| 5 | D3 | line 57: `if len(delivery_address.strip()) < 10` |
| 6 | D4 | line 62: `for item in cart_items` |
| 7 | D5 | line 65: `if stock is None` |
| 8 | D6 | line 67: `elif stock == 0` |
| 9 | D7 | line 69: `elif item["quantity"] > stock` |
| 10 | D8 | line 73: `if errors` |

**P = 10. V(G) = P + 1 = 10 + 1 = 11**

### Method 3 — Regions

Drawn as a planar graph, the CFG divides the plane into closed regions. Each binary decision closes exactly one region, and the unbounded outside counts as one more.

| Region | Bounded by | Description |
|--------|------------|-------------|
| R1 | D1a → N2 and D1a → D1b → N2 | The two ways of reaching "cart is empty" (None, or zero length) |
| R2 | D1b → N2 → END and D1b → D2a → … → END | Between the empty-cart exit and the rest of the function |
| R3 | D2a → N3 and D2a → D2b → N3 | The two ways of reaching "address is required" (None, or blank) |
| R4 | D2b → N3 → END and D2b → D3 → … → END | Between the missing-address exit and the rest of the function |
| R5 | D3 → N4 → END and D3 → D4 → … → END | Between the short-address exit and the stock-checking part |
| R6 | D4 → N5 → D5 → D6 → D7 → D4 | The loop itself: one full pass over an item that is in stock (D7 "No" back edge) |
| R7 | D5 → N6 → D4 and D5 → D6 → D7 → D4 | Between the "no longer available" branch and the remaining checks |
| R8 | D6 → N7 → D4 and D6 → D7 → D4 | Between the "out of stock" branch and the quantity check |
| R9 | D7 → N8 → D4 and D7 → D4 | Between the "not enough stock" branch and the "item OK" back edge |
| R10 | D8 → N9 → END and D8 → N10 → END | The final decision: return the errors, or return success |
| R11 | outside the graph | The unbounded outer region |

**R = 10 closed regions + 1 outer region = 11. V(G) = R = 11**

### Result

| Method | Calculation | V(G) |
|--------|-------------|------|
| Edge/Node | 31 − 22 + 2 | 11 |
| Predicates | 10 + 1 | 11 |
| Regions | 10 + 1 | 11 |

**All three methods agree: V(G) = 11.**

> **Convention note:** if each `or` condition were counted as a single predicate, as some textbooks do, the CFG would have 2 fewer predicate nodes and V(G) would be 9. We count each `or` operand separately because short-circuit evaluation creates a real extra branch: when `cart_items is None` is true, `len(cart_items)` is never evaluated, and that path must be tested on its own.

## 7. Independent Execution Paths

An independent (basis) path adds something not covered by the paths before it. V(G) = 11, so the basis set has **11 paths**:

- **P1–P9** each add at least one new edge. Together they cover all 31 edges.
- **P10–P11** can't add a new edge, because every edge is already covered. They are still independent in McCabe's sense: their edge-count vectors (how many times each edge is taken) can't be produced by adding and subtracting P1–P9. Both go **round the loop twice**, which is the only extra freedom left in the graph.
- The theoretically possible path that **skips the loop entirely** (D3 "No" → D4 "No") is **infeasible**. A cart that reaches the loop always has at least one item, because the empty-cart checks D1a/D1b return earlier. P10 and P11 take its place in the basis.

| Path | Node traversal | What it exercises |
|------|----------------|-------------------|
| **P1** | START → N1 → D1a(Yes) → N2 → END | `cart_items` is `None`: the first operand of the `or` is true, so the length check is skipped and the function returns "Your cart is empty." |
| **P2** | START → N1 → D1a(No) → D1b(Yes) → N2 → END | `cart_items` is an empty list: the second `or` operand is true, so the function returns "Your cart is empty." |
| **P3** | START → N1 → D1a(No) → D1b(No) → D2a(Yes) → N3 → END | Non-empty cart but `delivery_address` is `None`: returns "Delivery address is required." |
| **P4** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(Yes) → N3 → END | Address is whitespace only (blank after `strip()`): returns "Delivery address is required." |
| **P5** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(Yes) → N4 → END | Address of 1–9 characters after stripping: returns "Delivery address must be at least 10 characters." |
| **P6** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(No) → D4(No) → D8(No) → N10 → END | All checks pass; the loop runs **once** for an item with enough stock; returns `(True, [])` |
| **P7** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(No) → D8(Yes) → N9 → END | The loop runs **once**; the product no longer exists (`stock is None`); returns the "no longer available" error |
| **P8** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(Yes) → N7 → D4(No) → D8(Yes) → N9 → END | The loop runs **once**; the product has stock 0; returns the "out of stock" error |
| **P9** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(Yes) → N8 → D4(No) → D8(Yes) → N9 → END | The loop runs **once**; the requested quantity is more than the stock; returns the "Only X available" error |
| **P10** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(No) → D8(Yes) → N9 → END | The loop runs **twice**: item 1 is fine (D7 "No" back edge), item 2 no longer exists. **Only some items fail**, so the order is still rejected with one error. |
| **P11** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(Yes) → N5 → D5(No) → D6(Yes) → N7 → D4(No) → D8(Yes) → N9 → END | The loop runs **twice** and **both** items fail for different reasons (missing, then out of stock). Errors are **collected** rather than returned at the first one, so the result lists two errors in cart order. |

## 8. Path-Based Test Cases

All cases call `validate_order` directly with the inputs shown. `user_id` is not used by the function, so a fixed `user_id=7` is passed everywhere.
- **Stubs:** where a path reaches the loop, the Preconditions say what the stubbed `get_current_stock` must return. Replace `app.orders.get_current_stock` with a function that returns these values for the given product ids.
- **Product data:** names and ids come from the seeded products in `database/schema.sql`.
- **Expected return values** are written as exact Python literals.

### TC-WB-001 — Cart is `None` (short-circuit on the first `or` operand)

| Field | Value |
|-------|-------|
| **Covers Path** | P1 — `cart_items is None`, so the function returns immediately with "Your cart is empty." |
| **Inputs** | `user_id=7`, `cart_items=None`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | No stub needed; `get_current_stock` is never called on this path |
| **Expected Return** | `(False, ["Your cart is empty."])` |
| **Traversed Nodes** | START → N1 → D1a(Yes) → N2 → END |
| **Priority** | Medium |

### TC-WB-002 — Cart is an empty list

| Field | Value |
|-------|-------|
| **Covers Path** | P2 — `cart_items` is `[]`, so the second `or` operand is true |
| **Inputs** | `user_id=7`, `cart_items=[]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | No stub needed; `get_current_stock` is never called |
| **Expected Return** | `(False, ["Your cart is empty."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(Yes) → N2 → END |
| **Priority** | High |

### TC-WB-003 — Delivery address is `None`

| Field | Value |
|-------|-------|
| **Covers Path** | P3 — non-empty cart, `delivery_address is None` |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 11, 'product_name': 'Basmati Rice 5kg', 'quantity': 2}]`, `delivery_address=None` |
| **Preconditions / Setup** | No stub needed; the function returns before the loop |
| **Expected Return** | `(False, ["Delivery address is required."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(Yes) → N3 → END |
| **Priority** | High |

### TC-WB-004 — Delivery address is whitespace only

| Field | Value |
|-------|-------|
| **Covers Path** | P4 — the address isn't `None`, but `strip()` makes it an empty string |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 11, 'product_name': 'Basmati Rice 5kg', 'quantity': 2}]`, `delivery_address="     "` (5 spaces) |
| **Preconditions / Setup** | No stub needed; the function returns before the loop |
| **Expected Return** | `(False, ["Delivery address is required."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(Yes) → N3 → END |
| **Priority** | Medium |

### TC-WB-005 — Delivery address shorter than 10 characters

| Field | Value |
|-------|-------|
| **Covers Path** | P5 — the address is present but only 9 characters after stripping |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 11, 'product_name': 'Basmati Rice 5kg', 'quantity': 2}]`, `delivery_address="  Gulberg 3  "` (9 characters after `strip()`) |
| **Preconditions / Setup** | No stub needed; the function returns before the loop |
| **Expected Return** | `(False, ["Delivery address must be at least 10 characters."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(Yes) → N4 → END |
| **Priority** | High |

### TC-WB-006 — All validations pass with 1 in-stock item

| Field | Value |
|-------|-------|
| **Covers Path** | P6 — every check passes and the loop runs once for an item with enough stock |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 11, 'product_name': 'Basmati Rice 5kg', 'quantity': 2}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(11)` to return `70` |
| **Expected Return** | `(True, [])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(No) → D4(No) → D8(No) → N10 → END |
| **Priority** | High |

### TC-WB-007 — Product no longer exists (`stock is None`)

| Field | Value |
|-------|-------|
| **Covers Path** | P7 — the loop runs once and the product was deleted after it was added to the cart |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 2, 'product_name': 'Android Smartphone 128GB', 'quantity': 1}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(2)` to return `None` (product row missing) |
| **Expected Return** | `(False, ["Product 'Android Smartphone 128GB' is no longer available."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(No) → D8(Yes) → N9 → END |
| **Priority** | High |

### TC-WB-008 — Product is out of stock (`stock == 0`)

| Field | Value |
|-------|-------|
| **Covers Path** | P8 — the loop runs once and the product has zero stock |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 4, 'product_name': "Women's Embroidered Lawn Suit", 'quantity': 1}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(4)` to return `0` (this product is seeded with stock 0) |
| **Expected Return** | `(False, ["'Women's Embroidered Lawn Suit' is out of stock."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(Yes) → N7 → D4(No) → D8(Yes) → N9 → END |
| **Priority** | High |

### TC-WB-009 — Requested quantity is more than the stock

| Field | Value |
|-------|-------|
| **Covers Path** | P9 — the loop runs once; stock is positive but smaller than the quantity |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 9, 'product_name': 'Professional Cricket Bat', 'quantity': 10}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(9)` to return `8` (the seeded stock) |
| **Expected Return** | `(False, ["Only 8 available for 'Professional Cricket Bat'."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(Yes) → N8 → D4(No) → D8(Yes) → N9 → END |
| **Priority** | High |

### TC-WB-010 — Two items, only the second fails

| Field | Value |
|-------|-------|
| **Covers Path** | P10 — the loop runs twice: item 1 passes, item 2 no longer exists |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 1, 'product_name': 'Wireless Bluetooth Earbuds', 'quantity': 1}, {'product_id': 2, 'product_name': 'Android Smartphone 128GB', 'quantity': 1}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(1)` to return `45` and `get_current_stock(2)` to return `None` |
| **Expected Return** | `(False, ["Product 'Android Smartphone 128GB' is no longer available."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(No) → D6(No) → D7(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(No) → D8(Yes) → N9 → END |
| **Priority** | High |

### TC-WB-011 — Two items both fail, and both errors are collected

| Field | Value |
|-------|-------|
| **Covers Path** | P11 — the loop runs twice: item 1 no longer exists, item 2 is out of stock. The function keeps both errors in cart order. |
| **Inputs** | `user_id=7`, `cart_items=[{'product_id': 2, 'product_name': 'Android Smartphone 128GB', 'quantity': 1}, {'product_id': 4, 'product_name': "Women's Embroidered Lawn Suit", 'quantity': 1}]`, `delivery_address="House 12, Street 4, Gulberg III, Lahore"` |
| **Preconditions / Setup** | Stub `get_current_stock(2)` to return `None` and `get_current_stock(4)` to return `0` |
| **Expected Return** | `(False, ["Product 'Android Smartphone 128GB' is no longer available.", "'Women's Embroidered Lawn Suit' is out of stock."])` |
| **Traversed Nodes** | START → N1 → D1a(No) → D1b(No) → D2a(No) → D2b(No) → D3(No) → D4(Yes) → N5 → D5(Yes) → N6 → D4(Yes) → N5 → D5(No) → D6(Yes) → N7 → D4(No) → D8(Yes) → N9 → END |
| **Priority** | Medium |

## 9. Summary

| Test Case | Path Covered | Short Input Description | Expected Return | Priority |
|-----------|--------------|-------------------------|-----------------|----------|
| TC-WB-001 | P1 | `cart_items=None` | `(False, ["Your cart is empty."])` | Medium |
| TC-WB-002 | P2 | `cart_items=[]` | `(False, ["Your cart is empty."])` | High |
| TC-WB-003 | P3 | 1 item, `delivery_address=None` | `(False, ["Delivery address is required."])` | High |
| TC-WB-004 | P4 | 1 item, address of 5 spaces | `(False, ["Delivery address is required."])` | Medium |
| TC-WB-005 | P5 | 1 item, address `"  Gulberg 3  "` (9 chars after strip) | `(False, ["Delivery address must be at least 10 characters."])` | High |
| TC-WB-006 | P6 | 1 item, stock 70 ≥ quantity 2, valid address | `(True, [])` | High |
| TC-WB-007 | P7 | 1 item, stock `None` (product deleted) | `(False, ["Product 'Android Smartphone 128GB' is no longer available."])` | High |
| TC-WB-008 | P8 | 1 item, stock `0` | `(False, ["'Women's Embroidered Lawn Suit' is out of stock."])` | High |
| TC-WB-009 | P9 | 1 item, quantity 10 > stock 8 | `(False, ["Only 8 available for 'Professional Cricket Bat'."])` | High |
| TC-WB-010 | P10 | 2 items: first OK (stock 45), second missing | `(False, ["Product 'Android Smartphone 128GB' is no longer available."])` | High |
| TC-WB-011 | P11 | 2 items: first missing, second stock 0 | `(False, ["Product 'Android Smartphone 128GB' is no longer available.", "'Women's Embroidered Lawn Suit' is out of stock."])` | Medium |

**V(G) = 11 → 11 independent paths → 11 test cases.**
- Together, TC-WB-001 to TC-WB-009 achieve **100% statement coverage and 100% branch (edge) coverage**. Each `or` operand is covered separately, which also gives full condition coverage.
- TC-WB-010 and TC-WB-011 complete the basis set by going round the loop twice, including the "only some items fail" and "several errors collected" cases.

---

*Note: the test cases in this document are **designed** only. The user will execute them and record the results manually as a supplementary exercise. Task 3 proper only requires executing the Task 1 black-box test cases.*
