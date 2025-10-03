# 🚀 启动服务完整步骤

## 📋 前提条件

✅ Docker已启动（PostgreSQL + Redis）

---

## 🎯 总览：需要3个终端

| 终端 | 用途 | 目录 | 环境 |
|------|------|------|------|
| 1 | 后端API | 项目根目录 | Python虚拟环境 |
| 2 | Celery Worker | 项目根目录 | Python虚拟环境 |
| 3 | 前端 | zjw-app目录 | Node.js |

---

## 🖥️ 终端1：后端API

### 打开PowerShell，依次执行：

```powershell
# 1. 进入项目根目录
cd D:\谷歌播客\postcast\podcast_saas_project

# 2. 激活虚拟环境
.\.venv312\Scripts\Activate.ps1

# 3. 启动API
uvicorn services.api.main:app --reload --port 8000
```

### ✅ 成功标志：

```
INFO:     Application startup complete.
✅ 数据库已连接
✅ Redis已连接
```

### 验证：

浏览器打开 http://localhost:8000/docs

---

## 🖥️ 终端2：Celery Worker

### 打开新的PowerShell，依次执行：

```powershell
# 1. 进入项目根目录
cd D:\谷歌播客\postcast\podcast_saas_project

# 2. 激活虚拟环境
.\.venv312\Scripts\Activate.ps1

# 3. 启动Worker
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

### ✅ 成功标志：

```
[INFO/MainProcess] celery@YOUR-COMPUTER ready.
```

---

## 🖥️ 终端3：前端

### 打开新的PowerShell，依次执行：

```powershell
# 1. 进入前端目录
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app

# 2. 启动前端（使用3000端口避免冲突）
npm start -- --port 3000
```

### ✅ 成功标志：

```
✔ Webpack compiled successfully
App running at:
  - Local:   http://localhost:3000/
```

### 验证：

浏览器打开 http://localhost:3000/user/login

**应该看到紫色渐变背景的登录页面**

---

## 🔍 快速检查所有服务

复制粘贴运行这个命令：

```powershell
Write-Host "=== 服务状态 ===" -ForegroundColor Green
Write-Host "后端API (8000): " -NoNewline
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -EA SilentlyContinue) { Write-Host "✓ 运行中" -ForegroundColor Green } else { Write-Host "✗ 未运行" -ForegroundColor Red }
Write-Host "前端 (3000): " -NoNewline
if (Get-NetTCPConnection -LocalPort 3000 -State Listen -EA SilentlyContinue) { Write-Host "✓ 运行中" -ForegroundColor Green } else { Write-Host "✗ 未运行" -ForegroundColor Red }
Write-Host "Redis (6379): " -NoNewline
if (Get-NetTCPConnection -LocalPort 6379 -State Listen -EA SilentlyContinue) { Write-Host "✓ 运行中" -ForegroundColor Green } else { Write-Host "✗ 未运行" -ForegroundColor Red }
Write-Host "PostgreSQL (5432): " -NoNewline
if (Get-NetTCPConnection -LocalPort 5432 -State Listen -EA SilentlyContinue) { Write-Host "✓ 运行中" -ForegroundColor Green } else { Write-Host "✗ 未运行" -ForegroundColor Red }
```

---

## 🎯 访问地址

启动成功后访问：

| 服务 | 地址 | 说明 |
|------|------|------|
| 后端API文档 | http://localhost:8000/docs | Swagger文档 |
| 登录页面 | http://localhost:3000/user/login | 用户登录注册 |
| 播客生成 | http://localhost:3000/podcast/generate | 生成播客 |
| 首页 | http://localhost:3000/ | 自动跳转到生成页 |

---

## ⚠️ 常见问题

### 1. 虚拟环境激活失败

```powershell
# 执行权限策略设置
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
# 然后重新激活
.\.venv312\Scripts\Activate.ps1
```

### 2. 前端白屏

- 确保使用 3000 端口：`npm start -- --port 3000`
- 访问：http://localhost:3000/user/login
- 不要访问 8000 端口（那是后端API）

### 3. 端口被占用

```powershell
# 查看占用进程
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess
# 结束进程
Stop-Process -Id <进程ID>
```

---

## 🔄 停止服务

在每个终端按 `Ctrl+C` 停止服务

---

## 📝 快速复制命令

### 终端1（后端）
```
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
uvicorn services.api.main:app --reload --port 8000
```

### 终端2（Worker）
```
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

### 终端3（前端）
```
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
npm start -- --port 3000
```

---

**按顺序执行这3组命令，您的系统就会启动成功！** 🎉
