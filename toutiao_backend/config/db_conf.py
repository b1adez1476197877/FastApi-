from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker



#1.创建异步引擎
ASYNC_DATABASE_URL = "mysql+aiomysql://root:root@localhost:3306/news_app?charset=utf8"
async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=True,#可选 输出SQL日志
    pool_size = 10,# 连接池活跃的连接数
    max_overflow=20#允许额外的连接数


)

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