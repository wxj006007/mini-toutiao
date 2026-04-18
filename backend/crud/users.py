import os
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.users import User, UserToken
from schemas.users import UserRequest, UserUpdateRequest
from utils import security
from utils.jwt_token import create_access_token


ADMIN_USERNAMES = {
    username.strip()
    for username in os.getenv("ADMIN_USERNAMES", "admin").split(",")
    if username.strip()
}


# 根据用户名查询数据库
async def get_user_by_username(db: AsyncSession, username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: int):
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 创建用户
async def create_user(db: AsyncSession, user_data: UserRequest):
    # 先密码加密处理 → add
    hashed_password = security.get_hash_password(user_data.password)
    user = User(username=user_data.username, password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)  # 从数据库读回最新的 user
    return user


def resolve_user_role(user: User) -> str:
    return "admin" if user.username in ADMIN_USERNAMES else "user"


# 生成 Token
async def create_token(db: AsyncSession, user_id: int, role: str):
    # 生成 JWT + 设置过期时间 → 查询数据库当前用户是否有 Token → 有：更新；没有：添加
    jwt_token, expires_at, jti = create_access_token(user_id=user_id, role=role)

    query = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(query)
    user_token = result.scalar_one_or_none()

    expires_at_naive = expires_at.replace(tzinfo=None)
    if user_token:
        user_token.token = jti
        user_token.expires_at = expires_at_naive
    else:
        user_token = UserToken(user_id=user_id, token=jti, expires_at=expires_at_naive)
        db.add(user_token)

    await db.commit()
    return jwt_token


async def authenticate_user(db: AsyncSession, username: str, password: str):
    user = await get_user_by_username(db, username)
    if not user:
        return None
    if not security.verify_password(password, user.password):
        return None

    return user


# 根据 JWT payload 查询用户：验证 jti + 过期时间 + 用户
async def get_user_by_jwt_payload(db: AsyncSession, payload: dict):
    jti = payload.get("jti")
    sub = payload.get("sub")

    if not jti or not sub:
        return None

    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        return None

    query = select(UserToken).where(UserToken.user_id == user_id, UserToken.token == jti)
    result = await db.execute(query)
    db_token = result.scalar_one_or_none()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not db_token or db_token.expires_at < now:
        return None

    return await get_user_by_id(db, user_id)


# 更新用户信息: update更新 → 检查是否命中 → 获取更新后的用户返回
async def update_user(db: AsyncSession, username: str, user_data: UserUpdateRequest):
    query = update(User).where(User.username == username).values(**user_data.model_dump(
        exclude_unset=True,
        exclude_none=True
    ))
    result = await db.execute(query)
    await db.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="用户不存在")

    updated_user = await get_user_by_username(db, username)
    return updated_user


# 修改密码: 验证旧密码 → 新密码加密 → 修改密码
async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str):
    if not security.verify_password(old_password, user.password):
        return False

    hashed_new_pwd = security.get_hash_password(new_password)
    user.password = hashed_new_pwd
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True


async def list_users(db: AsyncSession, page: int = 1, size: int = 20):
    offset = (page - 1) * size

    count_query = select(func.count(User.id))
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    query = select(User).order_by(User.id.desc()).offset(offset).limit(size)
    result = await db.execute(query)
    rows = result.scalars().all()
    return rows, total
