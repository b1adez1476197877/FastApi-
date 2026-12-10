from fastapi import APIRouter, Depends, Query, HTTPException
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from utils.auth import get_current_user
from models.users import User
from utils.response import success
from crud import favorite

from schemas.response import ApiResponse
from schemas.favorite import (
    FavoriteAddRequest,
    FavoriteAddResponse,
    FavoriteCheckResponse,
    FavoriteListResponse,
)

router = APIRouter(prefix="/api/favorite", tags=["favorite"])

@router.get("/check", response_model=ApiResponse[FavoriteCheckResponse])
async def check_favorite(
    news_id: int = Query(alias="newsId"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    is_favorited = await favorite.is_favorite(db, user.id, news_id)
    return success(message="检查收藏成功",data=FavoriteCheckResponse(isFavorite=is_favorited))

@router.post("/add", response_model=ApiResponse[FavoriteAddResponse])
async def add_favorite(
    data : FavoriteAddRequest,
    user : User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await favorite.add_favorite(db, user.id, data.news_id)
    # 不直接把 ORM 对象抛出去，交给 schema 控制对外字段
    return success(message="收藏成功",data=FavoriteAddResponse.model_validate(result))

@router.delete("/remove", response_model=ApiResponse)
async def remove_favorite(
    news_id: int = Query(...,alias="newsId"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await favorite.remove_favorite(db, user.id, news_id)
    if not result:
        raise HTTPException(status_code=404, detail="收藏记录不存在")
    return success(message="取消收藏成功",data=None)

@router.get("/list", response_model=ApiResponse[FavoriteListResponse])
async def get_favorite_list(
    page: int = Query(default=1,ge=1),
    page_size: int = Query(default=10, ge=1,le=100, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    rows, total = await favorite.get_favorite_list(db, user.id, page, page_size)
    # 显式列出字段，不再用 **news.__dict__（那会把 SQLAlchemy 的私有属性一起展开）
    favorite_list = [{
        "id": news.id,
        "title": news.title,
        "description": news.description,
        "image": news.image,
        "author": news.author,
        "category_id": news.category_id,
        "views": news.views,
        "publish_time": news.publish_time,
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
@router.delete("/clear", response_model=ApiResponse)
async def clear_favorite_list(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    count = await favorite.clear_favorite_list(db, user.id)
    return success(message=f"清空{count}成功",data=None)
