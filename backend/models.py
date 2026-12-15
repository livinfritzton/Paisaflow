from sqlalchemy import (
    Column, Integer, BigInteger, String,
    ForeignKey, UniqueConstraint, CheckConstraint
)

from backend.database import Base


class Trip(Base):
    __tablename__ = "trips"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)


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