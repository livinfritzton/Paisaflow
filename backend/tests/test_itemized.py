import pytest

from backend.itemized import calculate_itemized_bill


def test_complete_restaurant_bill():

    items = [
        {
            "name": "Food",
            "price_paise": 60000,
            "gst_rate": 5,
            "participants": ["A", "B", "C"]
        },
        {
            "name": "Special meal",
            "price_paise": 40000,
            "gst_rate": 18,
            "participants": ["D"]
        },
        {
            "name": "Water",
            "price_paise": 800,
            "gst_rate": 0,
            "participants": ["A", "B", "C", "D"]
        }
    ]

    result = calculate_itemized_bill(items)

    assert result["base_paise"] == 100800
    assert result["gst_paise"] == 10200
    assert result["total_paise"] == 111000

    assert result["shares"] == {
        "A": 21200,
        "B": 21200,
        "C": 21200,
        "D": 47400
    }


def test_zero_gst():

    result = calculate_itemized_bill([
        {
            "name": "Water",
            "price_paise": 1000,
            "gst_rate": 0,
            "participants": ["A", "B"]
        }
    ])

    assert result["gst_paise"] == 0
    assert result["total_paise"] == 1000


def test_gst_rounding():

    result = calculate_itemized_bill([
        {
            "name": "Item",
            "price_paise": 10,
            "gst_rate": 5,
            "participants": ["A"]
        }
    ])

    assert result["gst_paise"] == 1
    assert result["total_paise"] == 11


def test_remainder_distribution():

    result = calculate_itemized_bill([
        {
            "name": "Food",
            "price_paise": 10000,
            "gst_rate": 0,
            "participants": ["A", "B", "C"]
        }
    ])

    assert result["shares"] == {
        "A": 3334,
        "B": 3333,
        "C": 3333
    }

    assert sum(result["shares"].values()) == 10000


def test_empty_bill():

    with pytest.raises(ValueError):
        calculate_itemized_bill([])


def test_invalid_gst():

    with pytest.raises(ValueError):

        calculate_itemized_bill([
            {
                "name": "Food",
                "price_paise": 10000,
                "gst_rate": -5,
                "participants": ["A"]
            }
        ])


def test_duplicate_participants():

    with pytest.raises(ValueError):

        calculate_itemized_bill([
            {
                "name": "Food",
                "price_paise": 10000,
                "gst_rate": 5,
                "participants": ["A", "A"]
            }
        ])


def test_negative_price():

    with pytest.raises(ValueError):

        calculate_itemized_bill([
            {
                "name": "Food",
                "price_paise": -10000,
                "gst_rate": 5,
                "participants": ["A"]
            }
        ])


def test_no_participants():

    with pytest.raises(ValueError):

        calculate_itemized_bill([
            {
                "name": "Food",
                "price_paise": 10000,
                "gst_rate": 5,
                "participants": []
            }
        ])