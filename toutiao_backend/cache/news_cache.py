#新闻类相关的缓存方法：新闻分类的读取和写入
#缓存键：news:categories
from typing import Any, List, Dict
from config.cache_conf import get_json_cache, set_cache
CATEGORIES_KEY = "news:categories"


#获取新闻分类的缓存
async def get_cached_categories():
    return await get_json_cache(CATEGORIES_KEY)




#写入新闻分类的缓存:缓存的数据，过期时间
async def set_cache_categories(data:list[dict[str,any]],expire:int=7200):
    return await set_cache(CATEGORIES_KEY, data, expire)
