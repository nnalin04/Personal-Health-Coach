"""Runs a routed AI task in the background and persists the outcome to omni_chat_tasks."""
import json
import logging

from app.utils.db import get_db_conn

logger = logging.getLogger(__name__)


def _update_task(task_id: str, status: str, result: dict | None, error: str | None = None):
    """Persist task result to omni_chat_tasks."""
    try:
        conn = get_db_conn(default_host="db")
    except Exception as e:
        logger.warning("DB unavailable for task result write: %s", e)
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """UPDATE omni_chat_tasks
                       SET status = %s,
                           result_json = %s,
                           error_message = %s,
                           completed_at = NOW()
                       WHERE id = %s::uuid""",
                    (status, json.dumps(result) if result else None, error, task_id),
                )
    except Exception as e:
        logger.error("Failed to update task %s in DB: %s", task_id, e)
    finally:
        conn.close()


def run_task(payload: dict) -> None:
    """Blocking; scheduled via FastAPI BackgroundTasks (sync callables run in the threadpool)."""
    from app.routers.smart_router import route_task

    task_id = payload["taskId"]
    try:
        result = route_task(
            task_type=payload["taskType"],
            task_id=task_id,
            user_id=str(payload["userId"]),
            payload=payload,
            user_context=payload.get("userContext") or {},
        )
        status = result.get("status", "COMPLETED")
        _update_task(task_id, status, result, error=result.get("message") if status == "FAILED" else None)
    except Exception as e:
        logger.error("Task %s failed: %s", task_id, e, exc_info=True)
        _update_task(task_id, "FAILED", None, error=str(e))
