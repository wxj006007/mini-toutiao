from datetime import datetime
from typing import Optional

from sqlalchemy import select, func, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from models.history import History
from models.news import News


HISTORY_SORT_FIELD_MAP = {
    "viewTime": History.view_time,
    "publishTime": News.publish_time,
    "views": News.views,
}


async def add_history(db: AsyncSession, user_id: int, news_id: int):
    """
    添加历史记录
    """
    query = select(History).where(History.user_id == user_id, History.news_id == news_id)
    result = await db.execute(query)
    existing_history = result.scalar_one_or_none()
    if existing_history:
        existing_history.view_time = datetime.now()
        await db.commit()
        await db.refresh(existing_history)
        return existing_history
    else:
        history = History(user_id=user_id, news_id=news_id)
        db.add(history)
        await db.commit()
        await db.refresh(history)
        return history


async def get_history_list(
    db: AsyncSession,
    user_id: int,
    page: int = 1,
    size: int = 10,
    sort: str = "viewTime",
    order: str = "desc",
    keyword: Optional[str] = None,
    category_id: Optional[int] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_views: Optional[int] = None,
    max_views: Optional[int] = None,
):
    offset = (page - 1) * size

    count_query = select(func.count(History.id)).join(News, History.news_id == News.id).where(History.user_id == user_id)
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
        count_query = count_query.where(History.view_time >= start_time)

    if end_time is not None:
        count_query = count_query.where(History.view_time <= end_time)

    if min_views is not None:
        count_query = count_query.where(News.views >= min_views)

    if max_views is not None:
        count_query = count_query.where(News.views <= max_views)

    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    query = (select(News, History.view_time.label("view_time"), History.id.label("history_id"))
             .join(History, History.news_id == News.id)
             .where(History.user_id == user_id)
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
        query = query.where(History.view_time >= start_time)

    if end_time is not None:
        query = query.where(History.view_time <= end_time)

    if min_views is not None:
        query = query.where(News.views >= min_views)

    if max_views is not None:
        query = query.where(News.views <= max_views)

    sort_field = HISTORY_SORT_FIELD_MAP[sort]
    order_clause = sort_field.asc() if order == "asc" else sort_field.desc()

    query = query.order_by(order_clause, History.id.desc()).offset(offset).limit(size)

    result = await db.execute(query)
    rows = result.all()
    return rows, total


async def delete_history(db: AsyncSession, user_id: int, history_id: int):
    """
    删除历史记录
    """
    query = delete(History).where(History.user_id == user_id, History.id == history_id)
    result = await db.execute(query)
    await db.commit()

    return result.rowcount > 0


async def clear_history(db: AsyncSession, user_id: int):
    """
    清空历史记录
    """
    query = delete(History).where(History.user_id == user_id)
    result = await db.execute(query)
    await db.commit()

    return result.rowcount or 0
