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


def headers(user_id=10):
    return {"X-User-Id": str(user_id)}


def task_payload(**overrides):
    data = {
        "title": "Подготовить тесты",
        "description": "Написать интеграционные тесты",
        "status": "todo",
        "priority": 4,
    }
    data.update(overrides)
    return data


def test_create_task_success(client):
    response = client.post("/tasks", json=task_payload(), headers=headers())

    assert response.status_code == 201
    assert response.json()["id"] == 1
    assert response.json()["owner_id"] == 10


def test_create_task_short_title_returns_422(client):
    response = client.post("/tasks", json=task_payload(title="ab"), headers=headers())

    assert response.status_code == 422


def test_missing_user_header_returns_401(client):
    response = client.get("/tasks")

    assert response.status_code == 401


def test_user_sees_only_own_tasks(client):
    client.post("/tasks", json=task_payload(title="User 10 task"), headers=headers(10))
    client.post("/tasks", json=task_payload(title="User 20 task"), headers=headers(20))

    response = client.get("/tasks", headers=headers(10))

    assert response.status_code == 200
    assert [task["owner_id"] for task in response.json()] == [10]


def test_filter_tasks_by_status_and_min_priority(client):
    client.post("/tasks", json=task_payload(title="Low todo", status="todo", priority=2), headers=headers())
    client.post("/tasks", json=task_payload(title="High todo", status="todo", priority=5), headers=headers())
    client.post("/tasks", json=task_payload(title="Done task", status="done", priority=5), headers=headers())

    response = client.get("/tasks?status=todo&min_priority=4", headers=headers())

    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["High todo"]


def test_invalid_filter_returns_400(client):
    response = client.get("/tasks?status=blocked", headers=headers())

    assert response.status_code == 400


def test_update_task_status_success(client):
    created = client.post("/tasks", json=task_payload(), headers=headers()).json()

    response = client.patch(f"/tasks/{created['id']}/status", json={"status": "done"}, headers=headers())

    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_foreign_or_missing_task_returns_404(client):
    created = client.post("/tasks", json=task_payload(), headers=headers(20)).json()

    foreign = client.get(f"/tasks/{created['id']}", headers=headers(10))
    missing = client.get("/tasks/999", headers=headers(10))

    assert foreign.status_code == 404
    assert missing.status_code == 404


def test_delete_task_success(client):
    created = client.post("/tasks", json=task_payload(), headers=headers()).json()

    response = client.delete(f"/tasks/{created['id']}", headers=headers())
    after_delete = client.get(f"/tasks/{created['id']}", headers=headers())

    assert response.status_code == 204
    assert after_delete.status_code == 404


def test_health(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "docker")

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "env": "docker"}
