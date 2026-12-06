"""
SCENARIO: Omni-chat async task round-trip (phase-1)
  TEXT upload -> 202 + taskId -> AI engine runs in background -> poll GET /v1/chat/tasks/{id}
  REPORT upload -> 400 (medical reports are phase 2)
"""
import time
import uuid
import pytest
import requests

# FAILED is acceptable only when the cause is a missing/invalid LLM key.
KEY_ERRORS = ("api key", "api_key", "apikey", "unauthorized", "401", "403",
              "invalid", "permission", "authentication", "not set", "missing")


@pytest.mark.integration
def test_chat_text_task_roundtrip(api_url, integration_user):
    h = integration_user["headers"]
    r = requests.post(
        f"{api_url}/v1/chat/upload", headers=h, timeout=15,
        data={"type": "TEXT", "chatId": str(uuid.uuid4()),
              "message": "Give me one short healthy breakfast idea."},
    )
    assert r.status_code in (200, 202), f"TEXT upload failed: {r.status_code} {r.text}"
    body = r.json()
    task_id = body["taskId"]
    if r.status_code == 200:  # profile-update shortcut completes synchronously
        assert body["status"] == "COMPLETED"
        return
    assert body["status"] == "PROCESSING"

    deadline, task = time.time() + 60, {}  # shortcut: 429 sleeps may overshoot by ~13s
    while time.time() < deadline:
        g = requests.get(f"{api_url}/v1/chat/tasks/{task_id}", headers=h, timeout=10)
        if g.status_code == 429:  # app bug: polling shares the 5/min AI bucket; wait for refill
            time.sleep(13)
            continue
        assert g.status_code == 200, f"poll failed: {g.status_code} {g.text}"
        task = g.json()
        if task["status"] in ("COMPLETED", "FAILED", "PARTIAL"):
            break
        time.sleep(2)

    assert task["status"] in ("COMPLETED", "FAILED", "PARTIAL"), f"task stuck: {task}"
    if task["status"] == "FAILED":
        err = (task.get("error") or "").lower()
        assert any(k in err for k in KEY_ERRORS), f"FAILED for a non-key reason: {task}"
        pytest.xfail(f"AI task FAILED due to LLM key issue: {task.get('error')}")
    assert task.get("result"), f"COMPLETED task has empty result: {task}"


@pytest.mark.integration
def test_chat_report_upload_rejected(api_url, integration_user):
    r = requests.post(
        f"{api_url}/v1/chat/upload", headers=integration_user["headers"], timeout=15,
        data={"type": "REPORT", "chatId": str(uuid.uuid4()), "message": "labs"},
        files={"file": ("r.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
    )
    assert r.status_code == 400, f"REPORT must be rejected: {r.status_code} {r.text}"
