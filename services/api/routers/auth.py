# services/api/routers/auth.py
"""
认证路由：用户注册、登录、Token刷新等
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from packages.shared_models.database.models import User, Subscription
from packages.shared_models.database.session import get_db
from packages.shared_models.schemas.auth import (
    UserCreate,
    UserLogin,
    UserResponse,
    Token,
)
from services.api.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
)
from services.api.dependencies.auth import get_current_active_user
from configs.settings import api_settings


router = APIRouter(prefix="/api/v1/auth", tags=["认证"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    用户注册
    
    创建新用户并自动创建免费订阅
    """
    # 检查邮箱是否已存在
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册"
        )
    
    # 创建新用户
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        is_active=True,  # 自动激活，生产环境可能需要邮箱验证
        is_superuser=False
    )
    
    db.add(new_user)
    await db.flush()  # 刷新以获取user.id
    
    # 创建默认免费订阅
    new_subscription = Subscription(
        user_id=new_user.id,
        tier="free",
        tts_quota_chars=50000,  # 免费层：5万字符
        tts_used_chars=0,
        voice_clone_slots=0,
        premium_voices_enabled=False
    )
    
    db.add(new_subscription)
    await db.commit()
    await db.refresh(new_user)
    
    return new_user


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录
    
    验证用户名密码，返回JWT Token
    """
    # 查询用户
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()
    
    # 验证用户存在性和密码
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 检查用户是否激活
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账户未激活"
        )
    
    # 生成Token
    access_token_expires = timedelta(minutes=api_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=access_token_expires
    )
    
    refresh_token = create_refresh_token(
        data={"sub": str(user.id)}
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=api_settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # 转换为秒
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """
    获取当前用户信息
    
    需要有效的JWT Token
    """
    return current_user


@router.post("/refresh", response_model=Token)
async def refresh_token(
    current_user: User = Depends(get_current_active_user)
):
    """
    刷新访问令牌
    
    使用当前有效Token获取新的访问令牌
    """
    access_token_expires = timedelta(minutes=api_settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(current_user.id), "email": current_user.email},
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=api_settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
