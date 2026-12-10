"""已知缺陷的回归测试。

每条测试都对应代码里一个真实存在的问题。
写这批测试的目的不是"证明代码是对的"，而是"证明尺子是准的"：
在修 bug 之前，这 5 条必须全是红的；修完之后必须全绿。

运行方式（在 toutiao_backend 目录下）：
    python -m pytest

设计原则：
1. 不连数据库、不连 Redis——用假对象代替，所以 2 秒内跑完；
2. 测的是"契约"，不是"实现"——将来重构代码，只要行为不变，测试仍然有意义。
"""
import json
import pathlib
import re

import httpx
import pytest
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from crud.users import change_password
from models.users import User
from utils.exception import integrity_error_handler
from utils.security import hash_password

# toutiao_backend 目录
BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]

# 只匹配真正的 import 语句，避免命中注释里的同名文字
TURTLE_IMPORT = re.compile(r"^[ \t]*(?:from|import)[ \t]+turtle\b", re.MULTILINE)


class _FakeUser:
    """假用户，只带一个 password 属性，够被测函数用就行。"""

    def __init__(self, password: str) -> None:
        self.password = password


def _make_request() -> Request:
    """造一个最小的 Request，只为了满足异常处理器里 str(request.url) 的需要。"""
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/favorite/add",
        "root_path": "",
        "scheme": "http",
        "http_version": "1.1",
        "query_string": b"",
        "headers": [],
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 12345),
    }
    return Request(scope)


# ---------------------------------------------------------------------------
# 缺陷 1：crud/users.py 里的 raise False
#   现状：旧密码输错 → raise False → 解释器抛 TypeError → 用户看到 500「服务器内部错误」
#   期望：返回 400，并明确告诉用户"旧密码错误"
# ---------------------------------------------------------------------------
async def test_wrong_old_password_returns_400():
    from fastapi import HTTPException

    from routers.users import update_password
    from schemas.users import UserPasswordUpdateRequest

    user = _FakeUser(hash_password("correct-password"))
    payload = UserPasswordUpdateRequest(
        oldPassword="wrong-password",
        newPassword="new-password-123",
    )

    with pytest.raises(HTTPException) as excinfo:
        await update_password(payload, user, None)

    assert excinfo.value.status_code == 400
    assert "旧密码" in excinfo.value.detail


async def test_change_password_returns_false_when_old_password_wrong():
    """底层函数本身也不能抛异常，必须规规矩矩返回 False。"""
    user = _FakeUser(hash_password("correct-password"))

    # db 传 None：只要实现正确，密码校验失败会在碰数据库之前就返回
    result = await change_password(None, user, "wrong-password", "new-password")

    assert result is False


# ---------------------------------------------------------------------------
# 缺陷 2：models/users.py 里 datetime.now() 少了括号
#   现状：default=datetime.now() 在模块导入时求值一次，全表拿到同一个固定时间
#   期望：传进去的必须是"函数本身"，每次插入/更新时重新取值
# ---------------------------------------------------------------------------
def test_timestamp_defaults_are_functions():
    column = User.__table__.c
    created = column.created_at
    updated = column.updated_at

    assert created.default is not None, "created_at 没有默认值"
    assert callable(created.default.arg), "created_at 的默认值必须是函数，不是固定时间"

    assert updated.default is not None, "updated_at 没有默认值"
    assert callable(updated.default.arg), "updated_at 的默认值必须是函数，不是固定时间"

    assert updated.onupdate is not None, "updated_at 没有 onupdate"
    assert callable(updated.onupdate.arg), "onupdate 必须是函数，不是固定时间"


# ---------------------------------------------------------------------------
# 缺陷 3：utils/exception.py 把所有唯一键冲突都报成"用户名已存在"
#   现状：重复收藏 → MySQL 报 Duplicate entry → 一律提示"用户名已存在"
#   期望：按真实约束名给出对应提示
# ---------------------------------------------------------------------------
async def _integrity_message(mysql_error: str) -> str:
    exc = IntegrityError("INSERT INTO ...", {}, Exception(mysql_error))
    response = await integrity_error_handler(_make_request(), exc)
    return json.loads(response.body)["message"]


async def test_duplicate_favorite_has_its_own_message():
    message = "(1062, \"Duplicate entry '1-2' for key 'favorite.user_news_unique'\")"
    assert await _integrity_message(message) == "已经收藏过这条新闻"


# ---------------------------------------------------------------------------
# 缺陷 4：routers/news.py 的 pageSize 没有下限
#   现状：pageSize=0 → CRUD 里 skip // limit 除零 → 500
#   期望：入口就拦下，返回 422
# ---------------------------------------------------------------------------
async def test_page_size_zero_returns_422():
    from main import app

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(
            "/api/news/list", params={"categoryId": 1, "pageSize": 0}
        )

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# 缺陷 5：误导入海龟绘图库
#   现状：crud/news.py 和 crud/news_cache.py 第 1 行都是 from turtle import update
#   期望：源码里不允许出现任何 turtle 导入
# ---------------------------------------------------------------------------
def test_no_module_imports_turtle():
    offenders = []
    for path in BACKEND_DIR.rglob("*.py"):
        source = path.read_text(encoding="utf-8", errors="ignore")
        if TURTLE_IMPORT.search(source):
            offenders.append(str(path.relative_to(BACKEND_DIR)))

    assert offenders == [], f"这些文件误导入了 turtle 模块：{offenders}"
