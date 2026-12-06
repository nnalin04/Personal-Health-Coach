from fastapi import APIRouter, BackgroundTasks

from app.schemas.task import TaskRequest
from app.services.task_runner import run_task

router = APIRouter()


@router.post("/tasks", status_code=202)
def submit_task(task: TaskRequest, background: BackgroundTasks) -> dict:
    """Internal endpoint called by the orchestrator; result is written to omni_chat_tasks."""
    background.add_task(run_task, task.model_dump())
    return {"accepted": True}
