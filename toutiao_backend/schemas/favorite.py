from pydantic import BaseModel, Field

class FavoriteCheckResponse(BaseModel):
    is_favorite: bool = Field(...,alias="isFavorite")

#POST请求发给后端的请求体参数，要过这个pydantic类校验
class FavoriteAddRequest(BaseModel):
    news_id: int = Field(...,alias="newsId")