from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.storage import reset_storage


@pytest.fixture(autouse=True)
def clean_storage():
    reset_storage()


@pytest.fixture
def client():
    return TestClient(app)


def headers(user_id=10, role="user"):
    return {"X-User-Id": str(user_id), "X-User-Role": role}


def payload(title="Task", status="todo", priority=3):
    return {"title": title, "description": None, "status": status, "priority": priority}


def test_users_me_returns_current_user(client):
    response = client.get("/users/me", headers=headers(10, "admin"))

    assert response.status_code == 200
    assert response.json() == {"id": 10, "role": "admin"}


def test_missing_user_id_returns_401(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_regular_user_gets_403_for_admin_stats(client):
    response = client.get("/admin/stats", headers=headers(role="user"))

    assert response.status_code == 403


def test_admin_gets_stats_for_all_tasks(client):
    client.post("/tasks", json=payload("Todo 1", "todo"), headers=headers(10))
    client.post("/tasks", json=payload("Done 1", "done"), headers=headers(20))
    client.post("/tasks", json=payload("Progress 1", "in_progress"), headers=headers(20))

    response = client.get("/admin/stats", headers=headers(99, "admin"))

    assert response.status_code == 200
    assert response.json() == {
        "total_tasks": 3,
        "by_status": {"todo": 1, "in_progress": 1, "done": 1},
    }


def test_regular_user_cannot_delete_foreign_task(client):
    created = client.post("/tasks", json=payload("Foreign task"), headers=headers(20)).json()

    response = client.delete(f"/tasks/{created['id']}", headers=headers(10))

    assert response.status_code == 404


def test_admin_can_delete_foreign_task(client):
    created = client.post("/tasks", json=payload("Foreign task"), headers=headers(20)).json()

    response = client.delete(f"/admin/tasks/{created['id']}", headers=headers(10, "admin"))
    stats = client.get("/admin/stats", headers=headers(10, "admin"))

    assert response.status_code == 204
    assert stats.json()["total_tasks"] == 0


def test_swagger_routes_grouped_by_tags(client):
    schema = client.get("/openapi.json").json()
    tags_by_path = {
        (path, method): details["tags"]
        for path, methods in schema["paths"].items()
        for method, details in methods.items()
    }

    assert tags_by_path[("/tasks", "get")] == ["tasks"]
    assert tags_by_path[("/users/me", "get")] == ["users"]
    assert tags_by_path[("/admin/stats", "get")] == ["admin"]

