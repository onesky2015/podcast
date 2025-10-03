# services/api/dependencies/auth.py
"""
认证和授权依赖注入
提供JWT验证、用户获取、配额检查等依赖函数
"""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from packages.shared_models.database.models import User, Subscription
from packages.shared_models.database.session import get_db
from packages.shared_models.schemas.auth import TokenData
from services.api.utils.security import decode_token


# HTTP Bearer认证方案
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    获取当前认证用户
    
    依赖注入函数，从JWT Token中解析用户ID并从数据库查询用户
    
    Args:
        credentials: HTTP Bearer Token
        db: 数据库会话
    
    Returns:
        User对象
    
    Raises:
        HTTPException: Token无效或用户不存在时抛出401错误
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # 解码Token
    token = credentials.credentials
    token_data: Optional[TokenData] = decode_token(token)
    
    if token_data is None or token_data.user_id is None:
        raise credentials_exception
    
    # 从数据库查询用户
    result = await db.execute(
        select(User).where(User.id == token_data.user_id)
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前活跃用户（已激活账户）
    
    Args:
        current_user: 当前用户
    
    Returns:
        活跃用户对象
    
    Raises:
        HTTPException: 用户账户未激活时抛出400错误
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户未激活"
        )
    return current_user


async def get_current_superuser(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    获取当前超级管理员用户
    
    用于管理端点的权限控制
    
    Args:
        current_user: 当前活跃用户
    
    Returns:
        超级管理员用户对象
    
    Raises:
        HTTPException: 用户不是超级管理员时抛出403错误
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    return current_user


async def check_quota(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Subscription:
    """
    检查用户配额
    
    验证用户订阅是否有效以及是否还有剩余配额
    
    Args:
        current_user: 当前活跃用户
        db: 数据库会话
    
    Returns:
        用户订阅对象
    
    Raises:
        HTTPException: 
            - 404: 未找到订阅
            - 402: 配额已用完或订阅已过期
    """
    # 查询用户订阅（使用关系加载）
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()
    
    if subscription is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到订阅信息"
        )
    
    # 检查订阅是否有效
    if not subscription.is_valid:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="订阅已过期，请续费"
        )
    
    # 检查配额
    if subscription.quota_remaining <= 0:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"配额已用完。当前层级：{subscription.tier}，已使用：{subscription.tts_used_chars}/{subscription.tts_quota_chars}字符"
        )
    
    return subscription


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    ),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    获取可选用户（允许匿名访问）
    
    用于既可以匿名访问也可以认证访问的端点
    
    Args:
        credentials: HTTP Bearer Token（可选）
        db: 数据库会话
    
    Returns:
        User对象或None（匿名用户）
    """
    if credentials is None:
        return None
    
    try:
        token_data = decode_token(credentials.credentials)
        if token_data is None or token_data.user_id is None:
            return None
        
        result = await db.execute(
            select(User).where(User.id == token_data.user_id)
        )
        user = result.scalar_one_or_none()
        return user
    except Exception:
        return None
