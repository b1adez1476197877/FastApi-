from fastapi import APIRouter, Depends, Query, HTTPException
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from crud import history
from utils.auth import get_current_user
from models.users import User
from utils.response import success
from schemas.response import ApiResponse
from schemas.history import HistoryAddRequest, HistoryAddResponse, HistoryListResponse

router = APIRouter(prefix="/api/history", tags=["history"])

@router.post("/add", response_model=ApiResponse[HistoryAddResponse])
async def add_history(
    data : HistoryAddRequest,
    user : User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await history.add_history(db, user.id, data.news_id)
    response_data = HistoryAddResponse.model_validate(result)
    return success(message="添加历史成功", data=response_data)


@router.delete("/delete/{history_id}", response_model=ApiResponse)
async def remove_history(
    history_id: int,
    user : User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    result = await history.remove_history(db, user.id, history_id)
    if not result:
        raise HTTPException(status_code=404, detail="浏览记录不存在")
    return success(message="删除浏览记录成功", data=None)


@router.get("/list", response_model=ApiResponse[HistoryListResponse])
async def get_history_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    rows, total = await history.get_history_list(db, user.id, page, page_size)
    # 显式列出字段，不再用 **news.__dict__（那会把 SQLAlchemy 的私有属性一起展开）
    history_list = [{
        "id": news.id,
        "title": news.title,
        "description": news.description,
        "image": news.image,
        "author": news.author,
        "category_id": news.category_id,
        "views": news.views,
        "publish_time": news.publish_time,
        "view_time": view_time,
        "history_id": history_id
    } for news, view_time, history_id in rows]
    hasMore = total > page * page_size
    data = HistoryListResponse(
        list=history_list,
        total=total,
        has_more=hasMore
    )
    return success(message="获取浏览历史成功", data=data)


@router.delete("/clear", response_model=ApiResponse)
async def clear_history_list(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    count = await history.clear_history_list(db, user.id)
    return success(message=f"成功清空{count}条浏览记录", data=None)
