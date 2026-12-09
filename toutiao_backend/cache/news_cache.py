#新闻类相关的缓存方法：新闻分类的读取和写入
#缓存键：news:categories
from typing import Any, List, Dict, Optional
from config.cache_conf import get_json_cache, set_cache
CATEGORIES_KEY = "news:categories"
NEWS_LIST_PREFIX = "news_list:"


#获取新闻分类的缓存
async def get_cached_categories():
    return await get_json_cache(CATEGORIES_KEY)




#写入新闻分类的缓存:缓存的数据，过期时间
async def set_cache_categories(data:list[dict[str,any]],expire:int=7200):
    return await set_cache(CATEGORIES_KEY, data, expire)

#写入缓存-新闻列表 key = news_list:分类id:页码:每页数量 + 列表数据 + 过期时间

async def set_cache_news_list(category_id:Optional[int], page:int, size:int, news_list:list[dict[str,Any]], expire:int=1800):
    #调用 封装的Redis 的设置方法，存新闻列表到缓存
    category_part = category_id if category_id is not None else "all"
    #拼接key
    key = f"{NEWS_LIST_PREFIX}{category_part}:{page}:{size}"
    return await set_cache(key, news_list, expire)

#读取缓存-新闻列表
async def get_cached_news_list(category_id:Optional[int], page:int, size:int):
    #调用 封装的Redis 的设置方法，存新闻列表到缓存
    category_part = category_id if category_id is not None else "all"
    #拼接key
    key = f"{NEWS_LIST_PREFIX}{category_part}:{page}:{size}"
    return await get_json_cache(key)

