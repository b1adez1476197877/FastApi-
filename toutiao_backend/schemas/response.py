"""所有接口的统一响应壳。

约定：
    code    恒等于 HTTP 状态码，不设业务子码
    message 给用户看的一句话
    data    业务数据，可以是任意类型或 None

前端只需按这一种结构解析，不需要按接口分支。
"""
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = 200
    message: str = "ok"
    data: Optional[T] = None
