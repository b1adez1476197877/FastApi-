"""新闻模块的对外契约（响应体）。

原则：
    内部一律 snake_case；对外一律 camelCase，靠 alias 在序列化层一次转换。

列表接口不返回正文 —— NewsItemBase 里没有 content 字段，
声明 response_model 后 FastAPI 会把多余字段过滤掉。
正文请走 /api/news/detail。
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from schemas.base import NewsItemBase


class CategoryItem(BaseModel):
    id: int
    name: str
    sort_order: int = Field(0, alias="sortOrder")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class NewsListData(BaseModel):
    list: list[NewsItemBase]
    total: int
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class RelatedNewsItem(BaseModel):
    id: int
    title: str
    content: Optional[str] = None
    image: Optional[str] = None
    author: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class NewsDetailData(BaseModel):
    id: int
    title: str
    content: str
    image: Optional[str] = None
    author: Optional[str] = None
    publish_time: Optional[datetime] = Field(None, alias="publishTime")
    category_id: int = Field(alias="categoryId")
    views: int
    related_news: list[RelatedNewsItem] = Field(default_factory=list, alias="relatedNews")

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)
