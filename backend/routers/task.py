from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import AsyncSessionLocal, get_db
from crud import news, users
from models.users import User
from schemas.task import NewsInsightTaskCreateRequest, TaskCreateResponse, TaskStatusResponse
from utils.auth import get_current_user
from utils.jwt_token import decode_access_token
from utils.response import success_response
from utils.task_push import (
    build_task_payload,
    create_news_insight_task,
    get_task,
    run_news_insight_task,
    task_channel,
    ws_manager,
)

router = APIRouter(prefix="/api/task", tags=["task"])


@router.post("/news-insight")
async def create_news_insight(
    data: NewsInsightTaskCreateRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    news_item = await news.get_news_detail(db, data.news_id)
    if not news_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="新闻不存在")

    task = create_news_insight_task(user_id=user.id, news_id=news_item.id, news_title=news_item.title)
    background_tasks.add_task(run_news_insight_task, task["task_id"])

    response_data = TaskCreateResponse(
        taskId=task["task_id"],
        status=task["status"],
        wsPath=f"/api/task/ws/{task['task_id']}",
    )
    return success_response(message="任务创建成功", data=response_data)


@router.get("/{task_id}")
async def get_task_status(task_id: str, user: User = Depends(get_current_user)):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")

    if task["user_id"] != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权访问该任务")

    response_data = TaskStatusResponse.model_validate(build_task_payload(task))
    return success_response(message="获取任务状态成功", data=response_data)


@router.websocket("/ws/{task_id}")
async def subscribe_task_progress(websocket: WebSocket, task_id: str, token: str = Query(...)):
    try:
        payload = decode_access_token(token)
    except HTTPException:
        await websocket.close(code=1008, reason="令牌无效")
        return

    async with AsyncSessionLocal() as db:
        user = await users.get_user_by_jwt_payload(db, payload)

    if not user:
        await websocket.close(code=1008, reason="用户认证失败")
        return

    task = get_task(task_id)
    if not task:
        await websocket.close(code=1008, reason="任务不存在")
        return

    if task["user_id"] != user.id:
        await websocket.close(code=1008, reason="无权订阅该任务")
        return

    channel = task_channel(user.id, task_id)
    await ws_manager.connect(channel, websocket)

    try:
        await websocket.send_json(build_task_payload(task))
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)
    except Exception:
        ws_manager.disconnect(channel, websocket)
        await websocket.close(code=1011, reason="连接异常")
