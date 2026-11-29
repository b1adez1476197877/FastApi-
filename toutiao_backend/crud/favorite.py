from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite



async def is_favorite(
    db: AsyncSession,
    user_id: int,
    news_id: int
    ) -> bool:
    """
    检查用户是否收藏了新闻
    """
    query=select(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(query)
    return result.scalar_one_or_none() is not None
    ...