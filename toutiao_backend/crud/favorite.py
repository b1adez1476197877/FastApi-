from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite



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