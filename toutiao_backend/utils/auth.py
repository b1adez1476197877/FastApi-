from fastapi import Header,Depends
from sqlalchemy.ext.asyncio import AsyncSession
from config.db_conf import get_database
from crud.users import get_user_by_token
from fastapi import HTTPException

"""
从请求头拿Authorization的token -> 验证token -> 返回用户
"""
async def get_current_user(authorization: str = Header(...,alias="Authorization"),db: AsyncSession = Depends(get_database)):
    #token = authorization.split(" ")[1]
    token = authorization.replace("Bearer ","")
    user = await get_user_by_token(db,token)
    if not user:
        raise HTTPException(status_code=401,detail="无效或过期的token")
    return user
    