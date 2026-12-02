from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News
#crud流程
#sql语句 - 执行sql语句拿到result - 从result对象提取结果
async def is_favorite(
    db: AsyncSession,
    user_id: int,
    news_id: int
    ) -> bool:
    """
    检查:  当前用户  是否  收藏了新闻
    """
    query=select(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(query)
    return result.scalar_one_or_none() is not None


async def add_favorite(
    db: AsyncSession,
    user_id: int,
    news_id: int
    ) -> Favorite:
    """
    添加用户收藏
    """
    favorite = Favorite(user_id=user_id, news_id=news_id)
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite


async def remove_favorite(
    db: AsyncSession,
    user_id: int,
    news_id: int
    ) -> None:
    """
    删除用户收藏
    """
    query = delete(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(query)
    await db.commit()
    return result.rowcount > 0

#获取单用户的收藏列表
async def get_favorite_list(
    db: AsyncSession,
    user_id: int,
    page: int = 1,
    page_size: int = 10
    ) -> list[Favorite]:
    #总量
    count_total_query = select(func.count()).where(Favorite.user_id == user_id)
    count_total_result = await db.execute(count_total_query)
    total = count_total_result.scalar_one_or_none()

    query = (select(News,Favorite.created_at.label("favorite_time"),Favorite.id.label("favorite_id"))
    .join(Favorite, Favorite.news_id == News.id)
    .where(Favorite.user_id == user_id)
    .order_by(Favorite.created_at.desc())
    .offset((page - 1) * page_size)
    .limit(page_size)
    )
    result = await db.execute(query)
    rows = result.all()
    return rows, total

#情况收藏列表
async def clear_favorite_list(
    db: AsyncSession,
    user_id: int
    ) -> None:
    """
    清空用户收藏列表
    """
    query = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(query)
    await db.commit()
    return result.rowcount or 0
