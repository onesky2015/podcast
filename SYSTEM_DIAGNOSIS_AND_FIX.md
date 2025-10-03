# 🔧 AI播客SaaS系统 - 完整诊断与修复指南

## 📋 系统功能测试清单

### ✅ 测试1: 后端API基础功能
### ✅ 测试2: 用户注册功能
### ✅ 测试3: 用户登录功能
### ✅ 测试4: 播客任务提交功能
### ✅ 测试5: 任务状态查询功能

---

## 🚀 第一步：完整重启所有服务

### 终端1: 后端API
```powershell
# 停止当前进程（Ctrl+C），然后执行：
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
uvicorn services.api.main:app --reload --port 8000 --host 0.0.0.0
```

**预期输出**：
```
🚀 启动API服务...
✅ 数据库已连接
✅ Redis已连接
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 终端2: Celery Worker
```powershell
# 停止当前进程（Ctrl+C），然后执行：
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

**预期输出**：
```
[INFO/MainProcess] celery@YOUR-PC ready.
```

### 终端3: 前端
```powershell
# 停止当前进程（Ctrl+C），然后执行：
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
Remove-Item -Recurse -Force .umi -EA SilentlyContinue
$env:PORT=3000
npm start
```

**预期输出**：
```
✔ Webpack compiled successfully
App running at:
  - Local:   http://localhost:3000/
```

---

## 🧪 第二步：API功能测试脚本

### 创建测试脚本

复制以下内容到 PowerShell：

```powershell
# API测试脚本
$baseUrl = "http://localhost:8000"

Write-Host "`n=== 测试1: 检查API健康状态 ===" -ForegroundColor Cyan
try {
    $health = Invoke-RestMethod -Uri "$baseUrl/health" -Method Get
    Write-Host "✓ API健康检查成功" -ForegroundColor Green
    $health | ConvertTo-Json
} catch {
    Write-Host "✗ API健康检查失败: $_" -ForegroundColor Red
}

Write-Host "`n=== 测试2: 注册新用户 ===" -ForegroundColor Cyan
$registerData = @{
    email = "test$(Get-Random)@example.com"
    password = "Test123456"
} | ConvertTo-Json

try {
    $registerResult = Invoke-RestMethod -Uri "$baseUrl/api/v1/auth/register" -Method Post -Body $registerData -ContentType "application/json"
    Write-Host "✓ 用户注册成功" -ForegroundColor Green
    $global:testEmail = ($registerData | ConvertFrom-Json).email
    $global:testPassword = ($registerData | ConvertFrom-Json).password
    Write-Host "注册邮箱: $global:testEmail" -ForegroundColor Yellow
} catch {
    Write-Host "✗ 用户注册失败: $_" -ForegroundColor Red
    Write-Host "错误详情: $($_.Exception.Response)" -ForegroundColor Red
}

Write-Host "`n=== 测试3: 用户登录 ===" -ForegroundColor Cyan
$loginData = @{
    email = $global:testEmail
    password = $global:testPassword
} | ConvertTo-Json

try {
    $loginResult = Invoke-RestMethod -Uri "$baseUrl/api/v1/auth/login" -Method Post -Body $loginData -ContentType "application/json"
    Write-Host "✓ 用户登录成功" -ForegroundColor Green
    $global:accessToken = $loginResult.access_token
    Write-Host "Token: $($global:accessToken.Substring(0, 20))..." -ForegroundColor Yellow
} catch {
    Write-Host "✗ 用户登录失败: $_" -ForegroundColor Red
}

Write-Host "`n=== 测试4: 提交播客生成任务 ===" -ForegroundColor Cyan
$jobData = @{
    script = "A: 你好，欢迎来到我们的播客节目！`nB: 谢谢邀请，很高兴来到这里。"
    speaker_map = @{
        A = "zh-CN-YunxiNeural"
        B = "zh-CN-XiaoxiaoNeural"
    }
} | ConvertTo-Json

$headers = @{
    Authorization = "Bearer $global:accessToken"
}

try {
    $jobResult = Invoke-RestMethod -Uri "$baseUrl/api/v1/jobs/generate" -Method Post -Body $jobData -ContentType "application/json" -Headers $headers
    Write-Host "✓ 任务提交成功" -ForegroundColor Green
    $global:jobId = $jobResult.job_id
    Write-Host "任务ID: $global:jobId" -ForegroundColor Yellow
} catch {
    Write-Host "✗ 任务提交失败: $_" -ForegroundColor Red
}

Write-Host "`n=== 测试5: 查询任务状态 ===" -ForegroundColor Cyan
try {
    $statusResult = Invoke-RestMethod -Uri "$baseUrl/api/v1/jobs/$global:jobId/status" -Method Get -Headers $headers
    Write-Host "✓ 状态查询成功" -ForegroundColor Green
    $statusResult | ConvertTo-Json
} catch {
    Write-Host "✗ 状态查询失败: $_" -ForegroundColor Red
}

Write-Host "`n=== 所有测试完成 ===" -ForegroundColor Green
```

---

## 📊 第三步：诊断结果分析

### 如果测试1失败（API健康检查）

**问题**: 后端API没有启动或端口被占用

**解决**:
```powershell
# 检查8000端口
Get-NetTCPConnection -LocalPort 8000 -EA SilentlyContinue

# 如果被占用，停止进程
$proc = Get-NetTCPConnection -LocalPort 8000 -EA SilentlyContinue
if ($proc) {
    Stop-Process -Id $proc.OwningProcess -Force
}

# 重新启动后端
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
uvicorn services.api.main:app --reload --port 8000
```

### 如果测试2失败（用户注册）

**可能原因**:
1. 数据库未连接
2. 路由未正确配置
3. 数据模型错误

**解决**:
```powershell
# 检查数据库
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
python -c "from packages.shared_models.database.session import engine; import asyncio; asyncio.run(engine.connect())"
```

### 如果测试3失败（用户登录）

**可能原因**:
1. 密码哈希问题
2. JWT配置错误

**检查**:
访问 http://localhost:8000/docs 查看API文档

### 如果测试4失败（任务提交）

**可能原因**:
1. 认证Token无效
2. Redis未连接
3. Celery未运行

**解决**:
```powershell
# 检查Redis
redis-cli ping

# 检查Celery
# 查看终端2的输出
```

---

## 🔧 第四步：常见问题修复

### 问题1: CORS错误

**症状**: 浏览器Console显示 "Access-Control-Allow-Origin"

**已修复**: main.py中已配置CORS，重启后端即可

### 问题2: 404错误

**症状**: 找不到API端点

**检查**: 
```
http://localhost:8000/docs
```
确认所有路由都已注册

### 问题3: 401未授权

**症状**: 登录后仍然提示未授权

**原因**: Token未正确存储或发送

**检查浏览器localStorage**:
```javascript
// 在浏览器Console中执行
localStorage.getItem('access_token')
```

### 问题4: 500服务器错误

**检查**: 查看终端1（后端）的错误日志

---

## ✅ 第五步：完整功能验证清单

### 通过浏览器测试

1. **访问登录页**: http://localhost:3000/user/login
   - [ ] 页面正常显示
   - [ ] 没有Console错误
   
2. **测试注册**:
   - [ ] 输入邮箱和密码
   - [ ] 点击注册
   - [ ] 收到成功提示
   - [ ] 自动登录并跳转

3. **测试登录**:
   - [ ] 使用注册的账号登录
   - [ ] 成功获取Token
   - [ ] 跳转到播客生成页

4. **测试播客生成**:
   - [ ] 输入脚本内容
   - [ ] 选择说话人
   - [ ] 点击生成
   - [ ] 看到任务ID
   - [ ] 能查询任务状态

---

## 🎯 快速一键修复命令

如果所有测试都失败，执行完整重置：

```powershell
# 一键重置脚本
Write-Host "开始完整重置..." -ForegroundColor Yellow

# 停止所有相关进程
Write-Host "停止现有进程..." -ForegroundColor Cyan
Get-Process | Where-Object {$_.ProcessName -like "*python*" -or $_.ProcessName -like "*node*"} | Stop-Process -Force -EA SilentlyContinue

# 清理前端缓存
Write-Host "清理前端缓存..." -ForegroundColor Cyan
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
Remove-Item -Recurse -Force .umi -EA SilentlyContinue
Remove-Item -Recurse -Force node_modules\.cache -EA SilentlyContinue

# 重启Redis（如果需要）
Write-Host "检查Redis..." -ForegroundColor Cyan
try {
    redis-cli ping
    Write-Host "Redis正常运行" -ForegroundColor Green
} catch {
    Write-Host "Redis未运行，请手动启动" -ForegroundColor Red
}

# 重启PostgreSQL（如果需要）
Write-Host "检查PostgreSQL..." -ForegroundColor Cyan
if (Get-Service -Name postgresql* -EA SilentlyContinue) {
    Restart-Service -Name postgresql* -EA SilentlyContinue
    Write-Host "PostgreSQL已重启" -ForegroundColor Green
} else {
    Write-Host "PostgreSQL服务未找到，请手动检查" -ForegroundColor Yellow
}

Write-Host "`n重置完成！现在请：" -ForegroundColor Green
Write-Host "1. 打开3个终端" -ForegroundColor Yellow
Write-Host "2. 分别启动后端API、Celery Worker、前端" -ForegroundColor Yellow
Write-Host "3. 运行上面的测试脚本" -ForegroundColor Yellow
```

---

## 📞 获取详细错误信息

如果问题仍然存在，请提供：

1. **后端日志**（终端1的完整输出）
2. **浏览器Console错误**（F12 -> Console标签）
3. **浏览器Network错误**（F12 -> Network标签）
4. **测试脚本的输出**

这将帮助精确定位问题！

---

## 🎊 成功标志

当所有测试通过时，您应该看到：

```
✓ API健康检查成功
✓ 用户注册成功
✓ 用户登录成功  
✓ 任务提交成功
✓ 状态查询成功
```

**您的系统就完全正常了！** 🚀
