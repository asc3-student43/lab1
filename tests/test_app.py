import sys
import os
import pytest

# Ensure project root is in sys.path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, store


@pytest.fixture
def client():
    store.reset()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_list_tasks_empty(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_task_returns_201_with_task(client):
    response = client.post("/tasks", json={"title": "Write docs"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "Write docs"
    assert body["status"] == "pending"
    assert "id" in body


def test_create_task_with_invalid_title_returns_400(client):
    response = client.post("/tasks", json={})
    assert response.status_code == 400
    assert response.get_json() == {"error": "title is required"}

    response = client.post("/tasks", json={"title": ""})
    assert response.status_code == 400
    assert response.get_json() == {"error": "title must be a non-empty string"}

    response = client.post("/tasks", json={"title": "   "})
    assert response.status_code == 400
    assert response.get_json() == {"error": "title must be a non-empty string"}

    response = client.post("/tasks", json={"title": 42})
    assert response.status_code == 400
    assert response.get_json() == {"error": "title must be a non-empty string"}


def test_create_task_with_invalid_status_returns_422(client):
    response = client.post("/tasks", json={"title": "Ship", "status": "blocked"})
    assert response.status_code == 422
    assert response.get_json() == {
        "error": "invalid status",
        "valid_statuses": ["pending", "in_progress", "done"],
    }


def test_create_task_with_explicit_valid_status(client):
    response = client.post("/tasks", json={"title": "Ship", "status": "in_progress"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["title"] == "Ship"
    assert body["status"] == "in_progress"


def test_get_task_returns_200_for_existing_task(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()
    response = client.get(f"/tasks/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == created


def test_get_task_returns_404_for_missing_task(client):
    response = client.get("/tasks/999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "task not found"}


def test_update_task_title_only(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()

    response = client.put(f"/tasks/{created['id']}", json={"title": "Review docs"})
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == created["id"]
    assert body["title"] == "Review docs"
    assert body["status"] == "pending"


def test_update_task_status_only(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()

    response = client.put(f"/tasks/{created['id']}", json={"status": "done"})
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == created["id"]
    assert body["title"] == "Write docs"
    assert body["status"] == "done"


def test_update_task_title_and_status(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()

    response = client.put(
        f"/tasks/{created['id']}",
        json={"title": "Review docs", "status": "in_progress"},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == created["id"]
    assert body["title"] == "Review docs"
    assert body["status"] == "in_progress"


def test_update_task_returns_404_for_missing_task(client):
    response = client.put("/tasks/999", json={"title": "Nope"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "task not found"}


def test_update_task_returns_400_for_invalid_payload(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()

    response = client.put(f"/tasks/{created['id']}", json={})
    assert response.status_code == 400
    assert response.get_json() == {
        "error": "at least one of title or status must be provided"
    }

    response = client.put(f"/tasks/{created['id']}", json={"title": ""})
    assert response.status_code == 400
    assert response.get_json() == {"error": "title must be a non-empty string"}

    response = client.put(f"/tasks/{created['id']}", json={"status": "blocked"})
    assert response.status_code == 422
    assert response.get_json() == {
        "error": "invalid status",
        "valid_statuses": ["pending", "in_progress", "done"],
    }


def test_delete_task_returns_204_and_removes_task(client):
    created = client.post("/tasks", json={"title": "Write docs"}).get_json()

    response = client.delete(f"/tasks/{created['id']}")
    assert response.status_code == 204
    assert response.data == b""

    get_response = client.get(f"/tasks/{created['id']}")
    assert get_response.status_code == 404
    assert get_response.get_json() == {"error": "task not found"}


def test_delete_task_returns_404_for_missing_task(client):
    response = client.delete("/tasks/999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "task not found"}


def test_list_tasks_filters_by_status(client):
    client.post("/tasks", json={"title": "A", "status": "pending"})
    client.post("/tasks", json={"title": "B", "status": "done"})
    client.post("/tasks", json={"title": "C", "status": "in_progress"})
    client.post("/tasks", json={"title": "D", "status": "done"})

    response = client.get("/tasks?status=done")
    assert response.status_code == 200
    body = response.get_json()
    assert len(body) == 2
    assert all(task["status"] == "done" for task in body)


def test_list_tasks_with_unknown_status_returns_empty_list(client):
    client.post("/tasks", json={"title": "A", "status": "pending"})
    response = client.get("/tasks?status=blocked")
    assert response.status_code == 200
    assert response.get_json() == []


def test_list_tasks_without_filter_returns_all_tasks(client):
    client.post("/tasks", json={"title": "A", "status": "pending"})
    client.post("/tasks", json={"title": "B", "status": "done"})

    response = client.get("/tasks")
    assert response.status_code == 200
    assert len(response.get_json()) == 2
