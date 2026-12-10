"""配置层（config/settings.py）的测试。

守四件事：
1. .env 存在且能被读到；
2. 读出来的值类型正确（端口是 int、开关是 bool）；
3. 真实环境变量优先级高于 .env；
4. 缺必填项时启动即失败，并点名是哪个字段；
5. 源码里不允许出现数据库账号密码。
"""
import json

import pytest
from pydantic import ValidationError
from starlette.requests import Request

from config.settings import BACKEND_DIR, ENV_FILE, Settings, settings


def test_env_file_exists():
    assert ENV_FILE.exists(), "缺少 .env，请从 .env.example 复制一份"
    assert ENV_FILE.name == ".env"


def test_settings_reads_from_env_file():
    assert settings.database_url.startswith("mysql+aiomysql://")
    assert isinstance(settings.app_port, int), "端口必须是 int，不能是字符串"
    assert isinstance(settings.redis_port, int)
    assert isinstance(settings.sql_echo, bool), "开关必须是 bool，不能是字符串"
    assert isinstance(settings.debug, bool)


def test_env_var_overrides_env_file(monkeypatch):
    """部署时用环境变量覆盖 .env，不需要改文件。"""
    monkeypatch.setenv("APP_PORT", "9999")
    assert Settings().app_port == 9999


def test_missing_database_url_fails_fast(monkeypatch):
    """DATABASE_URL 没有默认值：缺失时必须报错并点名该字段。"""
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError) as excinfo:
        Settings(_env_file=None)          # 禁用 .env，模拟"什么都没配"

    assert "database_url" in str(excinfo.value).lower()


def test_no_hardcoded_credentials_in_source():
    """源码里不允许写死数据库账号密码（.env 不是 .py，不在此列）。"""
    offenders = []
    for path in BACKEND_DIR.rglob("*.py"):
        if "tests" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "root:root" in text:
            offenders.append(str(path.relative_to(BACKEND_DIR)))

    assert offenders == [], f"这些文件里写死了数据库凭据：{offenders}"


def _make_request() -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/boom",
        "root_path": "",
        "scheme": "http",
        "http_version": "1.1",
        "query_string": b"",
        "headers": [],
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 12345),
    }
    return Request(scope)


async def test_debug_flag_controls_error_detail(monkeypatch):
    """debug=True 时错误响应带 traceback；debug=False 时不带。"""
    from utils.exception import general_exception_handler

    monkeypatch.setattr(settings, "debug", False)
    response = await general_exception_handler(_make_request(), RuntimeError("boom"))
    assert json.loads(response.body)["data"] is None, "生产模式下不能泄露堆栈"

    monkeypatch.setattr(settings, "debug", True)
    response = await general_exception_handler(_make_request(), RuntimeError("boom"))
    assert json.loads(response.body)["data"] is not None, "开发模式下应返回详细错误"
