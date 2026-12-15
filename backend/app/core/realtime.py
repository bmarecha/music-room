import asyncio

from fastapi import WebSocket


class Rooms:
    def __init__(self, message_type: str) -> None:
        self._message_type = message_type
        self._rooms: dict[int, set[WebSocket]] = {}

    def join(self, playlist_id: int, socket: WebSocket) -> None:
        self._rooms.setdefault(playlist_id, set()).add(socket)

    def leave(self, playlist_id: int, socket: WebSocket) -> None:
        room = self._rooms.get(playlist_id, set())
        room.discard(socket)
        if not room:
            self._rooms.pop(playlist_id, None)

    async def notify(self, playlist_id: int) -> None:
        sockets = list(self._rooms.get(playlist_id, ()))
        await asyncio.gather(*(self._send(playlist_id, socket) for socket in sockets))

    async def _send(self, room_id: int, socket: WebSocket) -> None:
        try:
            await asyncio.wait_for(socket.send_json({"type": self._message_type}), timeout=2)
        except Exception:
            self.leave(room_id, socket)

playlist_rooms = Rooms("playlist_changed")
event_rooms = Rooms("event_changed")