"""
test_validate_order.py - the 11 white-box test cases (TC-WB-001 to TC-WB-011) from
testing/task-2-whitebox/white-box-analysis.md, written as pytest tests.

Each test drives validate_order() down exactly one of the independent paths P1 to P11
of its control flow graph. validate_order() asks get_current_stock() for the live stock
of each cart item; the tests replace that function with a stub that returns the values
named in each test case's "Preconditions / Setup", so no database is needed.

Run from the project root (with the project's virtual environment active):

    python -m pytest testing/task-2-whitebox/test_validate_order.py -v
"""

import os
import sys

import pytest

# Make "app" importable when pytest is started from the project root or from this folder.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, PROJECT_ROOT)

from app import orders  # noqa: E402  (imported after the path is set up)
from app.orders import validate_order  # noqa: E402

USER_ID = 7  # validate_order() never uses user_id, so every test passes the same value
GOOD_ADDRESS = "House 12, Street 4, Gulberg III, Lahore"

RICE = {"product_id": 11, "product_name": "Basmati Rice 5kg", "quantity": 2}
PHONE = {"product_id": 2, "product_name": "Android Smartphone 128GB", "quantity": 1}
LAWN_SUIT = {"product_id": 4, "product_name": "Women's Embroidered Lawn Suit", "quantity": 1}
CRICKET_BAT = {"product_id": 9, "product_name": "Professional Cricket Bat", "quantity": 10}
EARBUDS = {"product_id": 1, "product_name": "Wireless Bluetooth Earbuds", "quantity": 1}


@pytest.fixture
def stub_stock(monkeypatch):
    """Replace orders.get_current_stock with a stub.

    Usage: calls = stub_stock({11: 70}). The stub returns the stock given for each product id
    and records which ids were looked up, so a test can also check the lookup order or that no
    lookup happened at all. Asking for an id that has no value fails the test.
    """
    def install(stock_by_product_id):
        calls = []

        def fake_get_current_stock(product_id):
            calls.append(product_id)
            if product_id not in stock_by_product_id:
                pytest.fail(f"get_current_stock({product_id}) was called but no stub value was set")
            return stock_by_product_id[product_id]

        monkeypatch.setattr(orders, "get_current_stock", fake_get_current_stock)
        return calls

    return install


# ---------------------------------------------------------------------------
# Paths P1 to P5: the function returns before the loop (get_current_stock is never called)
# ---------------------------------------------------------------------------

def test_tc_wb_001_cart_is_none(stub_stock):
    """P1: START, N1, D1a(Yes), N2, END. The first 'or' operand is true, so len() is skipped."""
    calls = stub_stock({})
    result = validate_order(USER_ID, None, GOOD_ADDRESS)
    assert result == (False, ["Your cart is empty."])
    assert calls == []


def test_tc_wb_002_cart_is_empty_list(stub_stock):
    """P2: D1a(No), D1b(Yes). The second 'or' operand is true."""
    calls = stub_stock({})
    result = validate_order(USER_ID, [], GOOD_ADDRESS)
    assert result == (False, ["Your cart is empty."])
    assert calls == []


def test_tc_wb_003_address_is_none(stub_stock):
    """P3: D1a(No), D1b(No), D2a(Yes). Non-empty cart but no address at all."""
    calls = stub_stock({})
    result = validate_order(USER_ID, [RICE], None)
    assert result == (False, ["Delivery address is required."])
    assert calls == []


def test_tc_wb_004_address_is_whitespace_only(stub_stock):
    """P4: D2a(No), D2b(Yes). The address is not None, but strip() leaves an empty string."""
    calls = stub_stock({})
    result = validate_order(USER_ID, [RICE], "     ")
    assert result == (False, ["Delivery address is required."])
    assert calls == []


def test_tc_wb_005_address_shorter_than_10_characters(stub_stock):
    """P5: D2b(No), D3(Yes). 'Gulberg 3' is 9 characters after strip()."""
    calls = stub_stock({})
    result = validate_order(USER_ID, [RICE], "  Gulberg 3  ")
    assert result == (False, ["Delivery address must be at least 10 characters."])
    assert calls == []


# ---------------------------------------------------------------------------
# Paths P6 to P9: the loop runs once
# ---------------------------------------------------------------------------

def test_tc_wb_006_all_validations_pass(stub_stock):
    """P6: D3(No), D4(Yes), D5(No), D6(No), D7(No), D4(No), D8(No), N10. Stock 70 >= quantity 2."""
    calls = stub_stock({11: 70})
    result = validate_order(USER_ID, [RICE], GOOD_ADDRESS)
    assert result == (True, [])
    assert calls == [11]


def test_tc_wb_007_product_no_longer_exists(stub_stock):
    """P7: D5(Yes), N6. get_current_stock returns None because the product row is gone."""
    calls = stub_stock({2: None})
    result = validate_order(USER_ID, [PHONE], GOOD_ADDRESS)
    assert result == (False, ["Product 'Android Smartphone 128GB' is no longer available."])
    assert calls == [2]


def test_tc_wb_008_product_is_out_of_stock(stub_stock):
    """P8: D5(No), D6(Yes), N7. Stock is exactly 0."""
    calls = stub_stock({4: 0})
    result = validate_order(USER_ID, [LAWN_SUIT], GOOD_ADDRESS)
    assert result == (False, ["'Women's Embroidered Lawn Suit' is out of stock."])
    assert calls == [4]


def test_tc_wb_009_quantity_more_than_stock(stub_stock):
    """P9: D5(No), D6(No), D7(Yes), N8. Quantity 10 is more than the stock of 8."""
    calls = stub_stock({9: 8})
    result = validate_order(USER_ID, [CRICKET_BAT], GOOD_ADDRESS)
    assert result == (False, ["Only 8 available for 'Professional Cricket Bat'."])
    assert calls == [9]


# ---------------------------------------------------------------------------
# Paths P10 and P11: the loop runs twice
# ---------------------------------------------------------------------------

def test_tc_wb_010_two_items_only_the_second_fails(stub_stock):
    """P10: item 1 is fine (D7(No) back edge), item 2 no longer exists. One error, order rejected."""
    calls = stub_stock({1: 45, 2: None})
    result = validate_order(USER_ID, [EARBUDS, PHONE], GOOD_ADDRESS)
    assert result == (False, ["Product 'Android Smartphone 128GB' is no longer available."])
    assert calls == [1, 2]


def test_tc_wb_011_two_items_both_fail_and_errors_are_collected(stub_stock):
    """P11: item 1 is missing, item 2 is out of stock. Both errors are kept, in cart order."""
    calls = stub_stock({2: None, 4: 0})
    result = validate_order(USER_ID, [PHONE, LAWN_SUIT], GOOD_ADDRESS)
    assert result == (False, [
        "Product 'Android Smartphone 128GB' is no longer available.",
        "'Women's Embroidered Lawn Suit' is out of stock.",
    ])
    assert calls == [2, 4]
