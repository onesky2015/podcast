# 🚀 完整启动和检查指南

## 📍 重要：命令运行目录说明

### 项目根目录
```
D:\谷歌播客\postcast\podcast_saas_project
```

### 前端目录
```
D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
```

---

## ✅ 完整启动流程（3个终端）

### 终端1: 启动后端API

```powershell
# 【在项目根目录运行】
cd D:\谷歌播客\postcast\podcast_saas_project

# 激活虚拟环境
.venv312\Scripts\activate

# 启动API
uvicorn services.api.main:app --reload --port 8000
```

**成功标志**：看到以下输出
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
✅ 数据库已连接
✅ Redis已连接
INFO:     Application startup complete.
```

**验证**：打开浏览器访问
```
http://localhost:8000/docs
```
应该看到Swagger文档页面（像之前的截图）

---

### 终端2: 启动Celery Worker

```powershell
# 【在项目根目录运行】
cd D:\谷歌播客\postcast\podcast_saas_project

# 激活虚拟环境
.venv312\Scripts\activate

# 启动Worker
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

**成功标志**：看到以下输出
```
-------------- celery@YOUR-COMPUTER v5.x.x
--- ***** ----- 
[tasks]
  . services.worker.tasks.generate_podcast_task
  . services.worker.tasks.cleanup_expired_jobs

[INFO/MainProcess] Connected to redis://localhost:6379/0
[INFO/MainProcess] celery@YOUR-COMPUTER ready.
```

---

### 终端3: 启动前端

```powershell
# 【进入前端目录】
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app

# 启动前端（不需要激活虚拟环境，这是Node.js项目）
npm start
```

**成功标志**：看到以下输出
```
✔ Webpack compiled successfully in xxxms

  App running at:
  - Local:   http://localhost:8000/
  - Network: http://192.168.x.x:8000/
```

**⚠️ 注意**：前端也使用8000端口，这会和后端API冲突！

---

## 🔧 解决端口冲突

由于后端API和前端都使用8000端口，我们需要修改前端端口：

```powershell
# 【在前端目录】
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app

# 使用3000端口启动
npm start -- --port 3000
```

**现在访问**：
```
前端: http://localhost:3000
后端: http://localhost:8000
```

---

## 🔍 如何检查服务是否启动

### 方法1: 使用PowerShell命令

```powershell
# 检查所有正在运行的服务
Write-Host "=== 服务状态检查 ===" -ForegroundColor Green

# 检查后端API (Python进程，端口8000)
Write-Host "`n1. 后端API检查:" -ForegroundColor Yellow
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, State
if ($?) { Write-Host "  ✓ 后端API运行中 (端口8000)" -ForegroundColor Green } 
else { Write-Host "  ✗ 后端API未运行" -ForegroundColor Red }

# 检查前端 (Node进程，端口3000)
Write-Host "`n2. 前端服务检查:" -ForegroundColor Yellow
Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, State
if ($?) { Write-Host "  ✓ 前端服务运行中 (端口3000)" -ForegroundColor Green } 
else { Write-Host "  ✗ 前端服务未运行" -ForegroundColor Red }

# 检查Redis (端口6379)
Write-Host "`n3. Redis检查:" -ForegroundColor Yellow
Get-NetTCPConnection -LocalPort 6379 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, State
if ($?) { Write-Host "  ✓ Redis运行中 (端口6379)" -ForegroundColor Green } 
else { Write-Host "  ✗ Redis未运行" -ForegroundColor Red }

# 检查PostgreSQL (端口5432)
Write-Host "`n4. PostgreSQL检查:" -ForegroundColor Yellow
Get-NetTCPConnection -LocalPort 5432 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, State
if ($?) { Write-Host "  ✓ PostgreSQL运行中 (端口5432)" -ForegroundColor Green } 
else { Write-Host "  ✗ PostgreSQL未运行" -ForegroundColor Red }

Write-Host "`n=== 检查完成 ===" -ForegroundColor Green
```

### 方法2: 浏览器验证

1. **验证后端**：http://localhost:8000/docs
   - 应该看到Swagger API文档

2. **验证前端**：http://localhost:3000
   - 应该看到登录页面或首页

---

## 🎯 解决白屏问题

### 步骤1: 检查浏览器控制台

1. 打开浏览器访问：http://localhost:3000
2. 按 **F12** 打开开发者工具
3. 点击 **Console** 标签
4. 看看有什么红色错误信息

**常见错误和解决方案**：

#### 错误A: "Failed to compile" 或 "Module not found"
```
解决方案：重新安装依赖
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
npm install
npm start -- --port 3000
```

#### 错误B: "CORS错误" 或 "Access-Control-Allow-Origin"
```
解决方案：确保后端API正在运行
访问 http://localhost:8000/docs 验证
```

#### 错误C: 页面空白，Console没有错误
```
解决方案：清理缓存
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
Remove-Item -Recurse -Force .umi
Remove-Item -Recurse -Force node_modules/.cache
npm start -- --port 3000
```

---

### 步骤2: 访问正确的URL

确保您访问的是：

```
✅ http://localhost:3000/user/login      # 登录页
✅ http://localhost:3000/podcast/generate # 播客生成页
✅ http://localhost:3000/                # 首页（会跳转）
```

**不要访问**：
```
❌ http://localhost:8000/user/login  # 这是后端API，不是前端
❌ http://localhost:3000/home        # 这是模板默认页
```

---

## 📋 完整启动清单

按照以下顺序操作：

### □ 步骤1: 启动Docker服务（Redis和PostgreSQL）

```powershell
cd D:\谷歌播客\postcast\podcast_saas_project\deploy
docker-compose up -d
```

等待30秒让数据库启动完成

---

### □ 步骤2: 启动后端API（终端1）

```powershell
cd D:\谷歌播客\postcast\podcast_saas_project
.venv312\Scripts\activate
uvicorn services.api.main:app --reload --port 8000
```

**验证**：访问 http://localhost:8000/docs 看到Swagger页面

---

### □ 步骤3: 启动Celery Worker（终端2）

```powershell
cd D:\谷歌播客\postcast\podcast_saas_project
.venv312\Scripts\activate
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

**验证**：终端显示 "celery@YOUR-COMPUTER ready."

---

### □ 步骤4: 启动前端（终端3）

```powershell
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
npm start -- --port 3000
```

**验证**：终端显示 "Webpack compiled successfully"

---

### □ 步骤5: 访问前端

打开浏览器：http://localhost:3000/user/login

**应该看到**：
- 紫色渐变背景
- 登录/注册表单
- AI播客生成平台标题

---

## 🆘 如果仍然白屏

### 立即诊断命令

在**前端目录**运行：

```powershell
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app

# 检查文件是否存在
Write-Host "检查关键文件..." -ForegroundColor Yellow
@(
    "src/pages/User/Login/index.tsx",
    "src/pages/Podcast/Generate/index.tsx",
    "src/services/api.ts",
    "config/routes.ts"
) | ForEach-Object {
    if (Test-Path $_) {
        Write-Host "  ✓ $_" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $_ (缺失!)" -ForegroundColor Red
    }
}

# 检查npm启动日志
Write-Host "`n查看最近的错误..." -ForegroundColor Yellow
npm start -- --port 3000 2>&1 | Select-String -Pattern "error|Error|ERROR" | Select-Object -First 10
```

---

## 💡 快速重置（如果一切都不行）

```powershell
# 1. 停止所有服务（在每个终端按 Ctrl+C）

# 2. 清理前端
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
Remove-Item -Recurse -Force node_modules
Remove-Item -Recurse -Force .umi
Remove-Item -Force package-lock.json

# 3. 重新安装
npm install

# 4. 重新启动
npm start -- --port 3000
```

---

## 📞 需要提供的信息

如果仍然白屏，请提供：

1. **终端3的完整输出**（npm start的输出）
2. **浏览器控制台的截图**（F12 → Console标签）
3. **Network标签的截图**（F12 → Network标签，然后刷新页面）
4. **您访问的具体URL**

有了这些信息，我能精确找到问题！

---

## ✅ 成功的标志

当一切正常时，您应该看到：

**终端1（后端API）**：
```
INFO:     Application startup complete.
```

**终端2（Celery）**：
```
[INFO/MainProcess] celery@YOUR-COMPUTER ready.
```

**终端3（前端）**：
```
✔ Webpack compiled successfully
App running at:
  - Local:   http://localhost:3000/
```

**浏览器**：
- 访问 http://localhost:3000/user/login
- 看到紫色渐变背景的登录页面

---

**现在请按照这个指南一步步操作！** 🚀
