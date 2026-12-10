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
    """
        UserAuthResponse是pydantic模型类,实例化对象为response_data,这个response_data是可以直接传到success函数的data参数中因为是pydantic模型类
        实例化一个pydantic类有两种方式,一种是直接实例化,一种是通过model_validate方法从ORM对象中实例化
        上面的       user_info=UserInfoResponse.model_validate(existing_user)  就是通过model_validate方法从ORM对象中实例化UserInfoResponse模型类
        所以对于response_data是通过直接传参的方式实例化UserAuthResponse模型类
        所以对于user_info是通过model_validate方法从ORM对象中实例化UserInfoResponse模型类
        但是想通过model_validate来从ORM对象实例化pydantic模型类,需要在模型类中添加model_config = ConfigDict(from_attributes=True)配置
    """
    return success(message="登录成功",data=response_data)
    """
        综上,这里的做法连起来就是:传orm对象实例化UserInfoResponse->直接传参实例化UserAuthResponse->传UserAuthResponse对象给自定义成功响应success(在success里可以直接把pydantic解析为json返回给前端)
    """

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
        # 旧密码错误是"用户输入问题"，属于 4xx；500 会让用户以为服务器坏了。
        raise HTTPException(status_code=400,detail="旧密码错误")
    return success(message="用户密码更新成功")