import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base, get_db


@pytest.fixture
def client():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSession = sessionmaker(bind=engine)

    Base.metadata.create_all(bind=engine)

    def override_get_db():

        db = TestingSession()

        try:
            yield db

        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app, headers={"X-Workspace-Token": "a" * 64}) as test_client:
            yield test_client

    finally:

        app.dependency_overrides.pop(get_db, None)

        Base.metadata.drop_all(bind=engine)

        engine.dispose()


@pytest.fixture
def sample_trip(client):

    response = client.post(
        "/trips",
        json={
            "name": "Test Trip",
            "participants": ["Aarav", "Bhavya"]
        }
    )

    assert response.status_code == 201

    trip = client.get("/trips").json()[0]

    trip_id = trip["id"]

    aarav = trip["participants"][0]["id"]

    bhavya = trip["participants"][1]["id"]

    response = client.post(
        f"/trips/{trip_id}/expenses",
        json={
            "description": "Cab",
            "amount_paise": 100000,
            "payer_id": aarav,
            "participant_ids": [aarav, bhavya]
        }
    )

    assert response.status_code == 201

    return trip_id, aarav, bhavya


def test_partial_repayment(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": aarav,
            "amount_paise": 20000
        }
    )

    assert response.status_code == 201

    dashboard = client.get(
        f"/trips/{trip_id}/dashboard"
    ).json()

    balances = {
        person["id"]: person["net_paise"]
        for person in dashboard["balances"]
    }

    assert balances[aarav] == 30000
    assert balances[bhavya] == -30000

    assert dashboard["total_expense_paise"] == 100000

    assert sum(balances.values()) == 0


def test_full_repayment(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": aarav,
            "amount_paise": 50000
        }
    )

    assert response.status_code == 201

    settlements = client.get(
        f"/trips/{trip_id}/settlements"
    ).json()

    assert settlements["transaction_count"] == 0

    assert settlements["transactions"] == []


def test_overpayment(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": aarav,
            "amount_paise": 60000
        }
    )

    assert response.status_code == 400


def test_self_payment(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": bhavya,
            "amount_paise": 10000
        }
    )

    assert response.status_code == 400


def test_negative_repayment(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": aarav,
            "amount_paise": -10000
        }
    )

    assert response.status_code == 400


def test_invalid_sender(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": 999,
            "receiver_id": aarav,
            "amount_paise": 10000
        }
    )

    assert response.status_code == 400


def test_repayment_history(client, sample_trip):

    trip_id, aarav, bhavya = sample_trip

    response = client.post(
        f"/trips/{trip_id}/repayments",
        json={
            "sender_id": bhavya,
            "receiver_id": aarav,
            "amount_paise": 20000
        }
    )

    assert response.status_code == 201

    history = client.get(
        f"/trips/{trip_id}/repayments"
    ).json()

    assert len(history) == 1

    assert history[0]["amount_paise"] == 20000

    assert history[0]["sender_name"] == "Bhavya"

    assert history[0]["receiver_name"] == "Aarav"