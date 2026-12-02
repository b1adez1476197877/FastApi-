from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder







"""
    以后谁要返回一个success响应,都要调用success函数
    传入message,data参数,其中message是可选参数,默认值为"success"
    data是可选参数,默认值为None
    data是任何一个类型,可能是FastAPI模型对象,ORM模型对象,字典等,也可以是None,空列表,空字典等
    jsonable_encoder(data)可以将data转换为可序列化的JSON格式,再用JSONResponse以JSON形式返回给前端

"""

def success(message:str = "success", data=None):
    #得到的对象可能是FastAPI模型对象,ORM模型对象,字典等
    content = {
        "code": 200,
        "msg": message,
        "data": data
    }



    #目标：把任何的FastAPI模型对象,pydantic,ORM对象 都要正常响应 -> code message data
    return JSONResponse(content=jsonable_encoder(content))