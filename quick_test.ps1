# 快速测试脚本 - AI播客SaaS系统
# 用于测试用户注册、登录和任务提交功能

Write-Host "==================================" -ForegroundColor Cyan
Write-Host "AI播客SaaS系统 - 快速功能测试" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# API基础URL
$API_BASE = "http://localhost:8000"

# 测试数据
$timestamp = Get-Date -Format "yyyyMMddHHmmss"
$testUsername = "testuser_$timestamp"
$testEmail = "test_${timestamp}@example.com"
$testPassword = "Test1234!"

Write-Host "测试配置:" -ForegroundColor Yellow
Write-Host "  用户名: $testUsername"
Write-Host "  邮箱: $testEmail"
Write-Host "  密码: $testPassword"
Write-Host ""

# 函数：检查API健康状态
function Test-APIHealth {
    Write-Host "1. 检查API服务健康状态..." -ForegroundColor Green
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/health" -Method Get
        Write-Host "   ✓ API服务正常运行" -ForegroundColor Green
        Write-Host "   - 状态: $($response.status)" -ForegroundColor Gray
        Write-Host "   - 数据库: $($response.database)" -ForegroundColor Gray
        Write-Host "   - Redis: $($response.redis)" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "   ✗ API服务不可用" -ForegroundColor Red
        Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host ""
        Write-Host "请确保API服务正在运行:" -ForegroundColor Yellow
        Write-Host "  python -m services.api.main" -ForegroundColor Gray
        return $false
    }
}

# 函数：测试用户注册
function Test-UserRegistration {
    Write-Host ""
    Write-Host "2. 测试用户注册..." -ForegroundColor Green
    
    $registerData = @{
        username = $testUsername
        email    = $testEmail
        password = $testPassword
    } | ConvertTo-Json
    
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/api/v1/auth/register" `
            -Method Post `
            -ContentType "application/json" `
            -Body $registerData
        
        Write-Host "   ✓ 用户注册成功" -ForegroundColor Green
        Write-Host "   - 用户ID: $($response.id)" -ForegroundColor Gray
        Write-Host "   - 用户名: $($response.username)" -ForegroundColor Gray
        Write-Host "   - 邮箱: $($response.email)" -ForegroundColor Gray
        return $true
    }
    catch {
    Write-Host "   ✗ 用户注册失败" -ForegroundColor Red
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) {
        try {
            $errObj = $_.ErrorDetails.Message | ConvertFrom-Json
            if ($errObj.detail) { Write-Host "   错误: $($errObj.detail)" -ForegroundColor Red }
            else { Write-Host "   错误: $($_.ErrorDetails.Message)" -ForegroundColor Red }
        } catch {
            Write-Host "   错误(非JSON): $($_.ErrorDetails.Message)" -ForegroundColor Red
        }
    } else {
        Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
    }
    return $false
}

}

# 函数：测试用户登录
function Test-UserLogin {
    Write-Host ""
    Write-Host "3. 测试用户登录..." -ForegroundColor Green

    # ✅ 建议：JSON 方式（email + password）
    $loginData = @{
        email    = $testEmail
        password = $testPassword
    } | ConvertTo-Json

    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/api/v1/auth/login" `
            -Method Post `
            -ContentType "application/json" `
            -Body $loginData

        Write-Host "   ✓ 用户登录成功" -ForegroundColor Green
        Write-Host "   - Access Token: $($response.access_token.Substring(0, 50))..." -ForegroundColor Gray
        Write-Host "   - Token类型: $($response.token_type)" -ForegroundColor Gray
        return $response.access_token
    }
    catch {
        Write-Host "   ✗ 用户登录失败" -ForegroundColor Red
        if ($_.ErrorDetails -and $_.ErrorDetails.Message) {
            try {
                $errObj = $_.ErrorDetails.Message | ConvertFrom-Json
                if ($errObj.detail) { Write-Host "   错误: $($errObj.detail)" -ForegroundColor Red }
                else { Write-Host "   错误: $($_.ErrorDetails.Message)" -ForegroundColor Red }
            } catch {
                Write-Host "   错误(非JSON): $($_.ErrorDetails.Message)" -ForegroundColor Red
            }
        } else {
            Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
        }
        return $null
    }
}


# 函数：测试获取用户信息
function Test-GetUserInfo {
    param($token)
    
    Write-Host ""
    Write-Host "4. 测试获取用户信息..." -ForegroundColor Green
    
    $headers = @{
        "Authorization" = "Bearer $token"
    }
    
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/api/v1/users/me" `
            -Method Get `
            -Headers $headers
        
        Write-Host "   ✓ 成功获取用户信息" -ForegroundColor Green
        Write-Host "   - 用户名: $($response.username)" -ForegroundColor Gray
        Write-Host "   - 邮箱: $($response.email)" -ForegroundColor Gray
        Write-Host "   - 激活状态: $($response.is_active)" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "   ✗ 获取用户信息失败" -ForegroundColor Red
        Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# 函数：测试任务提交
function Test-JobSubmission {
    param($token)
    
    Write-Host ""
    Write-Host "5. 测试播客生成任务提交..." -ForegroundColor Green
    
    $headers = @{
        "Authorization" = "Bearer $token"
        "Content-Type"  = "application/json"
    }
    
    $jobData = @{
    script      = @"
【主持人】大家好，欢迎来到AI播客测试节目。
【嘉宾】你好，很高兴来到这里。
【主持人】今天我们要讨论一个有趣的话题。
【嘉宾】是的，让我们开始吧。
"@
    speaker_map = @{
        "主持人" = "zh-CN-XiaoxiaoNeural"
        "嘉宾"  = "zh-CN-YunxiNeural"
    }
} | ConvertTo-Json -Depth 6

    
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/api/v1/jobs/generate" `
            -Method Post `
            -Headers $headers `
            -Body $jobData
        
        Write-Host "   ✓ 任务提交成功" -ForegroundColor Green
        Write-Host "   - Job ID: $($response.job_id)" -ForegroundColor Gray
        Write-Host "   - 状态: $($response.status)" -ForegroundColor Gray
        Write-Host "   - 进度: $($response.progress)%" -ForegroundColor Gray
        Write-Host "   - 消息: $($response.detail_message)" -ForegroundColor Gray
        
        return $response.job_id
    }
    catch {
        Write-Host "   ✗ 任务提交失败" -ForegroundColor Red
        if ($_.ErrorDetails) {
            $errorDetail = $_.ErrorDetails.Message | ConvertFrom-Json
            Write-Host "   错误: $($errorDetail.detail)" -ForegroundColor Red
        }
        else {
            Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
        }
        return $null
    }
}

# 函数：查询任务状态
function Test-JobStatus {
    param($token, $jobId)
    
    Write-Host ""
    Write-Host "6. 测试查询任务状态..." -ForegroundColor Green
    
    $headers = @{
        "Authorization" = "Bearer $token"
    }
    
    try {
        $response = Invoke-RestMethod -Uri "$API_BASE/api/v1/jobs/$jobId/status" `
            -Method Get `
            -Headers $headers
        
        Write-Host "   ✓ 成功查询任务状态" -ForegroundColor Green
        Write-Host "   - Job ID: $($response.job_id)" -ForegroundColor Gray
        Write-Host "   - 状态: $($response.status)" -ForegroundColor Gray
        Write-Host "   - 进度: $($response.progress)%" -ForegroundColor Gray
        Write-Host "   - 消息: $($response.detail_message)" -ForegroundColor Gray
        return $true
    }
    catch {
        Write-Host "   ✗ 查询任务状态失败" -ForegroundColor Red
        Write-Host "   错误: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

# 主测试流程
Write-Host "开始测试..." -ForegroundColor Cyan
Write-Host ""

# 1. 检查API健康状态
if (-not (Test-APIHealth)) {
    Write-Host ""
    Write-Host "测试中止：API服务不可用" -ForegroundColor Red
    exit 1
}

# 2. 测试用户注册
if (-not (Test-UserRegistration)) {
    Write-Host ""
    Write-Host "测试中止：用户注册失败" -ForegroundColor Red
    exit 1
}

# 3. 测试用户登录
$accessToken = Test-UserLogin
if (-not $accessToken) {
    Write-Host ""
    Write-Host "测试中止：用户登录失败" -ForegroundColor Red
    exit 1
}

# 4. 测试获取用户信息
if (-not (Test-GetUserInfo -token $accessToken)) {
    Write-Host ""
    Write-Host "警告：获取用户信息失败，但继续测试..." -ForegroundColor Yellow
}

# 5. 测试任务提交
$jobId = Test-JobSubmission -token $accessToken
if ($jobId) {
    # 6. 测试查询任务状态
    Start-Sleep -Seconds 2
    Test-JobStatus -token $accessToken -jobId $jobId
}

# 测试总结
Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "测试完成" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "测试账户信息（保存以便后续登录）：" -ForegroundColor Yellow
Write-Host "  用户名: $testUsername" -ForegroundColor Green
Write-Host "  邮箱: $testEmail" -ForegroundColor Green
Write-Host "  密码: $testPassword" -ForegroundColor Green
Write-Host ""

if ($jobId) {
    Write-Host "任务ID: $jobId" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "查看任务详情:" -ForegroundColor Yellow
    Write-Host "  curl -H 'Authorization: Bearer $($accessToken.Substring(0, 20))...' $API_BASE/api/v1/jobs/$jobId" -ForegroundColor Gray
    Write-Host ""
    Write-Host "注意：任务处理需要Celery Worker运行" -ForegroundColor Yellow
    Write-Host "启动Worker: celery -A services.worker.celery_app worker --loglevel=info -P solo" -ForegroundColor Gray
}

Write-Host ""
Write-Host "前端测试:" -ForegroundColor Yellow
Write-Host "1. 启动前端: cd services/frontend/zjw-app && npm start" -ForegroundColor Gray
Write-Host "2. 打开浏览器访问: http://localhost:8001  （或你的前端端口，如 3000）" -ForegroundColor Gray
Write-Host "3. 使用上面的账户信息登录" -ForegroundColor Gray
Write-Host ""

