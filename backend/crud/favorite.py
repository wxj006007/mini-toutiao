from datetime import datetime
from typing import Optional

from sqlalchemy import select, delete, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News


FAVORITE_SORT_FIELD_MAP = {
    "favoriteTime": Favorite.created_at,
    "publishTime": News.publish_time,
    "views": News.views,
}


# 检查收藏状态：当前用户 是否 收藏了这一条新闻
async def is_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    query = select(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(query)
    # 是否有收藏记录
    return result.scalar_one_or_none() is not None


async def add_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    favorite = Favorite(user_id=user_id, news_id=news_id)
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite


async def remove_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount > 0


# 获取收藏列表：获取的是某个用户的收藏列表 + 分页功能
async def get_favorite_list(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
        sort: str = "favoriteTime",
        order: str = "desc",
        keyword: Optional[str] = None,
        category_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        min_views: Optional[int] = None,
        max_views: Optional[int] = None,
):
    offset = (page - 1) * size

    count_query = select(func.count()).select_from(Favorite).join(News, Favorite.news_id == News.id).where(
        Favorite.user_id == user_id
    )

    if keyword:
        like_keyword = f"%{keyword}%"
        count_query = count_query.where(
            or_(
                News.title.like(like_keyword),
                News.description.like(like_keyword),
            )
        )

    if category_id is not None:
        count_query = count_query.where(News.category_id == category_id)

    if start_time is not None:
        count_query = count_query.where(Favorite.created_at >= start_time)

    if end_time is not None:
        count_query = count_query.where(Favorite.created_at <= end_time)

    if min_views is not None:
        count_query = count_query.where(News.views >= min_views)

    if max_views is not None:
        count_query = count_query.where(News.views <= max_views)

    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    # 获取收藏列表 - 联表查询 join() + 收藏时间排序 + 分页
    query = (select(News, Favorite.created_at.label("favorite_time"), Favorite.id.label("favorite_id"))
             .join(Favorite, Favorite.news_id == News.id)
             .where(Favorite.user_id == user_id)
             )

    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.where(
            or_(
                News.title.like(like_keyword),
                News.description.like(like_keyword),
            )
        )

    if category_id is not None:
        query = query.where(News.category_id == category_id)

    if start_time is not None:
        query = query.where(Favorite.created_at >= start_time)

    if end_time is not None:
        query = query.where(Favorite.created_at <= end_time)

    if min_views is not None:
        query = query.where(News.views >= min_views)

    if max_views is not None:
        query = query.where(News.views <= max_views)

    sort_field = FAVORITE_SORT_FIELD_MAP[sort]
    order_clause = sort_field.asc() if order == "asc" else sort_field.desc()

    query = query.order_by(order_clause, Favorite.id.desc()).offset(offset).limit(size)
    result = await db.execute(query)
    rows = result.all()
    return rows, total


# 清空收藏列表：当前用户的收藏列表
async def remove_all_favorites(
        db: AsyncSession,
        user_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()

    # 返回一个删除的数量
    return result.rowcount or 0
