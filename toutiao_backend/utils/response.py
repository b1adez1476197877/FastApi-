from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder









def success(message:str = "success", data=None):
    #得到的对象可能是FastAPI模型对象,ORM模型对象,字典等
    content = {
        "code": 200,
        "msg": message,
        "data": data
    }



    #目标：把任何的FastAPI模型对象,pydantic,ORM对象 都要正常响应 -> code message data
    return JSONResponse(content=jsonable_encoder(content))