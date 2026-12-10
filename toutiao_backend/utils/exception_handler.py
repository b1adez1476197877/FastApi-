from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from utils.exception import (
    http_exception_handler,
    integrity_error_handler,
    sqlalchemy_error_handler,
    general_exception_handler,
    validation_exception_handler,
)


def register_exception_handlers(app: FastAPI):
    # 注册 Starlette 的基类，而不是 fastapi.HTTPException。
    # 原因：业务代码抛的是 fastapi.HTTPException（子类），
    # 而路由未匹配时框架抛的是 starlette.HTTPException（基类）。
    # 注册基类可以让两者都走同一个处理器，否则框架的 404 会返回 {"detail": ...}。
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    # 参数校验失败（422）：框架默认返回 {"detail": [...]}，这里统一成响应壳
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)
