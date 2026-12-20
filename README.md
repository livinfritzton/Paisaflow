# PaisaFlow

**Split smart. Settle simple.**

PaisaFlow is a full-stack group expense management application
that simplifies shared expenses, tracks individual balances,
calculates itemized taxes, and optimizes debt settlements using
precise integer-paisa mathematics.

## Live Demo

https://paisaflow-6x5j.onrender.com/

## Features

- Trip and participant management
- Equal and subset expense splitting
- Itemized restaurant billing with individual GST rates
- Exact integer-paisa arithmetic
- Individual balance dashboards
- Minimum-transfer debt optimization for small groups
- Partial repayment tracking
- Persistent expense and repayment history
- Cross-device access using private workspace keys
- Responsive React interface

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, CSS, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL (Neon) |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Testing | Pytest |
| Deployment | Render |

## System Architecture

React Frontend → FastAPI REST API → SQLAlchemy → PostgreSQL

## Database Schema

| Table | Purpose |
|---|---|
| trips | Trip details and workspace ownership |
| participants | Members belonging to each trip |
| expenses | Expense description, amount and payer |
| expense_participants | Individual expense shares |
| expense_items | Itemized prices, GST and participant shares |
| repayments | Recorded repayments between participants |

## Mathematical Logic

### Equal and Subset Splitting

All monetary calculations use integer paise.

For an amount A and n selected participants:

- Base share = A // n
- Remainder = A % n

The first remainder participants receive one additional paisa.

This ensures that the sum of individual shares is exactly
equal to the original expense.

### Itemized GST

GST is calculated separately for each item:

GST = (price_paise × gst_rate + 50) // 100

The item's final price is split only among its selected consumers.

### Net Balance

Net balance = Amount paid - Actual share
              + Repayments sent - Repayments received

A positive balance represents credit.
A negative balance represents outstanding debt.

The sum of all net balances must equal zero.

### Debt Optimization

PaisaFlow combines two algorithms:

- Greedy matching of creditors and debtors.
- Bitmask dynamic programming to identify independent
  zero-sum groups and minimize transfers.

Exact optimization is used for up to 16 participants
with nonzero balances. Larger groups use the greedy approach
to avoid exponential computation.

## Validation and Edge Cases

- Duplicate or missing participants
- Invalid payer or consumer
- Negative and zero expense amounts
- Fractional rupee rounding
- Invalid GST rates
- Overpayment and self-repayment
- Unauthorized workspace access
- Already settled trips

## Local Development

Clone the repository:

```bash
git clone https://github.com/livinfritzton/Paisaflow.git
cd Paisaflow
```

### Backend

```bash
python -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
pip install -r backend/requirements.txt
```

Create a root `.env` file:

```env
DATABASE_URL=your_postgresql_connection_string
```

For a fresh database, initialize the tables:

```bash
python -c "from backend.database import Base, engine; import backend.models; Base.metadata.create_all(bind=engine)"
```

Start the API:

```bash
uvicorn backend.main:app --reload
```

API documentation: http://localhost:8000/docs

### Frontend

Open another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173

## Testing

```bash
python -m pytest backend/tests -v
```

35 automated backend tests cover splitting,
validation, itemized billing, balances, settlements,
and repayment tracking.

## Workspace Access

Workspace keys allow users to retrieve saved trips across
different browsers and devices. Only hashed workspace
identifiers are stored on the server.

Workspace keys must be kept private because possession
of a key grants access to that workspace.

Repayments are ledger records, not actual bank transfers.

## Author

Livin Fritzton S.
## Deployment Notes

PaisaFlow is hosted on Render's free tier, with PostgreSQL
hosted on Neon.

After inactivity, the backend may take some time to start.
If the frontend displays "Failed to fetch":

1. Open https://paisaflow-api-hkff.onrender.com/
2. Wait for the API welcome response.
3. Refresh the PaisaFlow website.

Saved trips and expenses remain persistent in PostgreSQL.

New visitors can create their own trips without registration.
Existing users can access their saved trips across devices
using their private workspace key.

