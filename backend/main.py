
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    Trip,
    Participant,
    Expense as DBExpense,
    ExpenseParticipant
)
from backend.expense_math import equal_split, calculate_balances


app = FastAPI(title="PaisaFlow API")


# ==========================
# REQUEST MODELS
# ==========================

class SplitRequest(BaseModel):
    amount_paise: int
    participants: list[str]


class Expense(BaseModel):
    payer: str
    amount: int
    participants: list[str]


class BalanceRequest(BaseModel):
    participants: list[str]
    expenses: list[Expense]


class TripRequest(BaseModel):
    name: str
    participants: list[str]

class CreateExpenseRequest(BaseModel):
    description: str
    amount_paise: int
    payer_id: int
    participant_ids: list[int]
# ==========================
# HOME ENDPOINT
# ==========================

@app.get("/")
def home():
    return {"message": "Welcome to PaisaFlow"}


# ==========================
# EXPENSE SPLITTING
# ==========================

@app.post("/split")
def split_expense(request: SplitRequest):
    try:
        result = equal_split(
            request.amount_paise,
            request.participants
        )

        return {"shares": result}

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================
# NET BALANCE CALCULATION
# ==========================

@app.post("/balances")
def get_balances(request: BalanceRequest):
    try:
        members = request.participants

        if not members:
            raise ValueError("Trip must have participants")

        if len(members) != len(set(members)):
            raise ValueError("Duplicate trip participants")

        expenses = []

        for expense in request.expenses:

            if expense.payer not in members:
                raise ValueError("Payer is not a trip member")

            for person in expense.participants:
                if person not in members:
                    raise ValueError("Invalid expense participant")

            expenses.append(expense.model_dump())

        result = calculate_balances(members, expenses)

        return {"balances": result}

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==========================
# CREATE TRIP
# ==========================

@app.post("/trips", status_code=201)
def create_trip(
    request: TripRequest,
    db: Session = Depends(get_db)
):
    name = request.name.strip()

    members = [
        person.strip()
        for person in request.participants
    ]

    if not name or len(name) > 150:
        raise HTTPException(400, "Invalid trip name")

    if not members:
        raise HTTPException(400, "Add at least one participant")

    if any(not person or len(person) > 100 for person in members):
        raise HTTPException(400, "Invalid participant name")

    if len(members) != len(set(members)):
        raise HTTPException(400, "Duplicate participants")

    trip = Trip(name=name)

    db.add(trip)
    db.flush()

    for person in members:

        participant = Participant(
            name=person,
            trip_id=trip.id
        )

        db.add(participant)

    db.commit()
    db.refresh(trip)

    return {
        "id": trip.id,
        "name": trip.name,
        "participants": members
    }


# ==========================
# RETRIEVE SAVED TRIPS
# ==========================

@app.get("/trips")
def get_trips(db: Session = Depends(get_db)):

    trips = db.query(Trip).order_by(Trip.id).all()

    result = []

    for trip in trips:

        members = db.query(Participant).filter(
            Participant.trip_id == trip.id
        ).order_by(Participant.id).all()

        result.append({
            "id": trip.id,
            "name": trip.name,
            "participants": [
                {
                    "id": person.id,
                    "name": person.name
                }
                for person in members
            ]
        })

    return result
@app.post("/trips/{trip_id}/expenses", status_code=201)
def create_expense(
    trip_id: int,
    request: CreateExpenseRequest,
    db: Session = Depends(get_db)
):
    trip = db.get(Trip, trip_id)

    if trip is None:
        raise HTTPException(404, "Trip not found")

    members = db.query(Participant).filter(
        Participant.trip_id == trip_id
    ).all()

    member_ids = {person.id for person in members}

    if request.payer_id not in member_ids:
        raise HTTPException(400, "Invalid payer")

    for person_id in request.participant_ids:
        if person_id not in member_ids:
            raise HTTPException(400, "Invalid participant")

    description = request.description.strip()

    if not description or len(description) > 200:
        raise HTTPException(400, "Invalid description")

    try:
        shares = equal_split(
            request.amount_paise,
            sorted(request.participant_ids)
        )

    except ValueError as error:
        raise HTTPException(400, str(error))

    expense = DBExpense(
        description=description,
        amount_paise=request.amount_paise,
        trip_id=trip_id,
        payer_id=request.payer_id
    )

    db.add(expense)
    db.flush()

    for person_id in request.participant_ids:
        db.add(
            ExpenseParticipant(
                expense_id=expense.id,
                participant_id=person_id
            )
        )

    db.commit()
    db.refresh(expense)

    return {
        "id": expense.id,
        "description": expense.description,
        "amount_paise": expense.amount_paise,
        "shares": shares
    }
@app.get("/trips/{trip_id}/expenses")
def get_expenses(
    trip_id: int,
    db: Session = Depends(get_db)
):
    trip = db.get(Trip, trip_id)

    if trip is None:
        raise HTTPException(404, "Trip not found")

    expenses = db.query(DBExpense).filter(
        DBExpense.trip_id == trip_id
    ).order_by(DBExpense.id).all()

    members = db.query(Participant).filter(
        Participant.trip_id == trip_id
    ).all()

    names = {
        person.id: person.name
        for person in members
    }

    result = []

    for expense in expenses:

        consumers = db.query(ExpenseParticipant).filter(
            ExpenseParticipant.expense_id == expense.id
        ).order_by(
            ExpenseParticipant.participant_id
        ).all()

        participant_ids = [
            person.participant_id
            for person in consumers
        ]

        shares = equal_split(
            expense.amount_paise,
            participant_ids
        )

        result.append({
            "id": expense.id,
            "description": expense.description,
            "amount_paise": expense.amount_paise,
            "payer_id": expense.payer_id,
            "payer": names[expense.payer_id],
            "participants": [
                {
                    "id": person_id,
                    "name": names[person_id],
                    "share_paise": shares[person_id]
                }
                for person_id in participant_ids
            ]
        })

    return result
@app.get("/trips/{trip_id}/dashboard")
def get_dashboard(
    trip_id: int,
    db: Session = Depends(get_db)
):
    trip = db.get(Trip, trip_id)

    if trip is None:
        raise HTTPException(404, "Trip not found")

    members = db.query(Participant).filter(
        Participant.trip_id == trip_id
    ).order_by(Participant.id).all()

    expenses = db.query(DBExpense).filter(
        DBExpense.trip_id == trip_id
    ).all()

    paid = {}
    owed = {}

    for person in members:
        paid[person.id] = 0
        owed[person.id] = 0

    total_expense = 0

    for expense in expenses:

        total_expense += expense.amount_paise

        paid[expense.payer_id] += expense.amount_paise

        consumers = db.query(ExpenseParticipant).filter(
            ExpenseParticipant.expense_id == expense.id
        ).order_by(
            ExpenseParticipant.participant_id
        ).all()

        participant_ids = [
            person.participant_id
            for person in consumers
        ]

        shares = equal_split(
            expense.amount_paise,
            participant_ids
        )

        for person_id, share in shares.items():
            owed[person_id] += share

    result = []

    for person in members:

        net = paid[person.id] - owed[person.id]

        result.append({
            "id": person.id,
            "name": person.name,
            "paid_paise": paid[person.id],
            "share_paise": owed[person.id],
            "net_paise": net
        })

    return {
        "trip_id": trip.id,
        "trip_name": trip.name,
        "total_expense_paise": total_expense,
        "expense_count": len(expenses),
        "participant_count": len(members),
        "balances": result
    }