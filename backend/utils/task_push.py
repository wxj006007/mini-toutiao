import asyncio
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import WebSocket


def _now_iso() -> str:
    return datetime.now().isoformat()


def task_channel(user_id: int, task_id: str) -> str:
    return f"task:{user_id}:{task_id}"


class TaskWebSocketManager:
    def __init__(self):
        self.connections: dict[str, set[WebSocket]] = {}

    async def connect(self, channel: str, websocket: WebSocket):
        await websocket.accept()
        self.connections.setdefault(channel, set()).add(websocket)

    def disconnect(self, channel: str, websocket: WebSocket):
        if channel not in self.connections:
            return

        self.connections[channel].discard(websocket)
        if not self.connections[channel]:
            self.connections.pop(channel, None)

    async def broadcast(self, channel: str, payload: dict[str, Any]):
        sockets = list(self.connections.get(channel, set()))
        if not sockets:
            return

        stale: list[WebSocket] = []
        for socket in sockets:
            try:
                await socket.send_json(payload)
            except Exception:
                stale.append(socket)

        for socket in stale:
            self.disconnect(channel, socket)


TASK_STORE: dict[str, dict[str, Any]] = {}
ws_manager = TaskWebSocketManager()


def create_news_insight_task(user_id: int, news_id: int, news_title: str) -> dict[str, Any]:
    task_id = str(uuid.uuid4())
    task = {
        "task_id": task_id,
        "user_id": user_id,
        "type": "news_insight",
        "status": "pending",
        "progress": 0,
        "message": "任务已创建，等待执行",
        "news_id": news_id,
        "news_title": news_title,
        "result": None,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    }
    TASK_STORE[task_id] = task
    return task


def get_task(task_id: str) -> Optional[dict[str, Any]]:
    return TASK_STORE.get(task_id)


def build_task_payload(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "taskId": task["task_id"],
        "type": task["type"],
        "status": task["status"],
        "progress": task["progress"],
        "message": task["message"],
        "newsId": task["news_id"],
        "result": task["result"],
        "createdAt": task["created_at"],
        "updatedAt": task["updated_at"],
    }


async def _update_task(
    task: dict[str, Any],
    *,
    status: Optional[str] = None,
    progress: Optional[int] = None,
    message: Optional[str] = None,
    result: Optional[dict[str, Any]] = None,
):
    if status is not None:
        task["status"] = status
    if progress is not None:
        task["progress"] = progress
    if message is not None:
        task["message"] = message
    if result is not None:
        task["result"] = result

    task["updated_at"] = _now_iso()

    channel = task_channel(task["user_id"], task["task_id"])
    await ws_manager.broadcast(channel, build_task_payload(task))


def _generate_summary(title: str) -> str:
    title = title.strip() or "该新闻"
    return f"{title}：本文围绕核心事件展开，建议优先关注背景、关键数据与后续影响。"


def _generate_keywords(title: str) -> list[str]:
    raw = title.replace("，", " ").replace("。", " ").replace("、", " ").replace("-", " ")
    words = [w.strip() for w in raw.split(" ") if len(w.strip()) >= 2]
    unique: list[str] = []
    for word in words:
        if word not in unique:
            unique.append(word)
        if len(unique) >= 5:
            break

    if not unique:
        unique = ["新闻", "热点", "分析"]
    return unique


async def run_news_insight_task(task_id: str):
    task = get_task(task_id)
    if not task:
        return

    try:
        await _update_task(task, status="running", progress=10, message="任务已启动，准备分析新闻")
        await asyncio.sleep(1)

        await _update_task(task, progress=45, message="正在提取核心信息")
        await asyncio.sleep(1)

        summary = _generate_summary(task["news_title"])
        await _update_task(task, progress=75, message="正在生成关键词")
        await asyncio.sleep(1)

        keywords = _generate_keywords(task["news_title"])
        result = {
            "summary": summary,
            "keywords": keywords,
        }

        await _update_task(task, status="completed", progress=100, message="任务执行完成", result=result)
    except Exception as exc:
        await _update_task(
            task,
            status="failed",
            progress=100,
            message="任务执行失败",
            result={"error": str(exc)},
        )
