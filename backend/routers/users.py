from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from models.users import User
from schemas.users import (
    UserRequest,
    UserAuthResponse,
    UserInfoResponse,
    UserUpdateRequest,
    UserChangePasswordRequest,
    UserListResponse,
    UserListItemResponse,
)

from config.db_conf import get_db
from crud import users
from utils.response import success_response
from utils.auth import get_current_user, require_roles

router = APIRouter(prefix="/api/user", tags=["users"])


def _build_user_info(user: User, role: str) -> UserInfoResponse:
    return UserInfoResponse(
        id=user.id,
        username=user.username,
        nickname=user.nickname,
        avatar=user.avatar,
        gender=user.gender,
        bio=user.bio,
        role=role,
    )


@router.post("/register")
async def register(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    existing_user = await users.get_user_by_username(db, user_data.username)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户已存在")

    user = await users.create_user(db, user_data)
    role = users.resolve_user_role(user)
    token = await users.create_token(db, user.id, role=role)

    response_data = UserAuthResponse(token=token, user_info=_build_user_info(user, role))
    return success_response(message="注册成功", data=response_data)


@router.post("/login")
async def login(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    user = await users.authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    role = users.resolve_user_role(user)
    token = await users.create_token(db, user.id, role=role)
    response_data = UserAuthResponse(token=token, user_info=_build_user_info(user, role))
    return success_response(message="登录成功", data=response_data)


@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    role = users.resolve_user_role(user)
    return success_response(message="获取用户信息成功", data=_build_user_info(user, role))


@router.put("/update")
async def update_user_info(user_data: UserUpdateRequest, user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    updated_user = await users.update_user(db, user.username, user_data)
    role = users.resolve_user_role(updated_user)
    return success_response(message="更新用户信息成功", data=_build_user_info(updated_user, role))


@router.put("/password")
async def update_password(
        password_data: UserChangePasswordRequest,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    res_change_pwd = await users.change_password(db, user, password_data.old_password, password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="修改密码失败，请稍后再试")
    return success_response(message="修改密码成功")


@router.get("/admin/users")
async def get_user_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
):
    user_rows, total = await users.list_users(db, page, size)

    data_list = [
        UserListItemResponse.model_validate(item)
        for item in user_rows
    ]
    has_more = total > page * size
    response_data = UserListResponse(list=data_list, total=total, hasMore=has_more)

    return success_response(message="获取用户列表成功", data=response_data)
