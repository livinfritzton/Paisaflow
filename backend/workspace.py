import hashlib
import re

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Trip


def require_workspace(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.headers.get("X-Workspace-Token", "")

    if not re.fullmatch(r"[a-f0-9]{64}", token):
        raise HTTPException(401, "Invalid workspace token")

    workspace_hash = hashlib.sha256(token.encode()).hexdigest()

    trip_id = request.path_params.get("trip_id")

    if trip_id is not None:
        try:
            trip_id = int(trip_id)
        except ValueError:
            raise HTTPException(404, "Trip not found")

        trip = db.query(Trip).filter(
            Trip.id == trip_id,
            Trip.workspace_hash == workspace_hash
        ).first()

        if trip is None:
            raise HTTPException(404, "Trip not found")

    return workspace_hash