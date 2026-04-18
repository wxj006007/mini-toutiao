from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class NewsInsightTaskCreateRequest(BaseModel):
    news_id: int = Field(..., alias="newsId")

    model_config = ConfigDict(populate_by_name=True)


class NewsInsightResult(BaseModel):
    summary: Optional[str] = None
    keywords: list[str] = Field(default_factory=list)


class TaskStatusResponse(BaseModel):
    task_id: str = Field(alias="taskId")
    type: str
    status: str
    progress: int
    message: str
    news_id: int = Field(alias="newsId")
    result: Optional[NewsInsightResult | dict] = None
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class TaskCreateResponse(BaseModel):
    task_id: str = Field(alias="taskId")
    status: str
    ws_path: str = Field(alias="wsPath")

    model_config = ConfigDict(populate_by_name=True)
