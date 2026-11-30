from email import message

from fastapi import APIRouter, Depends, Query
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from utils.auth import get_current_user
from models.users import User
from utils.response import success
from crud.favorite import is_favorite
from schemas.favorite import FavoriteAddRequest, FavoriteCheckResponse
router = APIRouter(prefix="/api/favorite", tags=["favorite"])

@router.get("/check")
async def check_favorite(
    news_id: int = Query(alias="newsId"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    is_favorited = await is_favorite(db, user.id, news_id)
    return success(message="检查收藏成功",data=FavoriteCheckResponse(isFavorite=is_favorited))

@router.post("/add")
async def add_favorite(
    data = FavoriteAddRequest,
    user : User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    return success(message="收藏成功")
