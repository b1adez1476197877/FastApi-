from turtle import update
import time
from fastapi.encoders import jsonable_encoder
from cache.news_cache import get_cached_categories, set_cache_categories, get_cached_news_list, set_cache_news_list
from sqlalchemy.ext.asyncio import AsyncSession
from models.news import Category, News
from sqlalchemy import select, func, update
from schemas.base import NewsItemBase


#从model类中导入Category模型
#对Category模型进行CRUD操作
async def get_categories(db: AsyncSession, skip: int = 0, limit: int = 100):
    start = time.perf_counter()

    # 1. 先查缓存
    cached_categories = await get_cached_categories()
    if cached_categories:
        cost = time.perf_counter() - start
        print("------------------------------------------------------")
        print(f"获取新闻分类耗时：{cost:.4f}秒（命中缓存）")
        print("------------------------------------------------------")
        return cached_categories

    # 2. 缓存没命中，查数据库
    stmt = select(Category).offset(skip).limit(limit)
    result = await db.execute(stmt)
    categories = result.scalars().all()

    # 3. 写回缓存
    if categories:
        categories = jsonable_encoder(categories)
        await set_cache_categories(categories)

    cost = time.perf_counter() - start
    print("------------------------------------------------------")
    print(f"获取新闻分类耗时：{cost:.4f}秒（查数据库）")
    print("------------------------------------------------------")
    return categories







#查询新闻列表，根据分类ID分页查询新闻
async def get_news_list(db: AsyncSession, category_id: int, skip: int = 0, limit: int = 10):
    start = time.perf_counter()
    #先查缓存
    #跳过数量skip = (页码-1)*每页数量 页码 = 跳过数量//每页数量 +1
    page = skip // limit + 1
    cached_list = await get_cached_news_list(category_id, page, limit) # 缓存取出来是json格式
    #要的是orm格式
    #if cached_list:
    #    return cached_list 这样直接return json了
    if cached_list:
        cost = time.perf_counter() - start
        print("------------------------------------------------------")
        print(f"获取新闻列表耗时：{cost:.4f}秒（命中缓存）")
        print("------------------------------------------------------")
        return [News(**item) for item in cached_list]


    #查库
    stmt = select(News).where(News.category_id == category_id).offset(skip).limit(limit)
    result = await db.execute(stmt)
    news_list = result.scalars().all()


    #写入缓存(另一种实现方式)
    if news_list:
        #先把ORM转为字典 才能写入缓存
        #ORM 转为 pydantic，再转字典
        #by_alias=False 不使用别名，直接使用字段名 保持python风格 因为redis数据是给后端用的
        news_data = [NewsItemBase.model_validate(item).model_dump(mode="json", by_alias=False)  for item in news_list]
        await set_cache_news_list(category_id, page, limit, news_data)

    cost = time.perf_counter() - start
    print("------------------------------------------------------")
    print(f"获取新闻列表耗时：{cost:.4f}秒（查数据库）")
    print("------------------------------------------------------")
    return news_list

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