from fastapi import FastAPI,Path,Query
from fastapi.responses import FileResponse
import uvicorn
from pydantic import BaseModel,Field
from starlette.responses import HTMLResponse

app = FastAPI()


"""路径参数 Path注解"""
#需求：查找书本的作者，路径参数name，长度范围2-10
@app.get("/author/{name}")
async def get_author(name: str = Path(min_length=2, max_length=11, description="名字长度在2-10")):
    return {"message": f"这是 {name} 的信息"}

"""查询参数 Query注解"""
#需求：图书查询接口，参数：图书分类class 价格value
#book_class 默认值“python开发”，长度5-255
#value int ，范围50-100
@app.get("/book/get_book_info")
async def get_book_info(
        book_class:str = Query("python开发",min_length=5,max_length=256,description="图书分类"),
        value:int = Query(gt=50,lt=101,description="图书价格50-100")
):
    return {"图书分类":book_class,"价格":value}

"""请求体参数 Field注解"""
#注册：用户名和密码 -> str
class User(BaseModel):
    username: str = Field("张三",min_length=2,max_length=10,description="用户名，长度要求2-10字符")
    password: str = Field(min_length=6,max_length=20,description="密码，长度要求6-20")
@app.post("/user/register")
async def register_user(user: User):
    return user


"""响应类型： 响应HTML 添加到装饰器里"""
@app.get("/get_html", response_class=HTMLResponse)
async def get_html():
    return "<h1>这是一级标题</h1a>"

"""响应类型： 响应文件"""
@app.get("/get_file", response_class=FileResponse)
async def get_file():
    path = "./MyPic.jpg"
    return FileResponse(path)

"""响应类型：自定义响应数据格式"""
#自定义一个响应类型
class MyResponseClass(BaseModel):
    id:int
    title:str
    content:str

@app.get("/MyResponseClass", response_model=MyResponseClass)
async def get_my_response():
    return{
        "id":1,
        "title":"<UNK>",
        "content":"<UNK>"
    }

"""异常响应处理"""
from fastapi import HTTPException



if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)