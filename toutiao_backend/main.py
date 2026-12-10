from fastapi import FastAPI
import uvicorn
from routers import news,users
from config.settings import settings
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()
from utils.exception_handler import register_exception_handlers
from schemas.response import ApiResponse
from utils.response import success
from routers import favorite, history


register_exception_handlers(app)

# 注册 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)







@app.get("/", response_model=ApiResponse)
async def root():
    return success(message="hello world")

#挂载路由
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)











#启动服务
if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.app_host, port=settings.app_port, reload=settings.app_reload)
