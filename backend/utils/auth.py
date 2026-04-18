from typing import Optional

from fastapi import Header, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import users
from models.users import User
from utils.jwt_token import decode_access_token


def _extract_bearer_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="缺少 Authorization 请求头")

    prefix = "Bearer "
    if not authorization.startswith(prefix):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization 格式错误，应为 Bearer <token>")

    token = authorization[len(prefix):].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="访问令牌不能为空")

    return token


async def get_current_token_payload(
    authorization: Optional[str] = Header(None, alias="Authorization"),
) -> dict:
    token = _extract_bearer_token(authorization)
    return decode_access_token(token)


# 整合 根据 Token 查询用户，返回用户
async def get_current_user(
    payload: dict = Depends(get_current_token_payload),
    db: AsyncSession = Depends(get_db),
):
    user = await users.get_user_by_jwt_payload(db, payload)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的令牌或已经过期的令牌")

    return user


def require_roles(*allowed_roles: str):
    allowed = {role.lower() for role in allowed_roles}

    async def _role_checker(
        user: User = Depends(get_current_user),
        payload: dict = Depends(get_current_token_payload),
    ) -> User:
        role = str(payload.get("role", "user")).lower()
        if role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="当前角色无权访问该资源")
        return user

    return _role_checker
