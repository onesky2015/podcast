# alembic/env.py
"""Alembic环境配置 - 支持异步数据库迁移"""
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context
import asyncio

# 导入模型和配置
from packages.shared_models.database.models import Base
from packages.shared_models.database.session import get_database_url

# Alembic Config对象
config = context.config

# 设置日志
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 元数据对象（包含所有表定义）
target_metadata = Base.metadata

# 从设置中获取数据库URL并覆盖alembic.ini中的占位符
config.set_main_option("sqlalchemy.url", get_database_url())


def run_migrations_offline() -> None:
    """
    离线模式：生成SQL脚本而不连接数据库
    用于生成迁移SQL文件供DBA审核
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,  # 比较列类型变化
        compare_server_default=True,  # 比较默认值变化
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """执行迁移的核心函数"""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    异步模式：使用asyncpg驱动连接数据库
    这是推荐的模式，与FastAPI的异步架构一致
    """
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_database_url()
    
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """
    在线模式：实际连接数据库执行迁移
    使用asyncio运行异步迁移
    """
    asyncio.run(run_async_migrations())


# 根据上下文选择模式
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
