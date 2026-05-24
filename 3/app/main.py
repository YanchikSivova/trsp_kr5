from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status

from app.manager import manager

app = FastAPI(title="Rooms WebSocket API")


@app.websocket("/ws/rooms/{room_id}")
async def room_socket(websocket: WebSocket, room_id: str, username: str | None = None):
    if username is None or not username.strip():
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    username = username.strip()
    await manager.connect(room_id, username, websocket)
    try:
        while True:
            payload = await websocket.receive_json()
            if payload.get("type") == "message":
                text = str(payload.get("text", ""))
                if len(text) > 300:
                    await websocket.send_json({"type": "error", "detail": "Message is too long"})
                    continue
                await manager.broadcast(
                    room_id,
                    {
                        "type": "message",
                        "room_id": room_id,
                        "username": username,
                        "text": text,
                    },
                )
    except WebSocketDisconnect:
        manager.disconnect(room_id, username, websocket)


@app.get("/rooms/{room_id}/users", tags=["rooms"])
def room_users(room_id: str):
    return {"room_id": room_id, "users": manager.get_users(room_id)}

