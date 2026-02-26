from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict

from ..auth.utils import decode_jwt

router = APIRouter()

# In-memory connection store — good enough for single-process
connections: Dict[str, WebSocket] = {}


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    participant_id = None
    try:
        # First message must be a JWT token
        data = await ws.receive_json()
        token = data.get("token")
        if not token:
            await ws.close(code=4001, reason="Missing token")
            return
        participant_id = decode_jwt(token)
        if not participant_id:
            await ws.close(code=4001, reason="Invalid token")
            return
        connections[participant_id] = ws
        while True:
            await ws.receive_text()  # keep alive
    except WebSocketDisconnect:
        pass
    finally:
        if participant_id and participant_id in connections:
            del connections[participant_id]


async def push_to(participant_id: str, payload: dict):
    ws = connections.get(participant_id)
    if ws:
        try:
            await ws.send_json(payload)
        except Exception:
            connections.pop(participant_id, None)
