# packages/shared_models/schemas/auth.py
"""
认证相关的Pydantic Schema
包括用户注册、登录、Token等数据模型
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID


class UserBase(BaseModel):
    """用户基础Schema"""
    email: EmailStr = Field(..., description="用户邮箱")


class UserCreate(UserBase):
    """用户注册Schema"""
    password: str = Field(
        ..., 
        min_length=8, 
        max_length=100,
        description="密码（8-100字符）"
    )


class UserLogin(BaseModel):
    """用户登录Schema"""
    email: EmailStr
    password: str


class UserInDB(UserBase):
    """数据库中的用户Schema"""
    id: UUID
    hashed_password: str
    is_active: bool = True
    is_superuser: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True  # Pydantic v2语法（原orm_mode）


class UserResponse(UserBase):
    """用户响应Schema（不包含密码）"""
    id: UUID
    is_active: bool
    is_superuser: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    """JWT Token响应"""
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: int = Field(..., description="过期时间（秒）")


class TokenData(BaseModel):
    """Token解码后的数据"""
    user_id: Optional[UUID] = None
    email: Optional[str] = None
    scopes: list[str] = Field(default_factory=list)


class PasswordChange(BaseModel):
    """修改密码Schema"""
    current_password: str
    new_password: str = Field(min_length=8, max_length=100)


class PasswordReset(BaseModel):
    """重置密码Schema"""
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """确认重置密码Schema"""
    token: str
    new_password: str = Field(min_length=8, max_length=100)
