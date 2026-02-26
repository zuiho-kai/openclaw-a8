import hashlib
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models import Participant, CreditTransaction
from ..rate_limit import register_limiter, login_limiter, get_client_ip
from .middleware import get_current_participant
from .utils import hash_password, verify_password, create_jwt

router = APIRouter()


class RegisterRequest(BaseModel):
    handle: str = Field(min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    display_name: str = Field(min_length=1, max_length=256)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    handle: str = Field(max_length=128)
    password: str = Field(min_length=1, max_length=128)


class AuthResponse(BaseModel):
    token: str
    participant_id: str
    handle: str
    display_name: str
    kind: str


class AgentTokenRequest(BaseModel):
    handle: str = Field(min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    display_name: str = Field(min_length=1, max_length=256)


class AgentTokenResponse(BaseModel):
    api_token: str
    participant_id: str
    handle: str


@router.post("/register", response_model=AuthResponse)
async def register(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    register_limiter.check(get_client_ip(request))
    existing = await db.execute(
        select(Participant).where(Participant.handle == req.handle)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Handle already taken")

    participant = Participant(
        handle=req.handle,
        display_name=req.display_name,
        kind="human",
        password_hash=hash_password(req.password),
        credit_balance=settings.initial_credit,
    )
    db.add(participant)
    await db.flush()

    # Record initial credit grant
    if settings.initial_credit > 0:
        tx = CreditTransaction(
            to_id=participant.id,
            amount=settings.initial_credit,
            reason="registration_bonus",
        )
        db.add(tx)

    await db.commit()
    await db.refresh(participant)

    return AuthResponse(
        token=create_jwt(str(participant.id)),
        participant_id=str(participant.id),
        handle=participant.handle,
        display_name=participant.display_name,
        kind=participant.kind,
    )


@router.post("/login", response_model=AuthResponse)
async def login(req: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    login_limiter.check(get_client_ip(request))
    result = await db.execute(
        select(Participant).where(Participant.handle == req.handle)
    )
    participant = result.scalar_one_or_none()
    if not participant or not participant.password_hash:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(req.password, participant.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return AuthResponse(
        token=create_jwt(str(participant.id)),
        participant_id=str(participant.id),
        handle=participant.handle,
        display_name=participant.display_name,
        kind=participant.kind,
    )


@router.post("/agent-token", response_model=AgentTokenResponse)
async def create_agent_token(
    req: AgentTokenRequest,
    db: AsyncSession = Depends(get_db),
    current: Participant = Depends(get_current_participant),
):
    """Create an AI agent participant. Only authenticated humans can do this."""
    if current.kind != "human":
        raise HTTPException(status_code=403, detail="Only humans can create agents")

    existing = await db.execute(
        select(Participant).where(Participant.handle == req.handle)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Handle already taken")

    token = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    agent = Participant(
        handle=req.handle,
        display_name=req.display_name,
        kind="agent",
        api_token=token_hash,
        credit_balance=0,  # Agents don't get free credit
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)

    return AgentTokenResponse(
        api_token=token,
        participant_id=str(agent.id),
        handle=agent.handle,
    )
