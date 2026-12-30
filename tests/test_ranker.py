import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "analyser"))
from ranker import rank

def cause(first_bad):
    return rank(list(first_bad), first_bad)[0][1]

def test_inventory_failure_spreads_upwards():
    assert cause({"orders": 1, "payments": 1, "inventory": 1}) == "inventory"

def test_inventory_wins_even_if_noticed_last():
    assert cause({"orders": 1, "payments": 2, "inventory": 3}) == "inventory"

def test_payments_failure():
    assert cause({"orders": 1, "payments": 1}) == "payments"

def test_orders_failure():
    assert cause({"orders": 1}) == "orders"