from sqlalchemy import text
from backend.database import engine

with engine.begin() as connection:
    connection.execute(text("""
        ALTER TABLE trips
        ADD COLUMN IF NOT EXISTS workspace_hash VARCHAR(64)
    """))

    connection.execute(text("""
        CREATE INDEX IF NOT EXISTS ix_trips_workspace_hash
        ON trips (workspace_hash)
    """))

print("Workspace migration successful")
