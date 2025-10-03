# packages/shared_models/database/session.py
"""
异步数据库会话管理
使用asyncpg驱动实现非阻塞数据库操作
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncEngine,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.pool import NullPool

from configs.settings import api_settings
from .models import Base


# 全局异步引擎
engine: AsyncEngine | None = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None


def get_database_url() -> str:
    """构建数据库连接URL"""
    # 示例: postgresql+asyncpg://user:password@localhost:5432/podcast_saas
    if api_settings.DATABASE_URL:
        return api_settings.DATABASE_URL
    
    # 从组件构建URL
    return (
        f"postgresql+asyncpg://"
        f"{api_settings.DB_USER}:{api_settings.DB_PASSWORD}@"
        f"{api_settings.DB_HOST}:{api_settings.DB_PORT}/"
        f"{api_settings.DB_NAME}"
    )


async def init_db() -> None:
    """
    初始化数据库引擎和会话工厂
    应在FastAPI应用启动时调用
    """
    global engine, AsyncSessionLocal
    
    database_url = get_database_url()
    
    # 创建异步引擎
    engine = create_async_engine(
        database_url,
        echo=api_settings.DB_ECHO,  # 开发环境打印SQL
        future=True,
        pool_pre_ping=True,  # 连接前检查健康状态
        poolclass=NullPool if api_settings.DB_POOL_DISABLED else None,
    )
    
    # 创建会话工厂
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,  # 提交后对象仍可访问
        autocommit=False,
        autoflush=False,
    )
    
    # 创建所有表（仅开发环境，生产环境使用Alembic）
    if api_settings.DB_AUTO_CREATE_TABLES:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """
    关闭数据库连接
    应在FastAPI应用关闭时调用
    """
    global engine
    if engine:
        await engine.dispose()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI依赖注入函数：提供异步数据库会话
    
    使用示例:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            return result.scalars().all()
    """
    if AsyncSessionLocal is None:
        raise RuntimeError("数据库未初始化，请先调用 init_db()")
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
