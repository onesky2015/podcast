# services/worker/clients/redis_client.py
"""
Redis客户端 - 用于任务状态缓存和会话管理
使用异步redis-py驱动实现非阻塞操作
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import json

from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import RedisError

from configs.settings import api_settings


class RedisClient:
    """异步Redis客户端封装"""
    
    def __init__(self):
        self.pool: Optional[ConnectionPool] = None
        self.redis: Optional[Redis] = None
    
    async def connect(self) -> None:
        """初始化Redis连接池"""
        if self.redis is not None:
            return
        
        self.pool = ConnectionPool(
            host=api_settings.REDIS_HOST,
            port=api_settings.REDIS_PORT,
            db=api_settings.REDIS_DB,
            password=api_settings.REDIS_PASSWORD or None,
            max_connections=api_settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True,  # 自动解码为字符串
        )
        
        self.redis = Redis(connection_pool=self.pool)
        
        # 测试连接
        try:
            await self.redis.ping()
            print(f"✅ Redis连接成功: {api_settings.REDIS_HOST}:{api_settings.REDIS_PORT}")
        except RedisError as e:
            print(f"❌ Redis连接失败: {e}")
            raise
    
    async def close(self) -> None:
        """关闭Redis连接"""
        if self.redis:
            await self.redis.close()
        if self.pool:
            await self.pool.disconnect()
    
    # ============ 任务状态管理 ============
    
    async def set_job_status(
        self,
        job_id: str,
        status: str,
        progress: float = 0.0,
        detail_message: str = "",
        ttl: int = 86400  # 24小时过期
    ) -> bool:
        """
        设置任务状态（使用Hash存储）
        
        Args:
            job_id: 任务ID
            status: 状态 (pending/processing/complete/failed)
            progress: 进度百分比 (0-100)
            detail_message: 详细信息
            ttl: 过期时间（秒）
        """
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"job:{job_id}:status"
        
        data = {
            "job_id": job_id,
            "status": status,
            "progress": str(progress),
            "detail_message": detail_message,
            "updated_at": datetime.utcnow().isoformat(),
        }
        
        await self.redis.hset(key, mapping=data)
        await self.redis.expire(key, ttl)
        
        return True
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务状态
        
        Returns:
            任务状态字典，不存在返回None
        """
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"job:{job_id}:status"
        data = await self.redis.hgetall(key)
        
        if not data:
            return None
        
        # 转换progress为float
        if "progress" in data:
            data["progress"] = float(data["progress"])
        
        return data
    
    async def delete_job_status(self, job_id: str) -> bool:
        """删除任务状态"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"job:{job_id}:status"
        result = await self.redis.delete(key)
        return result > 0
    
    # ============ 配额限流 ============
    
    async def increment_user_quota(
        self,
        user_id: str,
        chars: int,
        window: int = 3600
    ) -> int:
        """
        递增用户字符使用量（滑动窗口）
        
        Args:
            user_id: 用户ID
            chars: 字符数
            window: 时间窗口（秒）
        
        Returns:
            当前窗口内的总使用量
        """
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"quota:user:{user_id}:chars"
        
        # 使用INCRBY递增
        total = await self.redis.incrby(key, chars)
        
        # 首次设置时添加过期时间
        if total == chars:
            await self.redis.expire(key, window)
        
        return total
    
    async def get_user_quota_usage(self, user_id: str) -> int:
        """获取用户当前窗口使用量"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"quota:user:{user_id}:chars"
        value = await self.redis.get(key)
        
        return int(value) if value else 0
    
    # ============ 会话管理 ============
    
    async def set_session(
        self,
        session_id: str,
        data: Dict[str, Any],
        ttl: int = 3600
    ) -> bool:
        """
        设置会话数据
        
        Args:
            session_id: 会话ID
            data: 会话数据
            ttl: 过期时间（秒）
        """
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"session:{session_id}"
        value = json.dumps(data)
        
        await self.redis.setex(key, ttl, value)
        return True
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话数据"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"session:{session_id}"
        value = await self.redis.get(key)
        
        if not value:
            return None
        
        return json.loads(value)
    
    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        key = f"session:{session_id}"
        result = await self.redis.delete(key)
        return result > 0
    
    # ============ 缓存操作 ============
    
    async def cache_set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """通用缓存设置"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        if ttl:
            await self.redis.setex(key, ttl, value)
        else:
            await self.redis.set(key, value)
        
        return True
    
    async def cache_get(self, key: str) -> Optional[str]:
        """通用缓存获取"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        return await self.redis.get(key)
    
    async def cache_delete(self, key: str) -> bool:
        """通用缓存删除"""
        if not self.redis:
            raise RuntimeError("Redis未连接")
        
        result = await self.redis.delete(key)
        return result > 0


# 全局Redis客户端实例
redis_client = RedisClient()


# 便捷函数
async def get_redis() -> Redis:
    """
    FastAPI依赖注入：获取Redis连接
    
    使用示例:
        @app.get("/status")
        async def check_status(redis: Redis = Depends(get_redis)):
            await redis.set("test", "value")
    """
    if not redis_client.redis:
        await redis_client.connect()
    
    return redis_client.redis
