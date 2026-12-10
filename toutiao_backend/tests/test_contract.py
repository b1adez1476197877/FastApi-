"""响应契约测试——保证所有接口用同一种结构回话。

三类断言：
1. 静态：业务路由必须声明 response_model，且是 ApiResponse 一族；
   新增接口时忘声明，这条会变红。
2. 运行时：真实请求接口，断言顶层键、code 与 HTTP 状态一致、字段命名。
3. 缓存一致性：同一接口连续两次请求，响应必须完全相同。
"""
import pathlib
from contextlib import asynccontextmanager

import httpx
import pytest
from fastapi.routing import APIRoute

from schemas.response import ApiResponse

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]

# 框架自带路由，不参与契约约束
EXCLUDED_PATHS = {"/openapi.json", "/docs", "/redoc", "/docs/oauth2-redirect"}

# 统一响应壳必须有且仅有这三个顶层键
TOP_LEVEL_KEYS = {"code", "message", "data"}


def _is_api_response(model) -> bool:
    """判断 response_model 是否为 ApiResponse 或它的参数化形式（如 ApiResponse[Foo]）。"""
    if model is None:
        return False
    target = getattr(model, "__origin__", None) or model
    try:
        return issubclass(target, ApiResponse)
    except TypeError:
        return False


def test_every_route_declares_api_response():
    """静态检查：所有业务路由都必须声明统一响应模型。"""
    from main import app

    offenders = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or route.path in EXCLUDED_PATHS:
            continue
        if not _is_api_response(route.response_model):
            methods = ",".join(sorted(route.methods))
            offenders.append(f"{methods} {route.path}")

    assert offenders == [], f"这些路由没有声明统一响应模型：{offenders}"


def test_no_msg_key_in_source():
    """源码里不允许再出现 "msg": 这个响应键。"""
    offenders = []
    for path in BACKEND_DIR.rglob("*.py"):
        if "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if '"msg"' in text or "'msg'" in text:
            offenders.append(str(path.relative_to(BACKEND_DIR)))

    assert offenders == [], f"这些文件里还残留 msg 响应键：{offenders}"


@asynccontextmanager
async def _client():
    from config.db_conf import async_engine
    from main import app

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield client
    finally:
        await async_engine.dispose()


@pytest.mark.integration
async def test_public_endpoints_share_same_contract():
    """公开接口：顶层键一致、code 与 HTTP 状态一致。"""
    urls = [
        "/",
        "/api/news/categories",
        "/api/news/list?categoryId=1&page=1&pageSize=10",
    ]
    async with _client() as client:
        for url in urls:
            response = await client.get(url)
            body = response.json()
            assert set(body) == TOP_LEVEL_KEYS, f"{url} 顶层键是 {sorted(body)}"
            assert body["code"] == response.status_code, f"{url} 的 code 与 HTTP 状态不一致"
            assert isinstance(body["message"], str), f"{url} 的 message 必须是字符串"


@pytest.mark.integration
async def test_error_responses_share_same_contract():
    """错误响应（框架 404 / 业务 404 / 参数 422 / 鉴权 401）都必须是同一个壳。"""
    cases = [
        ("/api/not-exist", 404),                 # 路由未匹配，框架抛出
        ("/api/news/detail?id=999999", 404),     # 业务代码主动抛的 HTTPException
        ("/api/news/list", 422),                 # 缺少必填参数
        ("/api/favorite/list", 422),             # 连 Authorization 头都没带，先被参数校验拦下
    ]
    async with _client() as client:
        for url, expected in cases:
            response = await client.get(url)
            assert response.status_code == expected, f"{url} 状态码应为 {expected}"
            body = response.json()
            assert set(body) == TOP_LEVEL_KEYS, f"{url} 错误响应顶层键是 {sorted(body)}"
            assert body["code"] == expected, f"{url} 的 code 应与 HTTP 状态一致"

        # 带了 token 但 token 无效，才会走到业务层的 401
        response = await client.get(
            "/api/favorite/list", headers={"Authorization": "Bearer invalid-token"}
        )
        body = response.json()
        assert response.status_code == 401, "无效 token 应返回 401"
        assert set(body) == TOP_LEVEL_KEYS
        assert body["code"] == 401


@pytest.mark.integration
async def test_news_list_uses_camel_case_without_content():
    """列表接口：对外 camelCase，且不返回正文。"""
    async with _client() as client:
        response = await client.get(
            "/api/news/list", params={"categoryId": 1, "page": 1, "pageSize": 10}
        )

    items = response.json()["data"]["list"]
    if not items:
        pytest.skip("数据库里没有新闻，跳过字段检查")

    item = items[0]
    assert "publishTime" in item, "对外字段必须是 camelCase 的 publishTime"
    assert "publish_time" not in item, "不允许再出现 snake_case 字段"
    assert "categoryId" in item
    assert "content" not in item, "列表接口不应返回正文，正文走 /detail"


@pytest.mark.integration
async def test_cache_hit_and_miss_return_identical_body():
    """缓存命中与未命中的响应必须完全一致。"""
    import redis

    client = redis.Redis(host="127.0.0.1", port=6379, db=0, decode_responses=True)
    for key in client.scan_iter("news_list:*"):
        client.delete(key)

    params = {"categoryId": 1, "page": 1, "pageSize": 10}
    async with _client() as c:
        first = await c.get("/api/news/list", params=params)    # 查库
        second = await c.get("/api/news/list", params=params)   # 命中缓存

    assert first.json() == second.json(), "缓存命中与未命中的响应不一致"
    assert len(first.content) == len(second.content)
