from pydantic import BaseModel, ConfigDict, Field
from schemas.base import NewsItemBase

from datetime import datetime

class FavoriteCheckResponse(BaseModel):
    is_favorite: bool = Field(...,alias="isFavorite")

#POST请求发给后端的请求体参数，要过这个pydantic类校验
class FavoriteAddRequest(BaseModel):
    news_id: int = Field(...,alias="newsId")

#收藏成功后的返回体：只暴露这几个字段，不要把 ORM 的私有属性带出去
class FavoriteAddResponse(BaseModel):
    id: int
    user_id: int = Field(alias="userId")
    news_id: int = Field(alias="newsId")
    created_at: datetime = Field(alias="createdAt")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )
#规划两个类  一个新闻模型类 + 收藏的模型类
class FavoriteNewsItemResponse(NewsItemBase):
    favorite_time: datetime = Field(alias="favoriteTime")
    favorite_id: int = Field(alias="favoriteId")
    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )

#收藏列表接口响应的模型类
class FavoriteListResponse(BaseModel):
    list: list[FavoriteNewsItemResponse]
    total: int 
    has_more: bool = Field(alias="hasMore")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True
    )