# SaaS播客生成系统 - 重构实施方案

## 执行摘要

根据规划文档要求，现有代码需要进行**大规模重构**以实现：
1. **异步高并发架构**：从同步阻塞向异步非阻塞转变
2. **数据持久化**：引入PostgreSQL + Redis双层存储
3. **任务队列解耦**：使用Celery实现真正的异步处理
4. **认证授权**：JWT + 订阅管理
5. **云原生部署**：Docker容器化 + 多阶段构建

## 当前架构分析

### 现有优势 ✅
- [x] 已采用Monorepo结构（/services, /packages）
- [x] 已使用FastAPI框架
- [x] 已实现数据契约共享（shared_models）
- [x] 核心TTS和音频处理逻辑完整

### 关键缺陷 ⚠️
- [ ] **无真实数据库**：使用内存字典TASK_STATUS_MOCK
- [ ] **无任务队列**：使用threading模拟Celery
- [ ] **无认证授权**：缺少JWT和用户管理
- [ ] **同步阻塞I/O**：未使用async数据库驱动
- [ ] **无云存储集成**：文件保存在本地/tmp
- [ ] **缺少配额管理**：无订阅和计费追踪

## 重构路线图（分阶段实施）

### 阶段1：数据层基础设施（估计2-3天）

#### 1.1 PostgreSQL数据库设计
```sql
-- 用户表
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 订阅表
CREATE TABLE subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    tier VARCHAR(50) NOT NULL, -- free/creator/pro/scale
    tts_quota_chars BIGINT DEFAULT 50000,
    tts_used_chars BIGINT DEFAULT 0,
    voice_clone_slots INT DEFAULT 0,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 任务表（持久化结果）
CREATE TABLE jobs (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    status VARCHAR(20) NOT NULL,
    result_url TEXT,
    duration_sec FLOAT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- 声音克隆表
CREATE TABLE voice_clones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    voice_name VARCHAR(100) NOT NULL,
    training_status VARCHAR(20),
    voice_id VARCHAR(255), -- 外部API返回的ID
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### 1.2 异步数据库驱动配置
- 安装：`asyncpg`, `SQLAlchemy[asyncio]`, `alembic`
- 创建异步数据库会话管理器
- 实现数据库迁移脚本

#### 1.3 Redis缓存层
- 任务瞬态状态存储（替换TASK_STATUS_MOCK）
- 会话管理
- 速率限制

### 阶段2：认证授权系统（估计1-2天）

#### 2.1 JWT认证
```python
# services/api/dependencies/auth.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user_id = payload.get("sub")
        # 从数据库查询用户
        user = await db.get(User, user_id)
        if not user or not user.is_active:
            raise HTTPException(status_code=401)
        return user
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401)
```

#### 2.2 订阅配额检查
```python
async def check_quota(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    subscription = await db.get_subscription(user.id)
    if subscription.tts_used_chars >= subscription.tts_quota_chars:
        raise HTTPException(
            status_code=402,
            detail="配额已用完，请升级订阅"
        )
    return subscription
```

### 阶段3：Celery任务队列（估计2-3天）

#### 3.1 Celery配置
```python
# services/worker/celery_app.py
from celery import Celery

celery_app = Celery(
    'podcast_worker',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/1'
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,
)
```

#### 3.2 重构Worker任务
- 移除threading模拟
- 使用@celery_app.task装饰器
- 实现任务重试机制
- 添加任务超时控制

#### 3.3 Redis状态管理
```python
# 替换 TASK_STATUS_MOCK
async def update_job_status(job_id: str, status: str, progress: float):
    await redis_client.hset(
        f"job:{job_id}:status",
        mapping={
            "status": status,
            "progress": progress,
            "updated_at": datetime.utcnow().isoformat()
        }
    )
    await redis_client.expire(f"job:{job_id}:status", 86400)  # 24小时过期
```

### 阶段4：API服务异步化（估计2天）

#### 4.1 异步端点重构
```python
@app.post("/api/v1/podcast/generate", status_code=202)
async def submit_podcast_job(
    submission: JobSubmission,
    user: User = Depends(get_current_user),
    quota: Subscription = Depends(check_quota),
    db: AsyncSession = Depends(get_db)
):
    job_id = str(uuid4())
    
    # 1. 数据库记录任务
    job = Job(id=job_id, user_id=user.id, status="pending")
    db.add(job)
    await db.commit()
    
    # 2. Redis初始状态
    await update_job_status(job_id, "pending", 0.0)
    
    # 3. Celery入队（真正异步）
    from services.worker.tasks import generate_podcast_task
    generate_podcast_task.delay(
        job_id=job_id,
        script=submission.script,
        speaker_map=submission.speaker_map,
        config=submission.config.dict() if submission.config else None
    )
    
    return JobStatusResponse(job_id=job_id, status="pending")
```

#### 4.2 状态查询优化
```python
@app.get("/api/v1/tasks/{job_id}/status")
async def get_job_status(job_id: str):
    # 从Redis读取瞬态状态（高速）
    status_data = await redis_client.hgetall(f"job:{job_id}:status")
    if not status_data:
        raise HTTPException(404, "任务不存在")
    
    return JobStatusResponse(
        job_id=job_id,
        status=status_data["status"],
        progress=float(status_data["progress"]),
        detail_message=status_data.get("detail_message", "")
    )
```

#### 4.3 结果检索端点
```python
@app.get("/api/v1/tasks/{job_id}")
async def get_job_result(
    job_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 从PostgreSQL读取持久化结果
    job = await db.get(Job, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(404)
    
    return JobResultResponse(
        job_id=job_id,
        status=job.status,
        result_url=job.result_url,
        duration_sec=job.duration_sec,
        created_at=job.created_at
    )
```

### 阶段5：云存储集成（估计1天）

#### 5.1 Google Cloud Storage
```python
# services/worker/clients/gcs_client.py
from google.cloud import storage

class GCSClient:
    def __init__(self, bucket_name: str):
        self.client = storage.Client()
        self.bucket = self.client.bucket(bucket_name)
    
    def upload_file(self, local_path: Path, blob_name: str) -> str:
        blob = self.bucket.blob(blob_name)
        blob.upload_from_filename(str(local_path))
        return blob.public_url
```

#### 5.2 Worker集成
```python
# 任务完成后上传
gcs_client = GCSClient(api_settings.GCS_BUCKET_NAME)
result_url = gcs_client.upload_file(
    mp3_out_path,
    f"podcasts/{job_id}/final.mp3"
)

# 更新数据库
await db.execute(
    update(Job)
    .where(Job.id == job_id)
    .values(result_url=result_url, status="complete")
)
```

### 阶段6：容器化部署（估计1-2天）

#### 6.1 多阶段Dockerfile
```dockerfile
# deploy/Dockerfile.worker
FROM python:3.11-slim as builder
RUN apt-get update && apt-get install -y ffmpeg
COPY requirements/common.txt requirements/worker.txt ./
RUN pip install --no-cache-dir -r worker.txt

FROM python:3.11-slim
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/bin/ffmpeg /usr/bin/ffmpeg
COPY services/worker /app/services/worker
COPY packages /app/packages
WORKDIR /app
CMD ["celery", "-A", "services.worker.celery_app", "worker", "--loglevel=info"]
```

#### 6.2 Docker Compose编排
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: podcast_saas
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pg_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  
  api:
    build:
      context: .
      dockerfile: deploy/Dockerfile.api
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
    environment:
      DATABASE_URL: postgresql+asyncpg://...
      REDIS_HOST: redis
  
  worker:
    build:
      context: .
      dockerfile: deploy/Dockerfile.worker
    depends_on:
      - postgres
      - redis
    environment:
      CELERY_BROKER_URL: redis://redis:6379/0

volumes:
  pg_data:
```

## 新增文件结构

```
podcast_saas_project/
├── alembic/                    # 数据库迁移
│   ├── versions/
│   └── env.py
├── services/
│   ├── api/
│   │   ├── dependencies/
│   │   │   ├── auth.py         # JWT认证依赖
│   │   │   └── database.py     # 异步DB会话
│   │   ├── routers/
│   │   │   ├── auth.py         # 登录/注册端点
│   │   │   ├── jobs.py         # 任务管理端点
│   │   │   └── users.py        # 用户管理端点
│   │   └── main.py
│   └── worker/
│       ├── celery_app.py       # Celery配置
│       ├── clients/
│       │   ├── gcs_client.py   # 云存储客户端
│       │   └── redis_client.py # Redis客户端
│       └── tasks.py            # Celery任务定义
├── packages/
│   └── shared_models/
│       ├── database/
│       │   └── models.py       # SQLAlchemy模型
│       └── schemas/
│           ├── auth.py         # 认证相关Schema
│           └── user.py         # 用户相关Schema
├── deploy/
│   ├── Dockerfile.api
│   ├── Dockerfile.worker
│   └── docker-compose.yml
└── requirements/
    ├── common.txt
    ├── api.txt
    ├── worker.txt
    └── dev.txt
```

## 依赖包更新

### requirements/common.txt
```txt
pydantic==2.5.0
pydantic-settings==2.1.0
```

### requirements/api.txt
```txt
-r common.txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
sqlalchemy[asyncio]==2.0.25
asyncpg==0.29.0
redis[hiredis]==5.0.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
```

### requirements/worker.txt
```txt
-r common.txt
celery==5.3.4
redis==5.0.1
google-cloud-storage==2.14.0
google-generativeai==0.3.2
pydub==0.25.1
```

## 估计工作量总结

| 阶段 | 任务 | 工作量 | 优先级 |
|-----|------|-------|-------|
| 1 | 数据库设计与迁移 | 2-3天 | P0 |
| 2 | 认证授权系统 | 1-2天 | P0 |
| 3 | Celery任务队列 | 2-3天 | P0 |
| 4 | API异步化重构 | 2天 | P0 |
| 5 | 云存储集成 | 1天 | P1 |
| 6 | 容器化部署 | 1-2天 | P1 |
| **总计** | | **9-13天** | |

## 风险评估

### 高风险项
1. **数据库迁移复杂度**：需要仔细设计Schema避免后续重构
2. **Celery配置**：消息代理和结果后端的正确配置至关重要
3. **异步I/O**：所有数据库操作必须使用await，否则会阻塞事件循环

### 缓解策略
1. 使用Alembic进行版本化数据库迁移
2. 先在本地Docker环境充分测试Celery
3. 严格代码审查，确保所有I/O操作都是异步的

## 下一步行动

建议按以下顺序启动重构：
1. ✅ 创建数据库Schema和迁移脚本
2. ✅ 配置Redis和异步数据库连接
3. ✅ 实现JWT认证系统
4. ✅ 集成Celery替换threading
5. ✅ 重构API端点为异步
6. ✅ 添加云存储支持
7. ✅ 完善Docker部署配置
