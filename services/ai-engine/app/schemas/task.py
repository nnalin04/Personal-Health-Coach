from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TaskRequest(BaseModel):
    """Payload for POST /tasks. Extra fields (chatId, imageUrl, message, ...) are passed through to route_task."""
    model_config = ConfigDict(extra="allow")

    taskType: Literal["FOOD", "TEXT"]
    taskId: str
    userId: str | int
    userContext: dict[str, Any] = Field(default_factory=dict)
