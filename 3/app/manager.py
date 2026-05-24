from fastapi import WebSocket


class RoomManager:
    def __init__(self):
        self.rooms: dict[str, list[tuple[str, WebSocket]]] = {}

    async def connect(self, room_id: str, username: str, websocket: WebSocket):
        await websocket.accept()
        self.rooms.setdefault(room_id, []).append((username, websocket))
        await self.broadcast(room_id, {"type": "join", "room_id": room_id, "username": username})

    def disconnect(self, room_id: str, username: str, websocket: WebSocket):
        connections = self.rooms.get(room_id, [])
        self.rooms[room_id] = [
            (stored_username, stored_socket)
            for stored_username, stored_socket in connections
            if not (stored_username == username and stored_socket is websocket)
        ]
        if not self.rooms[room_id]:
            del self.rooms[room_id]

    async def broadcast(self, room_id: str, payload: dict):
        for _, websocket in list(self.rooms.get(room_id, [])):
            await websocket.send_json(payload)

    def get_users(self, room_id: str) -> list[str]:
        return [username for username, _ in self.rooms.get(room_id, [])]

    def reset(self):
        self.rooms.clear()


manager = RoomManager()

