from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from backend.expense_math import equal_split, calculate_balances

app = FastAPI(title="PaisaFlow API")


# Request models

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


# Home endpoint

@app.get("/")
def home():
    return {"message": "Welcome to PaisaFlow"}


# Expense splitting endpoint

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


# Net balance calculation endpoint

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