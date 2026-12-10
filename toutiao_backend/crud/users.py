from sqlalchemy import select,Update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import query
from models.users import User,UserToken
from schemas.users import UserRequest,UserUpdateRequest,UserPasswordUpdateRequest
from utils.security import hash_password,verify_password
import uuid
import datetime
from fastapi import HTTPException
#根据用户名查询数据库
async def get_user_by_username(db: AsyncSession, username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()
    
#创建用户
async def create_user(db: AsyncSession, user_data: UserRequest):
    #先加密密码
    hashed_password = hash_password(user_data.password)
    new_user = User(username=user_data.username, password=hashed_password)
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user)
    return new_user

#生成Token
async def create_token(db: AsyncSession,user_id: int):
    #生成Token + 设置过期时间 -> 查询数据库当前用户是否有token -> 如果有，更新token 如果没有，创建token -> 返回token
    token = str(uuid.uuid4())
    expires_at = datetime.datetime.now() + datetime.timedelta(days=1)
    query = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(query)
    token_record = result.scalar_one_or_none()
    if token_record:
        token_record.token = token
        token_record.expires_at = expires_at
    else:
        new_token = UserToken(user_id=user_id,token=token,expires_at=expires_at)
        db.add(new_token)
    await db.commit()
    return token

#根据Token查询用户：验证token是否存在且未过期 -> 查询用户 -> 返回用户
async def get_user_by_token(db: AsyncSession,token: str):
    query = select(UserToken).where(UserToken.token == token)
    result = await db.execute(query)
    db_token = result.scalar_one_or_none()
    if not db_token or db_token.expires_at < datetime.datetime.now():
        return None
    query = select(User).where(User.id == db_token.user_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()

#更新用户信息
async def update_user(db: AsyncSession, user_data: UserUpdateRequest, username: str):
    """
    model_dump() 方法将模型实例转换为字典，排除未设置的字段和 None 值
    ** dict:解包字典
    """
    query = Update(User).where(User.username == username).values(**user_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
         )
        )
    result = await db.execute(query)
    await db.commit()
    #检查更新
    if result.rowcount == 0:
        raise HTTPException(status_code=404,detail="用户不存在")
    updated_user = await get_user_by_username(db,username)
    return updated_user

#更新用户密码：验证旧密码是否正确 -> 更新密码 -> 返回更新后的用户信息
async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str):
    if not verify_password(old_password,user.password):
        # 不能用 raise：raise 后面必须跟异常对象，raise False 会抛 TypeError，
        # 再被兜底处理器包装成 500「服务器内部错误」，用户永远看不到"旧密码错误"。
        # "密码不对"是业务结果，不是程序故障，用返回值表达。
        return False
    user.password = hash_password(new_password)
    #更新：由sqlalchemy真正接管user对象，确保可以commit
    #规避session过期/关闭导致的不能提交的问题
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True
    
   