"""成功响应的统一构造。

注意：这里返回的是普通 dict，不是 JSONResponse。

原因：FastAPI 的 response_model 只对"返回普通数据"的接口生效。
一旦路由自己返回了 Response 对象，FastAPI 会跳过后处理——
字段过滤、alias 转换、OpenAPI 文档生成全部失效。
"""


def success(message: str = "ok", data=None) -> dict:
    """构造统一成功响应。

    参数：
        message 给用户看的一句话
        data    业务数据，可以是 pydantic 模型、ORM 对象、dict、list 或 None
    """
    return {"code": 200, "message": message, "data": data}
