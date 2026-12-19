from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app, headers={"X-Workspace-Token": "a" * 64})


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to PaisaFlow"
    }


def test_split():
    response = client.post("/split", json={
        "amount_paise": 10000,
        "participants": ["A", "B", "C"]
    })

    assert response.status_code == 200
    assert response.json() == {
        "shares": {"A": 3334, "B": 3333, "C": 3333}
    }


def test_negative_amount():
    response = client.post("/split", json={
        "amount_paise": -500,
        "participants": ["A", "B"]
    })

    assert response.status_code == 400


def test_invalid_type():
    response = client.post("/split", json={
        "amount_paise": "hello",
        "participants": ["A", "B"]
    })

    assert response.status_code == 422


def test_balances():
    response = client.post("/balances", json={
        "participants": ["A", "B", "C"],
        "expenses": [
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
    })

    assert response.status_code == 200
    assert response.json() == {
        "balances": {"A": 30000, "B": 0, "C": -30000}
    }


def test_invalid_payer():
    response = client.post("/balances", json={
        "participants": ["A", "B"],
        "expenses": [
            {
                "payer": "C",
                "amount": 10000,
                "participants": ["A", "B"]
            }
        ]
    })

    assert response.status_code == 400


def test_empty_expenses():
    response = client.post("/balances", json={
        "participants": ["A", "B", "C"],
        "expenses": []
    })

    assert response.status_code == 200
    assert response.json() == {
        "balances": {"A": 0, "B": 0, "C": 0}
    }