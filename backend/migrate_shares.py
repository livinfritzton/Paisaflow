from sqlalchemy import text
from backend.database import engine
from backend.expense_math import equal_split


def migrate():

    with engine.begin() as conn:

        conn.execute(text("""
            ALTER TABLE expense_participants
            ADD COLUMN IF NOT EXISTS share_paise BIGINT
        """))

        expenses = conn.execute(text("""
            SELECT id, amount_paise
            FROM expenses
            WHERE EXISTS (
                SELECT 1
                FROM expense_participants ep
                WHERE ep.expense_id = expenses.id
                AND ep.share_paise IS NULL
            )
        """)).all()

        for expense_id, amount in expenses:

            participants = conn.execute(text("""
                SELECT participant_id
                FROM expense_participants
                WHERE expense_id = :expense_id
                ORDER BY participant_id
            """), {
                "expense_id": expense_id
            }).scalars().all()

            shares = equal_split(amount, participants)

            for person_id, share in shares.items():

                conn.execute(text("""
                    UPDATE expense_participants
                    SET share_paise = :share
                    WHERE expense_id = :expense_id
                    AND participant_id = :person_id
                    AND share_paise IS NULL
                """), {
                    "share": share,
                    "expense_id": expense_id,
                    "person_id": person_id
                })

    print("Migration completed successfully")


if __name__ == "__main__":
    migrate()