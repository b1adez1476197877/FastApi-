import datetime

import uvicorn
from sqlalchemy import DateTime, func, String, Float, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from fastapi import FastAPI, Depends
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

app = FastAPI()

#1.创建异步引擎
ASYNC_DATABASE_URL = "mysql+aiomysql://root:root@localhost:3306/fastapi_db?charset=utf8"
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,#可选 输出SQL日志
    pool_size = 10,# 连接池活跃的连接数
    max_overflow=20#允许额外的连接数


)

#2.定义模型类：基类+表对应的模型类
#基类：创建时间 更新时间
#书籍表：id 书名 作者 价格 出版社

class Base(DeclarativeBase):
    create_time:Mapped[datetime.datetime] = mapped_column(DateTime, insert_default=func.now(),default=func.now(),comment="创建时间")
    update_time:Mapped[datetime.datetime] = mapped_column(DateTime, insert_default=func.now(), default=func.now(),comment="修改时间")

class Book(Base):
    __tablename__="book"
    id:Mapped[int] = mapped_column(primary_key=True, comment="书籍id")
    bookname:Mapped[str] = mapped_column(String(255),comment="书名")
    author:Mapped[str] = mapped_column(String(255),comment="作者")
    price:Mapped[float] = mapped_column(Float,comment="价格")
    publisher:Mapped[str] = mapped_column(String(255),comment="出版社")


#3.建表:定义函数建表->FASTAPI启动的时候调用建表的函数
async def create_tables():
    #获取数据库的异步引擎，创建事务来建表
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)#使用Base模型类的元数据来创建

@app.on_event("startup")
async def startup_event():
    await create_tables()

"""把数据库会话注入到路由处理函数中,处理函数基于这个会话进行增删改查"""
#需求：查询功能的接口。查询图书->依赖注入：创建依赖项获取数据库 + depends 注入路由处理函数

#创建异步会话工厂 然后搞一个用于获取数据库会话的依赖项

#创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind = async_engine,#绑定数据库引擎
    expire_on_commit = False,#会话对象不过期,不重新查询数据库
    class_ = AsyncSession,#指定会话类
)

#用于获取数据库会话的依赖项
async def get_database():
    async with AsyncSessionLocal() as session:
        try:
            yield session#返回数据库会话给路由处理函数
            await session.commit()#提交事务
        except Exception:
            await session.rollback()#异常,回滚事务
            raise
        finally:
            await session.close()#关闭数据库会话

@app.get("/book/books")
async def get_book_list(db:AsyncSession = Depends(get_database)):
    #查询
    #result = await db.execute(select(Book).where(Book.id==book_id))#执行查询
    result = await db.execute(select(Book).where(Book.price > 100))
    #返回查询结果
    book =  result.scalars().all()
    return book













if __name__ == '__main__':
    uvicorn.run(app)