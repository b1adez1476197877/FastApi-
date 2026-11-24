from fastapi import APIRouter,Depends
from config.db_conf import get_database
from sqlalchemy.ext.asyncio import AsyncSession
from schemas.users import UserRequest,UserUpdateRequest,UserPasswordUpdateRequest
from fastapi import HTTPException
from crud.users import create_user,get_user_by_username,create_token,update_user
from schemas.users import UserInfoResponse,UserAuthResponse
from utils.security import verify_password
from utils.response import success
from utils.auth import get_current_user
from models.users import User
from crud.users import change_password
router = APIRouter(prefix="/api/user",tags=["user"])

@router.post("/register")
async def register(user_data: UserRequest,db: AsyncSession = Depends(get_database)):#用户信息 和 数据库会话依赖项
    #检查用户名是否存在
    existing_user = await get_user_by_username(db,user_data.username)
    if existing_user:
        raise HTTPException(status_code=400,detail="用户名已存在")
    #创建用户
    new_user = await create_user(db,user_data)
    #生成Token
    token = await create_token(db,new_user.id)
    #返回注册成功响应
    """return{
        "code": 200,
        "message": "注册成功",
        "data": {
            "token": token,
            "userInfo": {
                "id": new_user.id,
                "username": new_user.username,
                "bio": new_user.bio,
                "avatar": new_user.avatar
                        }
                }
        }
    """
    response_data = UserAuthResponse(
        token=token,
        user_info=UserInfoResponse.model_validate(new_user)
    )
    return success(message="注册成功",data=response_data)




@router.post("/login")
async def login(user_data: UserRequest,db: AsyncSession = Depends(get_database)):
    #检查用户名是否存在
    existing_user = await get_user_by_username(db,user_data.username)
    if not existing_user:
        raise HTTPException(status_code=400,detail="用户名不存在")
    #检查密码是否正确
    if not verify_password(user_data.password,existing_user.password):
        raise HTTPException(status_code=400,detail="密码错误")
    #生成Token
    token = await create_token(db,existing_user.id)
    #返回登录成功响应
    response_data = UserAuthResponse(
        token=token,
        user_info=UserInfoResponse.model_validate(existing_user)
    )
    return success(message="登录成功",data=response_data)

@router.get("/info")
async def get_user_info(current_user: UserInfoResponse = Depends(get_current_user)):
    #返回当前用户信息
    response_data = UserInfoResponse.model_validate(current_user)
    return success(message="用户信息获取成功",data=response_data)


#更新用户信息：验证token - 更新(用户提交数据走crud更新) - 
@router.put("/update")
async def update_user_info(user_data: UserUpdateRequest,
    user: UserInfoResponse = Depends(get_current_user),
    db: AsyncSession = Depends(get_database)
    ):
    #更新用户信息
    user = await update_user(db,user_data,user.username)
    return success(message="用户信息更新成功",data=UserInfoResponse.model_validate(user))

#修改用户密码
@router.put("/password")
async def update_password(password_data: UserPasswordUpdateRequest,
    user: User = Depends(get_current_user),#get_current_user先验证token再返回当前用户对象
    db: AsyncSession = Depends(get_database)
    ):
    res_change_pwd = await change_password(db,user,password_data.old_password,password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=500,detail="修改失败")
    return success(message="用户密码更新成功")