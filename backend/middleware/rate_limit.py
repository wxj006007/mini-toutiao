import time
from asyncio import Lock
from collections import defaultdict, deque
from typing import Deque

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class SlidingWindowRateLimiter:
    """内存滑动窗口限流器（进程内）"""

    def __init__(self, window_seconds: int = 60):
        self.window_seconds = window_seconds
        self._records: dict[str, Deque[float]] = defaultdict(deque)
        self._lock = Lock()

    async def check(self, key: str, limit: int):
        now = time.time()
        window_start = now - self.window_seconds

        async with self._lock:
            q = self._records[key]
            while q and q[0] <= window_start:
                q.popleft()

            if len(q) >= limit:
                reset_at = int(q[0] + self.window_seconds) if q else int(now + self.window_seconds)
                return False, 0, reset_at

            q.append(now)
            remaining = max(0, limit - len(q))
            reset_at = int(q[0] + self.window_seconds) if q else int(now + self.window_seconds)
            return True, remaining, reset_at


rate_limiter = SlidingWindowRateLimiter(window_seconds=60)


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def build_rate_limit_headers(limit: int, remaining: int, reset_at: int) -> dict[str, str]:
    return {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(max(0, remaining)),
        "X-RateLimit-Reset": str(reset_at),
    }


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit: int = 60):
        super().__init__(app)
        self.limit = limit

    async def dispatch(self, request: Request, call_next):
        ip = get_client_ip(request)
        allowed, remaining, reset_at = await rate_limiter.check(key=f"global:{ip}", limit=self.limit)
        headers = build_rate_limit_headers(self.limit, remaining, reset_at)

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "code": 429,
                    "message": "请求过于频繁，请稍后再试",
                    "data": None,
                },
                headers=headers,
            )

        response = await call_next(request)
        response.headers.update(headers)
        return response


def RateLimitDep(limit: int = 60, scope: str | None = None):
    async def dependency(request: Request):
        ip = get_client_ip(request)
        current_scope = scope or request.url.path
        allowed, remaining, reset_at = await rate_limiter.check(
            key=f"route:{current_scope}:{ip}", limit=limit
        )

        if not allowed:
            raise HTTPException(
                status_code=429,
                detail="请求过于频繁，请稍后再试",
                headers=build_rate_limit_headers(limit, remaining, reset_at),
            )

    return dependency
