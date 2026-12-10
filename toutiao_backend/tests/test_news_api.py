"""新闻列表接口的测试 —— 一次完整的"从零写测试"示范。

对应 5 个步骤：
    1. 想清楚"正常 / 边界 / 错误"三种情况各自该发生什么
    2. 把每条"应该"写成一条测试
    3. 跑起来看结果

注意：前两条需要**真实的 MySQL**，所以整份文件打了 integration 标记：
    只跑不需要数据库的：  python -m pytest -m "not integration"
    只跑这个文件：        python -m pytest tests/test_news_api.py

【重要】为什么每条测试结束都要 dispose() 数据库连接池？
    pytest 默认给每条测试新建一个 asyncio 事件循环。
    SQLAlchemy 的异步连接池把连接绑在"创建它的那个循环"上。
    上一条测试结束时循环被关掉，但连接还留在池子里；
    下一条测试拿到这条连接想发数据，就会报：
        AttributeError: 'NoneType' object has no attribute 'send'
    所以每条测试用完，必须把池子里的连接全部关掉。
"""
from contextlib import asynccontextmanager

import httpx
import pytest

# 给整个文件的测试打上标记，方便以后按类别挑选执行
pytestmark = pytest.mark.integration


@asynccontextmanager
async def _client():
    """在内存里直接跟 FastAPI 说话，不需要启动服务、不占端口。

    ASGITransport 把请求直接递给 app 对象；
    raise_app_exceptions=False 表示"服务器内部报错时返回 500 响应，而不是把异常抛给测试"。
    """
    from config.db_conf import async_engine
    from main import app

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client
    finally:
        # 清空连接池，避免跨事件循环复用"死连接"（见文件顶部说明）
        await async_engine.dispose()


# ---------------------------------------------------------------------------
# 情况 1：正常 —— 有数据时应该好好返回
# ---------------------------------------------------------------------------
async def test_新闻列表_正常返回():
    async with _client() as client:
        response = await client.get(
            "/api/news/list",
            params={"categoryId": 1, "page": 1, "pageSize": 10},
        )

    # 断言 1：HTTP 层是成功的
    assert response.status_code == 200

    body = response.json()

    # 断言 2：业务层是成功的
    assert body["code"] == 200

    # 断言 3：返回的结构符合我们约定的样子
    data = body["data"]
    assert isinstance(data["list"], list), "list 必须是一个列表"
    assert isinstance(data["total"], int), "total 必须是整数"
    assert isinstance(data["hasMore"], bool), "hasMore 必须是布尔值"

    # 断言 4：分页参数生效了，返回条数不能超过每页数量
    assert len(data["list"]) <= 10


# ---------------------------------------------------------------------------
# 情况 2：边界 —— 分类下一条新闻都没有，应该返回空列表而不是报错
# ---------------------------------------------------------------------------
async def test_新闻列表_不存在的分类返回空列表():
    async with _client() as client:
        response = await client.get(
            "/api/news/list",
            params={"categoryId": 99999, "page": 1, "pageSize": 10},
        )

    assert response.status_code == 200

    data = response.json()["data"]
    assert data["list"] == [], "没有新闻时应该返回空列表，不是报错"
    assert data["total"] == 0
    assert data["hasMore"] is False


# ---------------------------------------------------------------------------
# 情况 3：错误 —— 必填参数缺失，应该在入口就被拦下（422），不能进业务代码
# ---------------------------------------------------------------------------
async def test_新闻列表_缺少分类ID返回422():
    async with _client() as client:
        response = await client.get(
            "/api/news/list",
            params={"page": 1, "pageSize": 10},   # 故意不传 categoryId
        )

    assert response.status_code == 422, "缺少必填参数时应返回 422，而不是 500"
