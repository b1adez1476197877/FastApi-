from turtle import update

from sqlalchemy.ext.asyncio import AsyncSession
from models.news import Category, News
from sqlalchemy import select, func, update


#从model类中导入Category模型
#对Category模型进行CRUD操作
async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()



#查询新闻列表，根据分类ID分页查询新闻
async def get_news_list(db: AsyncSession, category_id: int, skip: int = 0, limit: int = 10):
    stmt = select(News).where(News.category_id == category_id).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()

#查询指定分类下的新闻总数
async def get_news_count(db: AsyncSession, category_id: int):
    stmt = select(func.count(News.id)).where(News.category_id == category_id)
    result = await db.execute(stmt)#得到一个ORM对象用result接收
    return result.scalar_one()#只能有一个结果，否则报错



#查询指定id新闻详情
async def get_news_detail(db: AsyncSession, news_id: int):
    stmt = select(News).where(News.id == news_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


#增加浏览量
async def increase_news_views(db: AsyncSession, news_id: int):
   stmt =  update(News).where(News.id == news_id).values(views = News.views + 1)
   result = await db.execute(stmt)#
   await db.commit()

   #rowcount获取命中的行数
   return result.rowcount>0


#同类型推荐新闻
async def get_related_category_news(db: AsyncSession, news_id: int, category_id: int, limit: int = 10):
    stmt = select(News).where(News.category_id == category_id).where(News.id != news_id).order_by(News.views.desc()).limit(limit)#desc降序
    result = await db.execute(stmt)
    #return result.scalars().all()
    #列表推导式拿出核心数据再返回
    return [{
        "id": news_detail.id,
        "title": news_detail.title,
        "content": news_detail.content,
        "image": news_detail.image,
        "author": news_detail.author
    } for news_detail in result.scalars().all()]