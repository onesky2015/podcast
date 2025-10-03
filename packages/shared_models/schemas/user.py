# packages/shared_models/schemas/user.py
"""
用户和订阅相关的Schema
"""
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field
from uuid import UUID


class SubscriptionBase(BaseModel):
    """订阅基础Schema"""
    tier: Literal["free", "creator", "pro", "scale"] = Field(
        default="free",
        description="订阅层级"
    )


class SubscriptionCreate(SubscriptionBase):
    """创建订阅Schema"""
    user_id: UUID


class SubscriptionUpdate(BaseModel):
    """更新订阅Schema"""
    tier: Optional[Literal["free", "creator", "pro", "scale"]] = None
    tts_quota_chars: Optional[int] = None
    voice_clone_slots: Optional[int] = None
    premium_voices_enabled: Optional[bool] = None
    expires_at: Optional[datetime] = None


class SubscriptionResponse(SubscriptionBase):
    """订阅响应Schema"""
    id: UUID
    user_id: UUID
    tts_quota_chars: int
    tts_used_chars: int
    quota_remaining: int
    quota_percentage_used: float
    voice_clone_slots: int
    premium_voices_enabled: bool
    expires_at: Optional[datetime]
    is_valid: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserWithSubscription(BaseModel):
    """包含订阅信息的用户Schema"""
    id: UUID
    email: str
    is_active: bool
    is_superuser: bool
    created_at: datetime
    subscription: Optional[SubscriptionResponse] = None
    
    class Config:
        from_attributes = True


class QuotaUsage(BaseModel):
    """配额使用情况"""
    tts_quota_chars: int
    tts_used_chars: int
    quota_remaining: int
    quota_percentage_used: float
    tier: str
