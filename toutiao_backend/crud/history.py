from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.history import History
from models.news import News


async def add_history(
    db: AsyncSession,
    user_id: int,
    news_id: int
    ) -> History:
    history = History(user_id=user_id, news_id=news_id)
    db.add(history)
    await db.commit()
    await db.refresh(history)
    return history


async def remove_history(
    db: AsyncSession,
    user_id: int,
    history_id: int
    ) -> bool:
    query = delete(History).where(History.user_id == user_id, History.id == history_id)
    result = await db.execute(query)
    await db.commit()
    return result.rowcount > 0


async def get_history_list(
    db: AsyncSession,
    user_id: int,
    page: int = 1,
    page_size: int = 10
    ):
    count_total_query = select(func.count()).where(History.user_id == user_id)
    count_total_result = await db.execute(count_total_query)
    total = count_total_result.scalar_one()

    query = (select(News, History.view_time.label("view_time"), History.id.label("history_id"))
    .join(History, History.news_id == News.id)
    .where(History.user_id == user_id)
    .order_by(History.view_time.desc(), History.id.desc())
    .offset((page - 1) * page_size)
    .limit(page_size)
    )
    result = await db.execute(query)
    rows = result.all()
    return rows, total


async def clear_history_list(
    db: AsyncSession,
    user_id: int
    ) -> int:
    query = delete(History).where(History.user_id == user_id)
    result = await db.execute(query)
    await db.commit()
    return result.rowcount
