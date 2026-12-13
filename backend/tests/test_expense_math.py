from backend.expense_math import equal_split, calculate_balances


def test_equal_split():
    result = equal_split(120000, ["A", "B", "C"])
    assert result == {"A": 40000, "B": 40000, "C": 40000}


def test_remainder_split():
    result = equal_split(10000, ["A", "B", "C"])
    assert result == {"A": 3334, "B": 3333, "C": 3333}


def test_subset_split():
    result = equal_split(90000, ["B", "C"])
    assert result == {"B": 45000, "C": 45000}


def test_total_preservation():
    result = equal_split(10000, ["A", "B", "C"])
    assert sum(result.values()) == 10000


def test_single_participant():
    assert equal_split(5000, ["A"]) == {"A": 5000}


def test_net_balances():
    expenses = [
        {
            "payer": "A",
            "amount": 60000,
            "participants": ["A", "B", "C"]
        },
        {
            "payer": "B",
            "amount": 30000,
            "participants": ["A", "B", "C"]
        }
    ]

    result = calculate_balances(["A", "B", "C"], expenses)

    assert result == {"A": 30000, "B": 0, "C": -30000}
    assert sum(result.values()) == 0