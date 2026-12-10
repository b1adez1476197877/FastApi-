from typing import Any
import json
import redis.asyncio as redis
from config.settings import settings

#创建redis连接对象（连接参数来自环境配置）
redis_client = redis.Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    db=settings.redis_db,
    decode_responses=True# 是否将字节数据解码为字符串

)
# 二次封装 设置缓存 和 读取缓存 的方法
#读取：字符串
async def get_cache(key: str):
    try:
        return await redis_client.get(key)
    except Exception as e:
        print(f"获取str缓存失败：{e}")
        return None

#读取：列表或字典
async def get_json_cache(key: str):
    try:
        data = await redis_client.get(key)
        if data:
            return json.loads(data)
        return None
    except Exception as e:
        print(f"获取json缓存失败：{e}")
        return None

#设置缓存
async def set_cache(key: str, value: Any, ex: int = 3600):
    try:
        if isinstance(value, (list, dict)):
            value = json.dumps(value, ensure_ascii=False)
        await redis_client.setex(key, ex, value)
        return True
    except Exception as e:
        print(f"设置缓存失败：{e}")
        return False