# 🧪 本地运行和测试完整指南

## 问题1: 是否需要选择Python虚拟环境？

### ✅ 答案：强烈推荐使用虚拟环境

**原因**：
1. ✅ **隔离依赖** - 避免与系统Python包冲突
2. ✅ **版本管理** - 精确控制包版本
3. ✅ **消除警告** - 解决VSCode的39个导入错误
4. ✅ **团队协作** - 确保环境一致性

---

## 📋 完整本地运行步骤

### 第1步：创建并配置虚拟环境 ⭐

#### Windows系统

```bash
# 1. 打开PowerShell或CMD，进入项目目录
cd d:\谷歌播客\postcast\podcast_saas_project

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
venv\Scripts\activate

# 4. 升级pip（可选但推荐）
python -m pip install --upgrade pip

# 5. 安装所有依赖
pip install -r requirements/api.txt
pip install -r requirements/worker.txt

# 看到 (venv) 前缀表示虚拟环境已激活 ✅
```

#### macOS/Linux系统

```bash
# 1. 进入项目目录
cd /path/to/podcast_saas_project

# 2. 创建虚拟环境
python3 -m venv venv

# 3. 激活虚拟环境
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements/api.txt -r requirements/worker.txt
```

### 第2步：配置VSCode使用虚拟环境 ⭐

#### 方法A: 通过命令面板（推荐）

1. 按 `Ctrl+Shift+P` (Windows) 或 `Cmd+Shift+P` (macOS)
2. 输入：`Python: Select Interpreter`
3. 选择：`.\venv\Scripts\python.exe` (Windows) 或 `./venv/bin/python` (macOS/Linux)
4. 看到状态栏显示 `Python 3.x.x ('venv')` ✅

#### 方法B: 手动配置

创建或编辑 `.vscode/settings.json`：

```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/venv/Scripts/python.exe",
    "python.terminal.activateEnvironment": true
}
```

### 第3步：验证环境配置

```bash
# 确保虚拟环境已激活（看到 (venv) 前缀）
(venv) > python --version
# 应显示: Python 3.11.x

# 验证关键包已安装
(venv) > python -c "import fastapi, sqlalchemy, redis, celery; print('✅ 所有依赖已安装')"
# 应显示: ✅ 所有依赖已安装

# 查看已安装的包
(venv) > pip list
```

---

## 问题2: 如何在本地运行检验最终成果？

## 🚀 方案A：完整本地运行（推荐用于开发）

### 准备工作

1. **启动PostgreSQL和Redis**

```bash
# 使用Docker快速启动（推荐）
docker run -d --name postgres-local -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=podcast_saas postgres:15
docker run -d --name redis-local -p 6379:6379 redis:7-alpine

# 或安装本地服务
# Windows: 使用官方安装包
# macOS: brew install postgresql redis
# Linux: sudo apt-get install postgresql redis-server
```

2. **配置环境变量**

编辑 `.env` 文件（如果不存在则创建）：

```bash
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/podcast_saas
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=podcast_saas

# Redis配置
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Celery配置
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1

# JWT密钥（必须修改！）
SECRET_KEY=your-super-secret-jwt-key-at-least-32-characters-long

# Google API密钥（必需）
GEMINI_API_KEY=your-gemini-api-key-here

# GCS配置（可选，用于文件上传）
GCS_BUCKET_NAME=your-bucket-name
GCS_PROJECT_ID=your-project-id
GCS_CREDENTIALS_PATH=path/to/service-account.json
```

3. **运行数据库迁移**

```bash
# 确保虚拟环境已激活
(venv) > alembic upgrade head
# 应看到: INFO  [alembic.runtime.migration] Running upgrade ... -> ...
```

### 运行服务

#### 终端1: 启动API服务

```bash
# 激活虚拟环境
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 启动FastAPI服务器
uvicorn services.api.main:app --reload --port 8000

# 看到以下输出表示成功：
# 🚀 启动API服务...
# ✅ 数据库已连接
# ✅ Redis已连接
# INFO:     Uvicorn running on http://127.0.0.1:8000
```

#### 终端2: 启动Celery Worker

```bash
# 新开一个终端，激活虚拟环境
venv\Scripts\activate

# 启动Celery Worker
celery -A services.worker.celery_app worker --loglevel=info --pool=solo

# Windows特别说明：需要使用 --pool=solo
# macOS/Linux：可以省略 --pool=solo

# 看到以下输出表示成功：
# [tasks]
#   . services.worker.tasks.generate_podcast_task
#   . services.worker.tasks.cleanup_expired_jobs
# [2025-01-01 12:00:00,000: INFO/MainProcess] Connected to redis://localhost:6379/0
```

#### 终端3: （可选）启动Celery Beat定时任务

```bash
# 新开终端，激活虚拟环境
venv\Scripts\activate

# 启动Beat
celery -A services.worker.celery_app beat --loglevel=info
```

---

## 🧪 测试完整流程

### 方法1: 使用Swagger UI（最简单）

1. **打开浏览器访问**: http://localhost:8000/docs

2. **测试流程**：

   **步骤1: 注册用户**
   - 找到 `POST /api/v1/auth/register`
   - 点击 "Try it out"
   - 输入：
     ```json
     {
       "email": "test@example.com",
       "password": "password123"
     }
     ```
   - 点击 "Execute"
   - 应返回 201 Created ✅

   **步骤2: 登录获取Token**
   - 找到 `POST /api/v1/auth/login`
   - 输入相同的邮箱密码
   - 复制返回的 `access_token` ✅

   **步骤3: 授权**
   - 点击页面右上角的 `Authorize` 按钮
   - 输入：`Bearer YOUR_ACCESS_TOKEN`
   - 点击 "Authorize" ✅

   **步骤4: 提交播客生成任务**
   - 找到 `POST /api/v1/jobs/generate`
   - 输入：
     ```json
     {
       "script": "小星：大家好，欢迎收听本期节目。\n深蓝：今天我们来聊聊AI技术。",
       "speaker_map": {
         "小星": "zephyr",
         "深蓝": "puck"
       }
     }
     ```
   - 点击 "Execute"
   - 应返回 202 Accepted，包含 `job_id` ✅

   **步骤5: 查询任务状态**
   - 找到 `GET /api/v1/jobs/{job_id}/status`
   - 输入刚才获得的 `job_id`
   - 点击 "Execute"
   - 查看 `status` 和 `progress` ✅
   - 多次执行，观察进度变化

   **步骤6: 获取最终结果**
   - 找到 `GET /api/v1/jobs/{job_id}`
   - 输入 `job_id`
   - 当 `status` 为 `complete` 时
   - 查看 `result_url` 字段
   - 复制URL下载MP3文件 ✅

### 方法2: 使用curl命令

```bash
# 1. 注册用户
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# 2. 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'

# 复制返回的access_token，替换下面的YOUR_TOKEN

# 3. 提交任务
curl -X POST http://localhost:8000/api/v1/jobs/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"script":"小星：你好\n深蓝：你好","speaker_map":{"小星":"zephyr","深蓝":"puck"}}'

# 复制返回的job_id，替换下面的JOB_ID

# 4. 查询状态
curl -X GET http://localhost:8000/api/v1/jobs/JOB_ID/status \
  -H "Authorization: Bearer YOUR_TOKEN"

# 5. 获取结果
curl -X GET http://localhost:8000/api/v1/jobs/JOB_ID \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 方法3: 使用Python脚本

创建 `test_api.py`：

```python
import requests
import time

BASE_URL = "http://localhost:8000"

# 1. 注册
response = requests.post(f"{BASE_URL}/api/v1/auth/register", json={
    "email": "test@example.com",
    "password": "password123"
})
print(f"✅ 注册: {response.status_code}")

# 2. 登录
response = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
    "email": "test@example.com",
    "password": "password123"
})
token = response.json()["access_token"]
print(f"✅ 登录成功，Token: {token[:20]}...")

headers = {"Authorization": f"Bearer {token}"}

# 3. 提交任务
response = requests.post(f"{BASE_URL}/api/v1/jobs/generate", 
    headers=headers,
    json={
        "script": "小星：你好\n深蓝：你好",
        "speaker_map": {"小星": "zephyr", "深蓝": "puck"}
    }
)
job_id = response.json()["job_id"]
print(f"✅ 任务提交: {job_id}")

# 4. 轮询状态
while True:
    response = requests.get(f"{BASE_URL}/api/v1/jobs/{job_id}/status", headers=headers)
    data = response.json()
    print(f"📊 状态: {data['status']} | 进度: {data['progress']:.1f}%")
    
    if data["status"] in ["complete", "failed"]:
        break
    time.sleep(2)

# 5. 获取结果
response = requests.get(f"{BASE_URL}/api/v1/jobs/{job_id}", headers=headers)
result = response.json()
print(f"🎉 完成！下载地址: {result.get('result_url', 'N/A')}")
```

运行：
```bash
(venv) > python test_api.py
```

---

## 🚢 方案B：使用Docker Compose（推荐用于部署测试）

### 一键启动所有服务

```bash
# 1. 配置环境变量
# 编辑 .env 文件（在项目根目录）

# 2. 启动所有服务
cd deploy
docker-compose up -d

# 3. 查看服务状态
docker-compose ps

# 应看到4个服务运行中：
# podcast-postgres   Up
# podcast-redis      Up
# podcast-api        Up
# podcast-worker     Up

# 4. 查看日志
docker-compose logs -f api
docker-compose logs -f worker

# 5. 运行数据库迁移
docker exec -it podcast-api alembic upgrade head

# 6. 访问API
# 浏览器打开: http://localhost:8000/docs
```

### 测试Docker部署

```bash
# 健康检查
curl http://localhost:8000/health

# 使用Swagger UI测试
open http://localhost:8000/docs
```

### 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷
docker-compose down -v
```

---

## ✅ 验证清单

运行以下检查确保一切正常：

### 基础检查

- [ ] Python版本 ≥ 3.11: `python --version`
- [ ] 虚拟环境已激活: 看到 `(venv)` 前缀
- [ ] 依赖已安装: `pip list | grep fastapi`
- [ ] PostgreSQL运行中: 端口5432
- [ ] Redis运行中: 端口6379

### 服务检查

- [ ] API启动成功: http://localhost:8000/health 返回200
- [ ] Swagger UI可访问: http://localhost:8000/docs
- [ ] Celery Worker运行中: 看到任务列表
- [ ] 数据库迁移完成: `alembic current`

### 功能检查

- [ ] 用户注册成功
- [ ] 用户登录获取Token
- [ ] JWT认证工作正常
- [ ] 任务提交返回job_id
- [ ] 状态查询返回进度
- [ ] 任务完成后返回result_url

---

## 🐛 常见问题

### 问题1: 虚拟环境激活失败

```bash
# Windows PowerShell可能需要设置执行策略
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 然后重新激活
venv\Scripts\activate
```

### 问题2: 端口被占用

```bash
# 查看端口占用（Windows）
netstat -ano | findstr :8000

# 查看端口占用（macOS/Linux）
lsof -i :8000

# 结束进程或更换端口
uvicorn services.api.main:app --port 8001
```

### 问题3: 数据库连接失败

```bash
# 检查PostgreSQL是否运行
docker ps | grep postgres

# 测试连接
python -c "import asyncpg; print('OK')"
```

### 问题4: Celery Worker无法启动

```bash
# Windows用户必须使用 --pool=solo
celery -A services.worker.celery_app worker --loglevel=info --pool=solo

# 检查Redis连接
redis-cli ping
```

---

## 📊 性能监控

### 使用Flower监控Celery

```bash
# 安装Flower
pip install flower

# 启动Flower
celery -A services.worker.celery_app flower --port=5555

# 访问: http://localhost:5555
```

### 查看日志

```bash
# API日志（开发模式自动输出）
# 在运行uvicorn的终端查看

# Worker日志
# 在运行celery的终端查看

# Docker日志
docker logs -f podcast-api
docker logs -f podcast-worker
```

---

## 🎊 恭喜！

如果以上步骤都成功了，您已经完成了：

✅ 虚拟环境配置
✅ 本地服务运行
✅ 完整功能测试
✅ 生产部署验证

您的AI播客生成SaaS系统已经完全就绪！🎙️
