#依赖注入也是通用代码，但是谁会使用这些通用代码是程序员说了算   
#用函数或者类把重复的代码封装起来
#注入：把封装的依赖项注入到需要的函数里面
import uvicorn
from fastapi import Depends, Query
from fastapi import FastAPI
app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}

#分页逻辑共用：新闻列表和用户列表
async def common_parameters(
    skip: int = Query(ge=0, description="跳过的页数"),
    limit: int = Query(default=10,le=60, description="每页显示的数量")
):
    return {"skip": skip, "limit": limit}

#在路由处理函数里 声明依赖项(依赖注入)
@app.get("/news/news_list")
async def get_news_list(commons = Depends(common_parameters)):#依赖注入
    return commons


if __name__ == "__main__":
    uvicorn.run(app)