import os
from fastapi import APIRouter
from backend.workspace import require_workspace
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, StrictInt
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from backend.database import get_db
from backend.models import (
    Trip,
    Participant,
    Expense as DBExpense,
    ExpenseParticipant,
    ExpenseItem,
    Repayment
)

from backend.expense_math import equal_split, calculate_balances
from backend.settlement import simplify_debts
from backend.itemized import calculate_itemized_bill


app = FastAPI(title="PaisaFlow API")

trip_router = APIRouter(
    dependencies=[Depends(require_workspace)]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173", "https://paisaflow-6x5j.onrender.com",
        *([os.environ["FRONTEND_URL"].rstrip("/")]
          if os.getenv("FRONTEND_URL") else [])
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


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
    amount_paise: StrictInt
    payer_id: StrictInt
    participant_ids: list[StrictInt]


class ItemRequest(BaseModel):
    name: str
    price_paise: StrictInt
    gst_rate: StrictInt
    participants: list[StrictInt]


class ItemizedExpenseRequest(BaseModel):
    description: str
    payer_id: StrictInt
    items: list[ItemRequest]


class RepaymentRequest(BaseModel):
    sender_id: StrictInt
    receiver_id: StrictInt
    amount_paise: StrictInt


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
        raise HTTPException(400, str(error))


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
        raise HTTPException(400, str(error))


# ==========================
# CREATE TRIP
# ==========================

@trip_router.post("/trips", status_code=201)
def create_trip(
    request: TripRequest,
    db: Session = Depends(get_db),
    workspace_hash: str = Depends(require_workspace)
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

    trip = Trip(name=name, workspace_hash=workspace_hash)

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

@trip_router.get("/trips")
def get_trips(
    db: Session = Depends(get_db),
    workspace_hash: str = Depends(require_workspace)
):

    trips = db.query(Trip).filter(
        Trip.workspace_hash == workspace_hash
    ).order_by(Trip.id).all()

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


# ==========================
# CREATE NORMAL EXPENSE
# ==========================

@trip_router.post("/trips/{trip_id}/expenses", status_code=201)
def create_expense(
    trip_id: int,
    request: CreateExpenseRequest,
    db: Session = Depends(get_db)
):

    trip = db.query(Trip).filter(
        Trip.id == trip_id
    ).with_for_update().first()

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

    if request.amount_paise > 9223372036854775807:
        raise HTTPException(400, "Expense amount too large")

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
                participant_id=person_id,
                share_paise=shares[person_id]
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


# ==========================
# CREATE ITEMIZED EXPENSE
# ==========================

@trip_router.post(
    "/trips/{trip_id}/itemized-expenses",
    status_code=201
)
def create_itemized_expense(
    trip_id: int,
    request: ItemizedExpenseRequest,
    db: Session = Depends(get_db)
):

    trip = db.query(Trip).filter(
        Trip.id == trip_id
    ).with_for_update().first()

    if trip is None:
        raise HTTPException(404, "Trip not found")

    members = db.query(Participant).filter(
        Participant.trip_id == trip_id
    ).all()

    member_ids = {person.id for person in members}

    if request.payer_id not in member_ids:
        raise HTTPException(400, "Invalid payer")

    description = request.description.strip()

    if not description or len(description) > 200:
        raise HTTPException(400, "Invalid description")

    items = []

    for item in request.items:

        if len(item.name.strip()) > 200:
            raise HTTPException(400, "Item name too long")

        for person_id in item.participants:

            if person_id not in member_ids:
                raise HTTPException(
                    400,
                    "Invalid item participant"
                )

        data = item.model_dump()

        data["participants"] = sorted(
            data["participants"]
        )

        items.append(data)

    try:
        bill = calculate_itemized_bill(items)

    except ValueError as error:
        raise HTTPException(400, str(error))

    if bill["total_paise"] > 9223372036854775807:
        raise HTTPException(400, "Bill amount too large")

    expense = DBExpense(
        description=description,
        amount_paise=bill["total_paise"],
        trip_id=trip_id,
        payer_id=request.payer_id
    )

    db.add(expense)
    db.flush()

    for person_id, share in bill["shares"].items():

        db.add(
            ExpenseParticipant(
                expense_id=expense.id,
                participant_id=person_id,
                share_paise=share
            )
        )

    for item in bill["items"]:

        db.add(
            ExpenseItem(
                expense_id=expense.id,
                name=item["name"],
                price_paise=item["price_paise"],
                gst_rate=item["gst_rate"],
                gst_paise=item["gst_paise"],
                total_paise=item["total_paise"],
                shares={
                    str(k): v
                    for k, v in item["shares"].items()
                }
            )
        )

    db.commit()
    db.refresh(expense)

    return {
        "id": expense.id,
        "description": expense.description,
        **bill
    }


# ==========================
# STORED SHARE HELPER
# ==========================

def get_expense_shares(expense, consumers):

    if not consumers:
        raise HTTPException(500, "Expense has no participants")

    participant_ids = [
        person.participant_id
        for person in consumers
    ]

    if all(person.share_paise is None for person in consumers):

        return equal_split(
            expense.amount_paise,
            participant_ids
        )

    if any(person.share_paise is None for person in consumers):
        raise HTTPException(500, "Incomplete expense shares")

    shares = {
        person.participant_id: person.share_paise
        for person in consumers
    }

    if sum(shares.values()) != expense.amount_paise:
        raise HTTPException(500, "Invalid stored expense shares")

    return shares


# ==========================
# EXPENSE HISTORY
# ==========================

@trip_router.get("/trips/{trip_id}/expenses")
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

        shares = get_expense_shares(expense, consumers)

        items = db.query(ExpenseItem).filter(
            ExpenseItem.expense_id == expense.id
        ).order_by(ExpenseItem.id).all()

        result.append({
            "id": expense.id,
            "description": expense.description,
            "amount_paise": expense.amount_paise,
            "payer_id": expense.payer_id,
            "payer": names[expense.payer_id],

            "expense_type": (
                "itemized" if items else "normal"
            ),

            "participants": [
                {
                    "id": person_id,
                    "name": names[person_id],
                    "share_paise": share
                }
                for person_id, share in shares.items()
            ],

            "items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "price_paise": item.price_paise,
                    "gst_rate": item.gst_rate,
                    "gst_paise": item.gst_paise,
                    "total_paise": item.total_paise,
                    "shares": item.shares
                }
                for item in items
            ]
        })

    return result


# ==========================
# FINANCIAL DASHBOARD
# ==========================

@trip_router.get("/trips/{trip_id}/dashboard")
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

        shares = get_expense_shares(expense, consumers)

        for person_id, share in shares.items():

            owed[person_id] += share

    repayments = db.query(Repayment).filter(
        Repayment.trip_id == trip_id
    ).all()

    sent = {}
    received = {}

    for person in members:

        sent[person.id] = 0
        received[person.id] = 0

    for repayment in repayments:

        sent[repayment.sender_id] += repayment.amount_paise

        received[repayment.receiver_id] += repayment.amount_paise

    result = []

    for person in members:

        net = (
            paid[person.id]
            - owed[person.id]
            + sent[person.id]
            - received[person.id]
        )

        result.append({
            "id": person.id,
            "name": person.name,
            "paid_paise": paid[person.id],
            "share_paise": owed[person.id],
            "repayment_sent_paise": sent[person.id],
            "repayment_received_paise": received[person.id],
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


# ==========================
# DEBT SETTLEMENT
# ==========================

@trip_router.get("/trips/{trip_id}/settlements")
def get_settlements(
    trip_id: int,
    db: Session = Depends(get_db)
):

    dashboard = get_dashboard(trip_id, db)

    balances = {
        person["id"]: person["net_paise"]
        for person in dashboard["balances"]
    }

    names = {
        person["id"]: person["name"]
        for person in dashboard["balances"]
    }

    transactions = simplify_debts(balances)

    result = []

    for transaction in transactions:

        result.append({
            "from_id": transaction["from"],
            "from_name": names[transaction["from"]],
            "to_id": transaction["to"],
            "to_name": names[transaction["to"]],
            "amount_paise": transaction["amount_paise"]
        })

    return {
        "trip_id": trip_id,
        "transaction_count": len(result),
        "transactions": result
    }


# ==========================
# RECORD REPAYMENT
# ==========================

@trip_router.post("/trips/{trip_id}/repayments", status_code=201)
def create_repayment(
    trip_id: int,
    request: RepaymentRequest,
    db: Session = Depends(get_db)
):

    trip = db.query(Trip).filter(
        Trip.id == trip_id
    ).with_for_update().first()

    if trip is None:
        raise HTTPException(404, "Trip not found")

    if request.amount_paise <= 0:
        raise HTTPException(400, "Amount must be positive")

    if request.amount_paise > 9223372036854775807:
        raise HTTPException(400, "Repayment amount too large")

    if request.sender_id == request.receiver_id:
        raise HTTPException(400, "Cannot repay yourself")

    dashboard = get_dashboard(trip_id, db)

    balances = {
        person["id"]: person["net_paise"]
        for person in dashboard["balances"]
    }

    if request.sender_id not in balances:
        raise HTTPException(400, "Invalid sender")

    if request.receiver_id not in balances:
        raise HTTPException(400, "Invalid receiver")

    sender_balance = balances[request.sender_id]

    receiver_balance = balances[request.receiver_id]

    if sender_balance >= 0:
        raise HTTPException(
            400,
            "Sender has no outstanding debt"
        )

    if receiver_balance <= 0:
        raise HTTPException(
            400,
            "Receiver has no outstanding credit"
        )

    maximum_amount = min(
        -sender_balance,
        receiver_balance
    )

    if request.amount_paise > maximum_amount:
        raise HTTPException(
            400,
            "Repayment exceeds outstanding balance"
        )

    repayment = Repayment(
        trip_id=trip_id,
        sender_id=request.sender_id,
        receiver_id=request.receiver_id,
        amount_paise=request.amount_paise
    )

    db.add(repayment)
    db.commit()
    db.refresh(repayment)

    return {
        "id": repayment.id,
        "trip_id": trip_id,
        "sender_id": repayment.sender_id,
        "receiver_id": repayment.receiver_id,
        "amount_paise": repayment.amount_paise,
        "message": "Repayment recorded successfully"
    }


# ==========================
# REPAYMENT HISTORY
# ==========================

@trip_router.get("/trips/{trip_id}/repayments")
def get_repayments(
    trip_id: int,
    db: Session = Depends(get_db)
):

    trip = db.get(Trip, trip_id)

    if trip is None:
        raise HTTPException(404, "Trip not found")

    members = db.query(Participant).filter(
        Participant.trip_id == trip_id
    ).all()

    names = {
        person.id: person.name
        for person in members
    }

    repayments = db.query(Repayment).filter(
        Repayment.trip_id == trip_id
    ).order_by(Repayment.id).all()

    result = []

    for repayment in repayments:

        result.append({
            "id": repayment.id,
            "sender_id": repayment.sender_id,
            "sender_name": names[repayment.sender_id],
            "receiver_id": repayment.receiver_id,
            "receiver_name": names[repayment.receiver_id],
            "amount_paise": repayment.amount_paise
        })

    return result

app.include_router(trip_router)

