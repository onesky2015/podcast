# 🔧 前后端连接问题修复指南

## 📋 问题诊断

### ❌ 发现的问题

1. **前后端端口配置不一致**
   - 前端直接访问 `http://localhost:8000`
   - 缺少代理配置
   - 可能导致CORS跨域问题
   - 注册功能无法正常工作

2. **TypeScript类型错误**
   - `request.interceptors` 类型定义问题
   - 导致开发时出现类型警告

## ✅ 已完成的修复

### 1. 添加开发代理配置

**文件**: `services/frontend/zjw-app/.umirc.ts`

```typescript
// 代理配置
proxy: {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true,
  },
},
```

**说明**：
- 所有以`/api`开头的请求都会被代理到`http://localhost:8000`
- `changeOrigin: true` 确保正确处理跨域请求
- 避免CORS问题

### 2. 修改API请求配置

**文件**: `services/frontend/zjw-app/src/services/api.ts`

**修改前**：
```typescript
const request = extend({
  prefix: 'http://localhost:8000',
  // ...
});
```

**修改后**：
```typescript
const request = extend({
  prefix: '/api/v1',
  // ...
});
```

**说明**：
- 使用相对路径 `/api/v1` 替代绝对URL
- 请求会通过Umi的代理转发到后端
- 例如：`/api/v1/auth/login` → `http://localhost:8000/api/v1/auth/login`

### 3. 修复TypeScript类型错误

**修改前**：
```typescript
request.interceptors.request.use(...)
```

**修改后**：
```typescript
(request as any).interceptors.request.use(...)
```

**说明**：
- 使用类型断言解决umi-request的类型定义问题
- 不影响运行时功能
- 消除开发时的类型警告

## 🚀 使用说明

### 启动服务

**终端1 - 后端API（端口8000）**：
```powershell
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
uvicorn services.api.main:app --reload --port 8000
```

**终端2 - 前端（端口8000通过Umi默认端口）**：
```powershell
cd D:\谷歌播客\postcast\podcast_saas_project\services\frontend\zjw-app
npm start
```

### 访问地址

- **前端应用**: http://localhost:8000 （Umi默认端口）
- **后端API**: http://localhost:8000 （通过代理访问）
- **API文档**: http://localhost:8000/docs

### 请求流程

```
浏览器 → http://localhost:8000/api/v1/auth/register
          ↓
        Umi代理
          ↓
        http://localhost:8000/api/v1/auth/register
          ↓
        后端API处理
```

## ✅ 验证修复

### 1. 测试用户注册

在浏览器中访问 http://localhost:8000/user/login

点击"注册"，填写：
- 邮箱: test@example.com
- 密码: Test123456

应该成功注册并自动登录。

### 2. 检查网络请求

打开浏览器开发者工具（F12）→ Network标签

注册时应该看到：
```
Request URL: http://localhost:8000/api/v1/auth/register
Status: 200 OK
```

### 3. 检查Token存储

打开浏览器开发者工具（F12）→ Application → Local Storage

应该看到：
```
access_token: eyJ0eXAiOiJKV1QiLCJhbGc...
```

## 🔧 故障排除

### 问题1: 注册时出现404错误

**原因**: 代理配置未生效

**解决**:
```powershell
# 重启前端服务
cd services\frontend\zjw-app
npm start
```

### 问题2: CORS跨域错误

**原因**: 直接访问后端而非通过代理

**检查**:
- 确保 `.umirc.ts` 中有proxy配置
- 确保 `api.ts` 使用 `/api/v1` 而非 `http://localhost:8000`

**解决**:
```powershell
# 清除缓存并重启
cd services\frontend\zjw-app
Remove-Item -Recurse -Force .umi
npm start
```

### 问题3: 后端API未启动

**症状**: 502 Bad Gateway 或 连接被拒绝

**检查**:
```powershell
# 检查8000端口是否被占用
netstat -ano | findstr :8000
```

**解决**:
```powershell
# 启动后端API
cd D:\谷歌播客\postcast\podcast_saas_project
.\.venv312\Scripts\Activate.ps1
uvicorn services.api.main:app --reload --port 8000
```

## 📊 配置总结

### 开发环境配置

| 服务 | 端口 | 访问地址 | 说明 |
|------|------|----------|------|
| 前端 | 8000 | http://localhost:8000 | Umi开发服务器 |
| 后端API | 8000 | http://localhost:8000/api | 通过代理访问 |
| API文档 | 8000 | http://localhost:8000/docs | 直接访问 |
| Redis | 6379 | localhost:6379 | 缓存服务 |
| PostgreSQL | 5432 | localhost:5432 | 数据库 |

### API路径规则

| 前端请求 | 实际访问 | 说明 |
|----------|----------|------|
| /api/v1/auth/register | http://localhost:8000/api/v1/auth/register | 注册 |
| /api/v1/auth/login | http://localhost:8000/api/v1/auth/login | 登录 |
| /api/v1/jobs/generate | http://localhost:8000/api/v1/jobs/generate | 生成播客 |

## 🎯 最佳实践

### 1. 开发环境使用代理
- ✅ 避免CORS问题
- ✅ 统一端口管理
- ✅ 简化配置

### 2. 生产环境部署建议
- 使用Nginx反向代理
- 前后端部署在同一域名下
- 启用HTTPS

### 3. 环境变量配置
```env
# .env.development
API_BASE_URL=/api/v1

# .env.production  
API_BASE_URL=https://your-domain.com/api/v1
```

## ✅ 成功标志

修复后，你应该能够：

1. ✅ 在前端成功注册新用户
2. ✅ 注册后自动登录
3. ✅ Token正确存储在localStorage
4. ✅ 使用Token访问受保护的API
5. ✅ 提交播客生成任务
6. ✅ 查询任务状态

**前后端现在已正确连接！** 🎉
