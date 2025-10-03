# services/api/routers/users.py
"""
用户管理路由：用户信息、订阅管理等
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from packages.shared_models.database.models import User, Subscription
from packages.shared_models.database.session import get_db
from packages.shared_models.schemas.user import (
    SubscriptionResponse,
    UserWithSubscription,
    QuotaUsage,
)
from services.api.dependencies.auth import get_current_active_user, get_current_superuser


router = APIRouter(prefix="/api/v1/users", tags=["用户"])


@router.get("/me/subscription", response_model=SubscriptionResponse)
async def get_my_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取当前用户的订阅信息
    """
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到订阅信息"
        )
    
    return subscription


@router.get("/me/quota", response_model=QuotaUsage)
async def get_my_quota(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取当前用户的配额使用情况
    """
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()
    
    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到订阅信息"
        )
    
    return QuotaUsage(
        tts_quota_chars=subscription.tts_quota_chars,
        tts_used_chars=subscription.tts_used_chars,
        quota_remaining=subscription.quota_remaining,
        quota_percentage_used=subscription.quota_percentage_used,
        tier=subscription.tier
    )


@router.get("/me/profile", response_model=UserWithSubscription)
async def get_my_profile(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取当前用户的完整档案（包含订阅信息）
    """
    # 重新查询以加载关系
    result = await db.execute(
        select(User)
        .options(selectinload(User.subscription))
        .where(User.id == current_user.id)
    )
    user = result.scalar_one()
    
    return user


# 管理员端点
@router.get("/{user_id}", response_model=UserWithSubscription)
async def get_user_by_id(
    user_id: str,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
):
    """
    根据ID获取用户信息（仅管理员）
    """
    result = await db.execute(
        select(User)
        .options(selectinload(User.subscription))
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    return user
