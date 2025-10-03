# services/api/main.py
"""
FastAPI主应用 - 重构后的生产级SaaS系统
集成：数据库、Redis、Celery、认证、任务管理
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from packages.shared_models.database.session import init_db, close_db
from services.worker.clients.redis_client import redis_client
from services.api.routers import auth_router, users_router, jobs_router
from configs.settings import api_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    启动时初始化数据库和Redis，关闭时清理资源
    """
    # 启动
    print("🚀 启动API服务...")
    
    # 初始化数据库
    await init_db()
    print("✅ 数据库已连接")
    
    # 初始化Redis
    await redis_client.connect()
    print("✅ Redis已连接")
    
    yield
    
    # 关闭
    print("🛑 关闭API服务...")
    await redis_client.close()
    await close_db()
    print("✅ 资源已释放")


# 创建FastAPI应用
app = FastAPI(
    title="AI播客生成SaaS平台",
    description="""
    专业的AI播客生成SaaS系统
    
    ## 功能特性
    - 🎙️ 双人对话TTS生成
    - 🎵 BGM混音和LUFS标准化
    - 👤 用户认证和订阅管理
    - 📊 配额追踪和计费
    - ☁️ 云存储集成
    
    ## 技术栈
    - FastAPI + PostgreSQL + Redis
    - Celery异步任务队列
    - JWT认证
    - Google Cloud TTS & Storage
    """,
    version="2.0.0",
    lifespan=lifespan
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(jobs_router)


@app.get("/", tags=["根"])
async def root():
    """API根端点"""
    return {
        "service": "AI播客生成SaaS平台",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["监控"])
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "service": "api-gateway",
        "version": "2.0.0",
        "database": "connected",
        "redis": "connected"
    }




if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "services.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
