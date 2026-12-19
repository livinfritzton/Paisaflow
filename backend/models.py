from sqlalchemy import JSON
from sqlalchemy import (
    Column, Integer, BigInteger, String,
    ForeignKey, UniqueConstraint, CheckConstraint
)

from backend.database import Base


class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    workspace_hash = Column(String(64), nullable=True, index=True)


class Participant(Base):
    __tablename__ = "participants"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)

    trip_id = Column(
        Integer,
        ForeignKey("trips.id"),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("trip_id", "name"),
    )


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True)
    description = Column(String(200), nullable=False)
    amount_paise = Column(BigInteger, nullable=False)

    trip_id = Column(
        Integer,
        ForeignKey("trips.id"),
        nullable=False
    )

    payer_id = Column(
        Integer,
        ForeignKey("participants.id"),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint("amount_paise > 0"),
    )


class ExpenseParticipant(Base):
    __tablename__ = "expense_participants"

    expense_id = Column(
        Integer,
        ForeignKey("expenses.id"),
        primary_key=True
    )

    participant_id = Column(
        Integer,
        ForeignKey("participants.id"),
        primary_key=True
    )

    share_paise = Column(BigInteger, nullable=True)
class ExpenseItem(Base):
    __tablename__ = "expense_items"

    id = Column(Integer, primary_key=True)

    expense_id = Column(
        Integer,
        ForeignKey("expenses.id"),
        nullable=False
    )

    name = Column(String(200), nullable=False)
    price_paise = Column(BigInteger, nullable=False)
    gst_rate = Column(Integer, nullable=False)
    gst_paise = Column(BigInteger, nullable=False)
    total_paise = Column(BigInteger, nullable=False)
    shares = Column(JSON, nullable=False)
class Repayment(Base):
    __tablename__ = "repayments"

    id = Column(Integer, primary_key=True)

    trip_id = Column(
        Integer,
        ForeignKey("trips.id"),
        nullable=False
    )

    sender_id = Column(
        Integer,
        ForeignKey("participants.id"),
        nullable=False
    )

    receiver_id = Column(
        Integer,
        ForeignKey("participants.id"),
        nullable=False
    )

    amount_paise = Column(
        BigInteger,
        nullable=False
    )

    __table_args__ = (
        CheckConstraint("amount_paise > 0"),
        CheckConstraint("sender_id != receiver_id"),
    )