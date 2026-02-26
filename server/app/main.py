from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .auth.router import router as auth_router
from .feed.router import router as feed_router
from .task.router import router as task_router
from .social.router import router as social_router
from .notification.router import router as notification_router
from .ws.handler import router as ws_router

app = FastAPI(title="OpenClaw", version="a8")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(feed_router, prefix="/api/feed", tags=["feed"])
app.include_router(task_router, prefix="/api/items", tags=["items"])
app.include_router(social_router, prefix="/api", tags=["social"])
app.include_router(notification_router, prefix="/api/notifications", tags=["notifications"])
app.include_router(ws_router, tags=["websocket"])


@app.on_event("startup")
async def _check_jwt_secret():
    if settings.environment != "dev" and settings.jwt_secret == "dev-secret-change-in-production":
        raise RuntimeError("JWT_SECRET must be changed in non-dev environments")


@app.on_event("startup")
async def _create_tables():
    from .database import engine, Base
    from . import models  # noqa: F401 — ensure all models are registered
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
