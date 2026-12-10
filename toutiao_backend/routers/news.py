from fastapi import APIRouter, Depends,Query,HTTPException
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from crud import news, news_cache


#创建APIRouter实例

router = APIRouter(prefix="/api/news", tags=["news"])
#接口实现流程
#1.模块化路由->API接口规范文档
#2.定义模型类->数据库表结构
#3.在CRUD中创建文件,封装操作数据库的方法
#4.在路由处理函数里调用CRUD封装好的方法





@router.get("/categories")
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_database)):#注入数据库会话作为依赖项给db
    categories = await news_cache.get_categories(db, skip, limit)#get_categories是CRUD层的方法,用于查询新闻分类列表，需要传入数据库会话，skip，limit
    #
    return{
        "code":200,
        "msg":"获取新闻分类成功",
        "data":categories
    }

@router.get("/list")
async def get_news_list(
    category_id: int = Query(alias="categoryId"), 
    page: int = Query(default=1, ge=1), 
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=100),
    db: AsyncSession = Depends(get_database)
    ):
    #思路：处理分页规则 - 查询新闻列表 - 计算总量 - 判断是否有更多

    #查询新闻列表
    offset = (page - 1) * page_size
    news_list = await news_cache.get_news_list(db, category_id, offset, page_size)
    #查询指定分类下的新闻总数
    total = await news_cache.get_news_count(db, category_id)

    #判断是否有更多
    has_more = (offset + len(news_list)) < total

    return{
        "code":200,
        "msg":"获取新闻列表成功",
        "data":{
            "list":news_list,
            "total":total,
            "hasMore":has_more
        }
    }

@router.get("/detail")
async def get_news_detail(
    news_id: int = Query(alias="id"),
    db: AsyncSession = Depends(get_database)
    ):
    #获取新闻详情+ 浏览量+1 + 相关新闻
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻不存在")

    view_success = await news.increase_news_views(db,news_detail.id)
    if not view_success:
        raise HTTPException(status_code=404, detail="增加浏览量失败")
            
    #查询相关新闻
    related_news = await news.get_related_category_news(db, news_id, news_detail.category_id)

    return{
        "code": 200,
        "message": "success",
        "data": {
        "id": news_detail.id,
        "title": news_detail.title,
        "content": news_detail.content,
        "image": news_detail.image,
        "author": news_detail.author, 
        "publishTime": news_detail.publish_time,
        "categoryId": news_detail.category_id,
        "views": news_detail.views,
        "relatedNews": related_news
    }
}
