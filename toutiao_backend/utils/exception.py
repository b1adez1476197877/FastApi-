import traceback

from fastapi import HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette import status

from config.settings import settings

# 是否把详细错误信息（含 traceback）返回给客户端，由环境配置控制。
# 生产环境必须是 False，否则源码路径、SQL 语句、连接信息会一起泄露给调用方。


async def http_exception_handler(request: Request, exc: HTTPException):
    """处理 HTTPException（含路由未匹配时框架抛出的 404/405）。

    detail 允许是任意 JSON 类型：字符串直接作为 message；
    结构化内容放进 data，避免把 dict 塞进 message 字段破坏契约。
    """
    detail = exc.detail
    if isinstance(detail, str):
        message, data = detail, None
    else:
        message, data = "请求失败", jsonable_encoder(detail)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.status_code,
            "message": message,
            "data": data
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """参数校验失败（422）：把框架默认的 {"detail": [...]} 统一成响应壳。"""
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": "参数校验失败",
            "data": jsonable_encoder(exc.errors())
        }
    )


async def integrity_error_handler(request: Request, exc: IntegrityError):
    """
    处理数据库完整性约束错误
    """
    error_msg = str(exc.orig)

    # 判断具体的约束错误类型
    # 唯一键名 -> 给用户看的提示语。
    # 键名取自数据库 information_schema.statistics 的真实值，不要凭印象猜。
    unique_messages = {
        "user.username_unique": "用户名已存在",
        "user.phone_unique": "手机号已被注册",
        "user_token.token_unique": "登录凭证冲突，请重新登录",
        "favorite.user_news_unique": "已经收藏过这条新闻",
    }
    lowered = error_msg.lower()
    matched = next((msg for key, msg in unique_messages.items() if key in lowered), None)
    if matched:
        detail = matched
    elif "FOREIGN KEY" in error_msg:
        detail = "关联数据不存在"
    else:
        detail = "数据约束冲突，请检查输入"

    # 开发模式下返回详细错误信息
    error_data = None
    if settings.debug:
        error_data = {
            "error_type": "IntegrityError",
            "error_detail": error_msg,
            "path": str(request.url)
        }

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "code": 400,
            "message": detail,
            "data": error_data
        }
    )


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    """
    处理 SQLAlchemy 数据库错误
    """
    # 开发模式下返回详细错误信息
    error_data = None
    if settings.debug:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": str(exc),
            # 格式化异常信息为字符串，方便日志记录和调试
            "traceback": traceback.format_exc(),
            "path": str(request.url)
        }

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": 500,
            "message": "数据库操作失败，请稍后重试",
            "data": error_data
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    处理所有未捕获的异常
    """
    # 开发模式下返回详细错误信息
    error_data = None
    if settings.debug:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": str(exc),
            # 格式化异常信息为字符串，方便日志记录和调试
            "traceback": traceback.format_exc(),
            "path": str(request.url)
        }

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "data": error_data
        }
    )



