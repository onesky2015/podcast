# packages/shared_models/database/models.py
"""
SQLAlchemy ORM模型定义
所有模型使用异步会话，符合FastAPI异步架构要求
"""
from datetime import datetime
from uuid import uuid4
from typing import Optional

from sqlalchemy import (
    String, Boolean, Integer, BigInteger, Float, 
    Text, DateTime, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """所有模型的基类"""
    pass


class User(Base):
    """用户表 - 存储认证和基本信息"""
    __tablename__ = "users"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    
    # 关系
    subscription: Mapped[Optional["Subscription"]] = relationship(
        "Subscription", 
        back_populates="user", 
        uselist=False
    )
    jobs: Mapped[list["Job"]] = relationship("Job", back_populates="user")
    voice_clones: Mapped[list["VoiceClone"]] = relationship("VoiceClone", back_populates="user")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"


class Subscription(Base):
    """订阅表 - 管理用户配额和权限"""
    __tablename__ = "subscriptions"
    
    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("users.id", ondelete="CASCADE"), 
        unique=True,
        nullable=False
    )
    
    # 订阅层级：free, creator, pro, scale
    tier: Mapped[str] = mapped_column(String(50), nullable=False, default="free")
    
    # TTS配额管理
    tts_quota_chars: Mapped[int] = mapped_column(BigInteger, default=50000, nullable=False)
    tts_used_chars: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    
    # 高级功能配额
    voice_clone_slots: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    premium_voices_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # 订阅有效期
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # 关系
    user: Mapped["User"] = relationship("User", back_populates="subscription")
    
    def __repr__(self) -> str:
        return f"<Subscription(user_id={self.user_id}, tier={self.tier})>"
    
    @property
    def is_valid(self) -> bool:
        """检查订阅是否有效"""
        if self.expires_at is None:
            return True
        return datetime.utcnow() < self.expires_at
    
    @property
    def quota_remaining(self) -> int:
        """剩余配额"""
        return max(0, self.tts_quota_chars - self.tts_used_chars)
    
    @property
    def quota_percentage_used(self) -> float:
        """配额使用百分比"""
        if self.tts_quota_chars == 0:
            return 100.0
        return (self.tts_used_chars / self.tts_quota_chars) * 100.0


class Job(Base):
    """任务表 - 持久化任务结果和历史记录"""
    __tablename__ = "jobs"
    
    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # 任务状态：pending, processing, complete, failed
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending", index=True)
    
    # 结果数据
    result_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_sec: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # 错误信息
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 成本追踪
    tts_chars_used: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # 关系
    user: Mapped["User"] = relationship("User", back_populates="jobs")
    
    def __repr__(self) -> str:
        return f"<Job(id={self.id}, status={self.status})>"
    
    @property
    def processing_time(self) -> Optional[float]:
        """处理耗时（秒）"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class VoiceClone(Base):
    """声音克隆表 - 管理用户的自定义声音"""
    __tablename__ = "voice_clones"
    
    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # 声音名称（用户定义）
    voice_name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # 训练状态：pending, training, ready, failed
    training_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    
    # 外部API返回的声音ID（用于TTS调用）
    voice_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # 训练数据存储路径
    training_data_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 同意书验证
    consent_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_audio_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # 关系
    user: Mapped["User"] = relationship("User", back_populates="voice_clones")
    
    def __repr__(self) -> str:
        return f"<VoiceClone(id={self.id}, name={self.voice_name}, status={self.training_status})>"
    
    @property
    def is_ready(self) -> bool:
        """声音是否可用"""
        return self.training_status == "ready" and self.voice_id is not None
