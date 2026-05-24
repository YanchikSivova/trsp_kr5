from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.manager import manager


@pytest.fixture(autouse=True)
def clean_rooms():
    manager.reset()


@pytest.fixture
def client():
    return TestClient(app)


def skip_join_event(websocket):
    event = websocket.receive_json()
    assert event["type"] == "join"


def test_connect_to_room_with_username(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        event = websocket.receive_json()

    assert event == {"type": "join", "room_id": "python", "username": "alice"}


def test_send_message_and_receive_response(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        skip_join_event(websocket)
        websocket.send_json({"type": "message", "text": "Всем привет"})

        assert websocket.receive_json() == {
            "type": "message",
            "room_id": "python",
            "username": "alice",
            "text": "Всем привет",
        }


def test_two_clients_in_same_room_receive_same_message(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as alice:
        skip_join_event(alice)
        with client.websocket_connect("/ws/rooms/python?username=bob") as bob:
            bob_join = alice.receive_json()
            assert bob_join["username"] == "bob"
            skip_join_event(bob)

            alice.send_json({"type": "message", "text": "hello"})

            expected = {"type": "message", "room_id": "python", "username": "alice", "text": "hello"}
            assert alice.receive_json() == expected
            assert bob.receive_json() == expected


def test_users_from_different_rooms_do_not_receive_foreign_messages(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as alice:
        skip_join_event(alice)
        with client.websocket_connect("/ws/rooms/js?username=bob") as bob:
            skip_join_event(bob)
            alice.send_json({"type": "message", "text": "python only"})
            bob.send_json({"type": "message", "text": "js only"})

            assert alice.receive_json()["room_id"] == "python"
            assert bob.receive_json()["room_id"] == "js"


def test_long_message_returns_error(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        skip_join_event(websocket)
        websocket.send_json({"type": "message", "text": "x" * 301})

        assert websocket.receive_json() == {"type": "error", "detail": "Message is too long"}


def test_disconnected_user_is_not_in_room_users(client):
    with client.websocket_connect("/ws/rooms/python?username=alice") as websocket:
        skip_join_event(websocket)
        assert client.get("/rooms/python/users").json()["users"] == ["alice"]

    assert client.get("/rooms/python/users").json()["users"] == []
