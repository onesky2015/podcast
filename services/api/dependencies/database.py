# services/api/dependencies/database.py
"""
数据库会话依赖注入
重新导出共享的get_db函数供FastAPI使用
"""
from packages.shared_models.database.session import get_db

__all__ = ["get_db"]
