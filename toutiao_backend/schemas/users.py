from pydantic import BaseModel, Field, field_validator
from typing import Optional
from pydantic import ConfigDict
class UserRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=6)

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("密码按 UTF-8 编码后不能超过 72 字节")
        return value

#user_info对应的类:基础类 + Info类(id 用户名)
class UserInfoBase(BaseModel):
    """
    用户信息响应模型
    包含用户的基本信息，如昵称、头像URL、性别和个⼈简介。
    """
    nickname:Optional[str]=Field(None,max_length=50,description="昵称")
    avatar:Optional[str]=Field(None,max_length=255,description="头像URL")
    gender:Optional[str]=Field(None,max_length=10,description="性别")
    bio:Optional[str]=Field(None,max_length=500,description="个⼈简介")


class UserInfoResponse(UserInfoBase):
    id: int
    username: str

    #添加模型类配置
    model_config = ConfigDict(
        from_attributes=True,# 允许从ORM对象属性中取值
    )






"""
    

"""
#data 数据类型
class UserAuthResponse(BaseModel):
    token: str
    user_info: UserInfoResponse = Field(..., alias="userInfo")

    #添加模型类配置
    model_config = ConfigDict(
        from_attributes=True,# 允许从ORM对象属性中取值
        populate_by_name=True # alias / 字段名兼容
        )


class UserUpdateRequest(BaseModel):
    nickname:str = None
    avatar:str = None
    gender:str = None
    bio:str = None
    phone:str = None


class UserPasswordUpdateRequest(BaseModel):
    old_password:str = Field(...,alias="oldPassword")
    new_password:str = Field(...,alias="newPassword",min_length=6)
