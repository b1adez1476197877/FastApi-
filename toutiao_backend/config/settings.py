"""应用配置集中管理。

所有环境相关的值（数据库连接、Redis 地址、启动端口、调试开关）都从这里取，
业务代码里不再出现硬编码。

三条约定：
1. 安全相关字段（如 DATABASE_URL）不给默认值 —— 缺失时启动即失败，
   避免"静默连到错误的库"这种难查的故障；
2. 行为相关字段给安全默认值（如 DEBUG 默认 False），宁可开发时多开一次，
   也不要线上误开；
3. .env 只用于本地开发，部署时用真实环境变量覆盖它
   （优先级：构造参数 > 环境变量 > .env > 字段默认值）。
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 以本文件位置为基准定位 .env，而不是以当前工作目录为基准。
# 用 cwd 的话，`python main.py`、`python -m pytest`、IDE 运行三种场景
# 会读到不同的文件（或者根本读不到）。
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",          # .env 里多余的键不报错
        case_sensitive=False,    # DATABASE_URL 与 database_url 等价
    )

    # ---- 应用启动 ----
    app_host: str = "127.0.0.1"
    app_port: int = 8061
    app_reload: bool = True

    # ---- 数据库 ----
    # 必填项：没有默认值，缺失时在 import 阶段就抛 ValidationError
    database_url: str
    sql_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # ---- Redis ----
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0

    # ---- 行为开关：默认关闭 ----
    debug: bool = False


# 模块级单例：import 时即完成校验，配置有问题在启动期就暴露，
# 而不是等到第一个请求打进来才报错。
settings = Settings()
