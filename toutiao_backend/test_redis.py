import asyncio
import redis.asyncio as redis


async def main():
    # 创建 Redis 连接
    client = redis.from_url(
        "redis://127.0.0.1:6379/0",
        decode_responses=True
    )

    # 测试连接
    result = await client.ping()
    print(result)

    # 关闭连接
    await client.aclose()


asyncio.run(main())