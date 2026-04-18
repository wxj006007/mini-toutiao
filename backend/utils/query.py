from datetime import datetime
from typing import Iterable, Optional

from fastapi import HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from starlette import status


class PageSortQuery(BaseModel):
    page: int = Field(1, ge=1)
    size: int = Field(10, ge=1, le=100)
    sort: str
    order: str = "desc"

    model_config = ConfigDict(populate_by_name=True)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class PageSortQueryDep:
    def __init__(
        self,
        allowed_sort_fields: Iterable[str],
        default_sort: str,
        default_size: int = 10,
        max_size: int = 100,
    ):
        self.allowed_sort_fields = set(allowed_sort_fields)
        self.default_sort = default_sort
        self.default_size = default_size
        self.max_size = max_size

    def __call__(
        self,
        page: int = Query(1, ge=1),
        size: Optional[int] = Query(None, ge=1),
        page_size: Optional[int] = Query(None, alias="pageSize", ge=1),
        sort: Optional[str] = Query(None),
        order: str = Query("desc"),
    ) -> PageSortQuery:
        resolved_size = size if size is not None else page_size
        if resolved_size is None:
            resolved_size = self.default_size

        if resolved_size > self.max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"size 不能超过 {self.max_size}",
            )

        resolved_sort = sort or self.default_sort
        if resolved_sort not in self.allowed_sort_fields:
            allowed = ", ".join(sorted(self.allowed_sort_fields))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的 sort 字段：{resolved_sort}，可选值：{allowed}",
            )

        resolved_order = order.lower()
        if resolved_order not in {"asc", "desc"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="order 只支持 asc 或 desc",
            )

        return PageSortQuery(
            page=page,
            size=resolved_size,
            sort=resolved_sort,
            order=resolved_order,
        )


class ListFilterQuery(BaseModel):
    keyword: Optional[str] = None
    category_id: Optional[int] = Field(None, alias="categoryId")
    start_time: Optional[datetime] = Field(None, alias="startTime")
    end_time: Optional[datetime] = Field(None, alias="endTime")
    min_views: Optional[int] = Field(None, alias="minViews", ge=0)
    max_views: Optional[int] = Field(None, alias="maxViews", ge=0)

    model_config = ConfigDict(populate_by_name=True)


class ListFilterQueryDep:
    def __init__(self, enable_category: bool = True):
        self.enable_category = enable_category

    def __call__(
        self,
        keyword: Optional[str] = Query(None, max_length=50),
        category_id: Optional[int] = Query(None, alias="categoryId"),
        start_time: Optional[datetime] = Query(None, alias="startTime"),
        end_time: Optional[datetime] = Query(None, alias="endTime"),
        min_views: Optional[int] = Query(None, alias="minViews", ge=0),
        max_views: Optional[int] = Query(None, alias="maxViews", ge=0),
    ) -> ListFilterQuery:
        clean_keyword = normalize_keyword(keyword)

        resolved_category_id = category_id if self.enable_category else None

        if start_time and end_time and start_time > end_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="startTime 不能晚于 endTime",
            )

        if min_views is not None and max_views is not None and min_views > max_views:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="minViews 不能大于 maxViews",
            )

        return ListFilterQuery(
            keyword=clean_keyword,
            categoryId=resolved_category_id,
            startTime=start_time,
            endTime=end_time,
            minViews=min_views,
            maxViews=max_views,
        )


def normalize_keyword(keyword: Optional[str]) -> Optional[str]:
    if keyword is None:
        return None

    clean_keyword = keyword.strip()
    return clean_keyword or None
