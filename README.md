# 🎙️ AI播客生成SaaS系统 - 完整部署指南

## 📋 项目概述

这是一个基于微服务架构的专业级AI播客生成SaaS平台，实现了从同步脚本到异步分布式系统的完整重构。

### ✨ 核心特性

- 🎯 **双人对话TTS**: 使用Google Gemini 2.0实现自然对话
- 🎵 **专业音频**: LUFS标准化(-16 LUFS)、BGM混音、淡入淡出
- 👤 **用户系统**: JWT认证、订阅管理、配额追踪
- ⚡ **异步架构**: FastAPI + Celery + Redis实现高并发
- ☁️ **云存储**: GCS集成，自动上传结果
- 🐳 **容器化**: 完整Docker部署方案

### 🏗️ 技术栈

```
前端可选: React/Vue (未包含)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
API网关: FastAPI (异步Python 3.11)
认证: JWT + BCrypt密码哈希
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
任务队列: Celery + Redis
Worker: 异步任务处理 + FFmpeg
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
数据库: PostgreSQL (异步asyncpg)
缓存: Redis (任务状态、会话)
存储: Google Cloud Storage
AI: Google Gemini 2.0 Flash
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
部署: Docker + Docker Compose
迁移: Alembic
```

## 🚀 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- Google Cloud账号（用于GCS和Gemini API）

### 1. 克隆并配置

```bash
# 克隆仓库
cd podcast_saas_project

# 创建环境变量文件
cp .env.example .env

# 编辑配置
nano .env
```

### 2. 环境变量配置

在`.env`文件中设置：

```bash
# 数据库
DB_PASSWORD=your-secure-password

# JWT密钥（必须修改！）
SECRET_KEY=your-super-secret-jwt-key-min-32-chars

# Google Cloud配置
GEMINI_API_KEY=your-gemini-api-key
GCS_BUCKET_NAME=your-bucket-name
GCS_PROJECT_ID=your-project-id
GCS_CREDENTIALS_PATH=/path/to/service-account.json
```

### 3. 一键启动

```bash
cd deploy
docker-compose up -d
```

### 4. 数据库迁移

```bash
# 进入API容器
docker exec -it podcast-api bash

# 运行迁移
alembic upgrade head

# 退出容器
exit
```

### 5. 访问服务

- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **API根**: http://localhost:8000/

## 📖 API使用指南

### 1. 用户注册

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepass123"
  }'
```

响应:
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "is_active": true,
  "created_at": "2025-01-01T00:00:00"
}
```

### 2. 用户登录

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepass123"
  }'
```

响应:
```json
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### 3. 提交播客生成任务

```bash
curl -X POST http://localhost:8000/api/v1/jobs/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{
    "script": "小星：大家好！\n深蓝：欢迎收听本期节目。",
    "speaker_map": {
      "小星": "zephyr",
      "深蓝": "puck"
    }
  }'
```

响应 (202 Accepted):
```json
{
  "job_id": "job-uuid",
  "status": "pending",
  "progress": 0.0,
  "detail_message": "任务已提交到队列"
}
```

### 4. 查询任务状态（轮询）

```bash
curl -X GET http://localhost:8000/api/v1/jobs/job-uuid/status \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

响应:
```json
{
  "job_id": "job-uuid",
  "status": "processing",
  "progress": 45.5,
  "detail_message": "生成音频片段 3/10..."
}
```

状态值:
- `pending`: 排队中
- `processing`: 处理中
- `complete`: 完成
- `failed`: 失败

### 5. 获取最终结果

```bash
curl -X GET http://localhost:8000/api/v1/jobs/job-uuid \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

响应 (完成时):
```json
{
  "job_id": "job-uuid",
  "status": "complete",
  "result_url": "https://storage.googleapis.com/.../final.mp3",
  "duration_sec": 125.5,
  "created_at": "2025-01-01T00:00:00"
}
```

### 6. 查看配额

```bash
curl -X GET http://localhost:8000/api/v1/users/me/quota \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

响应:
```json
{
  "tts_quota_chars": 50000,
  "tts_used_chars": 1234,
  "quota_remaining": 48766,
  "quota_percentage_used": 2.47,
  "tier": "free"
}
```

## 🎯 订阅层级

| 层级 | 月费 | TTS字符配额 | 专业声音克隆 | 高级音色 |
|------|------|-------------|--------------|----------|
| Free | $0 | 50,000 (约5分钟) | ❌ | ❌ |
| Creator | $49 | 500,000 (约50分钟) | 1个快速克隆 | ✅ |
| Pro | $99 | 2,000,000 (约200分钟) | 1个专业克隆 | ✅ |
| Scale | $330 | 10,000,000 (约1000分钟) | 3个专业克隆 | ✅ |

## 🔧 开发指南

### 本地开发环境

```bash
# 1. 安装Python依赖
pip install -r requirements/api.txt
pip install -r requirements/worker.txt

# 2. 启动PostgreSQL和Redis
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:15
docker run -d -p 6379:6379 redis:7-alpine

# 3. 运行数据库迁移
alembic upgrade head

# 4. 启动API服务
uvicorn services.api.main:app --reload --port 8000

# 5. 启动Celery Worker (新终端)
celery -A services.worker.celery_app worker --loglevel=info
```

### 目录结构

```
podcast_saas_project/
├── packages/shared_models/     # 共享数据模型
│   ├── database/               # ORM模型和会话
│   └── schemas/                # Pydantic Schema
├── services/
│   ├── api/                    # FastAPI服务
│   │   ├── routers/            # API路由
│   │   ├── dependencies/       # 依赖注入
│   │   └── utils/              # 工具函数
│   └── worker/                 # Celery Worker
│       ├── clients/            # 外部客户端(Redis, GCS)
│       └── tasks.py            # 任务定义
├── configs/                    # 配置文件
├── deploy/                     # Docker配置
├── alembic/                    # 数据库迁移
├── requirements/               # 依赖管理
└── assets/                     # 静态资源(BGM, SFX)
```

### 创建数据库迁移

```bash
# 自动生成迁移
alembic revision --autogenerate -m "描述变更"

# 应用迁移
alembic upgrade head

# 回滚迁移
alembic downgrade -1
```

## 🐛 故障排除

### 问题1: 数据库连接失败

```bash
# 检查PostgreSQL状态
docker logs podcast-postgres

# 测试连接
docker exec podcast-api python -c "from packages.shared_models.database.session import engine; print('DB OK')"
```

### 问题2: Celery Worker无法启动

```bash
# 查看Worker日志
docker logs podcast-worker

# 确认Redis连接
docker exec podcast-worker redis-cli -h redis ping
```

### 问题3: FFmpeg未找到

确保使用了正确的Dockerfile.worker（已包含FFmpeg安装）。

### 问题4: GCS上传失败

检查：
1. 服务账号JSON文件路径正确
2. 存储桶名称正确
3. 服务账号有写权限

## 📊 监控和日志

### 查看服务日志

```bash
# API日志
docker logs -f podcast-api

# Worker日志
docker logs -f podcast-worker

# PostgreSQL日志
docker logs -f podcast-postgres
```

### 监控Celery任务

```bash
# Flower (Celery监控工具)
pip install flower
celery -A services.worker.celery_app flower --port=5555
```

访问: http://localhost:5555

## 🚢 生产部署建议

### 1. 安全加固

- 修改所有默认密码
- 使用强JWT密钥
- 限制CORS origins
- 启用HTTPS
- 使用环境变量管理密钥

### 2. 性能优化

- 使用生产级ASGI服务器（Gunicorn + Uvicorn workers）
- 配置PostgreSQL连接池
- Redis持久化配置
- Worker并发数根据CPU调整

### 3. 高可用

- API和Worker横向扩展
- PostgreSQL主从复制
- Redis Sentinel/Cluster
- 负载均衡器（Nginx/Traefik）

### 4. 备份策略

```bash
# 数据库备份
docker exec podcast-postgres pg_dump -U postgres podcast_saas > backup.sql

# 恢复
docker exec -i podcast-postgres psql -U postgres podcast_saas < backup.sql
```

## 📝 维护任务

### 清理过期任务

Celery Beat会自动运行清理任务（每24小时）：

```python
# 手动触发清理
from services.worker.tasks import cleanup_expired_jobs
cleanup_expired_jobs.delay()
```

### 更新依赖

```bash
pip list --outdated
pip install --upgrade package-name
pip freeze > requirements/api.txt
```

## 🤝 贡献指南

1. Fork项目
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 开启Pull Request

## 📄 许可证

MIT License

## 📞 支持

- 📧 Email: support@podcast-saas.com
- 📖 文档: https://docs.podcast-saas.com
- 🐛 Issues: https://github.com/yourrepo/issues

---

**构建于**: FastAPI + PostgreSQL + Redis + Celery + Google Cloud
**版本**: 2.0.0
**最后更新**: 2025-01-01
