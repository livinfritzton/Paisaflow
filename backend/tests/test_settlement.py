import pytest
from backend.settlement import simplify_debts


def test_simple_settlement():
    balances = {"A": 50000, "B": -50000}

    assert simplify_debts(balances) == [
        {
            "from": "B",
            "to": "A",
            "amount_paise": 50000
        }
    ]


def test_multiple_participants():
    balances = {
        "A": 90000,
        "B": -45000,
        "C": -45000,
        "D": 0
    }

    result = simplify_debts(balances)

    assert len(result) == 2
    assert sum(t["amount_paise"] for t in result) == 90000


def test_already_settled():
    assert simplify_debts({"A": 0, "B": 0}) == []


def test_empty_balances():
    assert simplify_debts({}) == []


def test_invalid_balances():
    with pytest.raises(ValueError):
        simplify_debts({"A": 500, "B": -300})


def test_complete_settlement():
    balances = {
        "A": 60000,
        "B": -40000,
        "C": 20000,
        "D": -40000
    }

    remaining = balances.copy()

    for transaction in simplify_debts(balances):
        amount = transaction["amount_paise"]

        remaining[transaction["from"]] += amount
        remaining[transaction["to"]] -= amount

    assert all(value == 0 for value in remaining.values())

    assert balances["A"] == 60000