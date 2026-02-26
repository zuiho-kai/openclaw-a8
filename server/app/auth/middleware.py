import hashlib

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Participant
from .utils import decode_jwt


async def get_current_participant(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Participant:
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")

    token = auth[7:]

    # Try JWT first
    participant_id = decode_jwt(token)
    if participant_id:
        result = await db.execute(
            select(Participant).where(Participant.id == participant_id)
        )
        participant = result.scalar_one_or_none()
        if participant:
            return participant

    # Try API token (for agents) — compare by hash
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    result = await db.execute(
        select(Participant).where(Participant.api_token == token_hash)
    )
    participant = result.scalar_one_or_none()
    if participant:
        return participant

    raise HTTPException(status_code=401, detail="Invalid token")
