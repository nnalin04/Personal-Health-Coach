from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_analyze_health_offline():
    # Mocking a request that should trigger fallback or simple advice if key is missing
    payload = {
        "summary": {
            "risk_flags": ["Protein deficit"],
            "nutrition_summary": {"last_7_days": {"avg_calories": 2000}},
            "training_summary": {"workout_frequency": {"last_30_days": 1}},
        }
    }
    response = client.post("/analyze-health", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "dietSuggestions" in data
    assert "trainingSuggestions" in data


def _task(**kw):
    return {"taskType": "TEXT", "taskId": "t1", "userId": 1, "message": "hi", "userContext": {}, **kw}


def test_post_tasks_accepts_food_and_text():
    with patch("app.routers.smart_router.route_task", return_value={"status": "COMPLETED"}) as rt, \
         patch("app.services.task_runner._update_task") as upd:
        r = client.post("/tasks", json=_task())
        assert (r.status_code, r.json()) == (202, {"accepted": True})
        r = client.post("/tasks", json=_task(taskType="FOOD", imageUrl="data:image/jpeg;base64,AAAA", chatId="c"))
        assert r.status_code == 202
    assert rt.call_count == 2 and upd.call_count == 2


def test_post_tasks_unknown_type_422():
    assert client.post("/tasks", json=_task(taskType="REPORT")).status_code == 422
