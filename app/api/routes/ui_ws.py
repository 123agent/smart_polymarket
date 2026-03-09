from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.main_deps import get_ui_hub

router = APIRouter()


@router.websocket('/ws')
async def ui_ws(websocket: WebSocket):
    hub = get_ui_hub()
    await hub.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.disconnect(websocket)
