from email import message
from fastapi import HTTPException

from fastapi import APIRouter, Depends, Query, HTTPException
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from utils.auth import get_current_user
from models.users import User
from utils.response import success
from crud import favorite

from schemas.favorite import FavoriteAddRequest, FavoriteCheckResponse, FavoriteListResponse
router = APIRouter(prefix="/api/favorite", tags=["favorite"])

@router.get("/check")
async def check_favorite(
    news_id: int = Query(alias="newsId"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    is_favorited = await favorite.is_favorite(db, user.id, news_id)
    return success(message="检查收藏成功",data=FavoriteCheckResponse(isFavorite=is_favorited))

@router.post("/add")
async def add_favorite(
    data : FavoriteAddRequest,
    user : User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await favorite.add_favorite(db, user.id, data.news_id)
    return success(message="收藏成功",data=result)

@router.delete("/remove")
async def remove_favorite(
    news_id: int = Query(...,alias="newsId"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await favorite.remove_favorite(db, user.id, news_id)
    if not result:
        raise HTTPException(status_code=404, detail="收藏记录不存在")
    return success(message="取消收藏成功",data=None)

@router.get("/list")
async def get_favorite_list(
    page: int = Query(default=1,ge=1),
    page_size: int = Query(default=10, ge=1,le=100, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    rows, total = await favorite.get_favorite_list(db, user.id, page, page_size)
    favorite_list = [{
        **news.__dict__,
        "favorite_time": favorite_time,
        "favorite_id": favorite_id
    } for news, favorite_time, favorite_id in rows ]
    hasMore = total > page * page_size
    data = FavoriteListResponse(
        list=favorite_list,
        total=total,
        has_more=hasMore
    )
    return success(message="获取收藏列表成功",data=data)

#清空收藏列表
@router.delete("/clear")
async def clear_favorite_list(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    count = await favorite.clear_favorite_list(db, user.id)
    return success(message=f"清空{count}成功",data=None)

    