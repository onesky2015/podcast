# 🎨 前端项目结构说明

## 📁 完整文件结构

```
services/frontend/zjw-app/
├── src/
│   ├── pages/                      # 页面组件
│   │   ├── User/                   # 用户相关页面
│   │   │   └── Login/             # 登录注册页面
│   │   │       ├── index.tsx      # ✅ 已创建 - 登录/注册组件
│   │   │       └── index.module.css # ✅ 已创建 - 样式文件
│   │   │
│   │   └── Podcast/                # 播客相关页面
│   │       └── Generate/          # 播客生成页面
│   │           └── index.tsx      # ✅ 已创建 - 生成组件
│   │
│   ├── services/                   # API服务
│   │   ├── api.ts                 # ✅ 已创建 - API基础配置
│   │   ├── auth.ts                # ✅ 已创建 - 认证服务
│   │   ├── podcast.ts             # ✅ 已创建 - 播客服务
│   │   └── user.ts                # ✅ 已创建 - 用户服务
│   │
│   ├── typings.d.ts               # ✅ 已创建 - TypeScript类型定义
│   │
│   └── (其他Ant Design Pro默认文件)
│
├── config/                         # 配置文件
│   └── routes.ts                  # ⚠️ 需要配置 - 路由配置
│
├── package.json                    # ✅ 已创建 - 项目依赖
├── .env.development               # ⚠️ 需要创建 - 开发环境变量
└── .env.production                # ⚠️ 需要创建 - 生产环境变量
```

---

## ✅ 已创建的文件说明

### 1. **类型定义** (`src/typings.d.ts`)

定义了所有API相关的TypeScript接口：
- `API.LoginResult` - 登录响应
- `API.CurrentUser` - 当前用户
- `API.JobResponse` - 任务响应
- `API.JobStatusResponse` - 任务状态
- `API.JobResultResponse` - 任务结果
- 等等...

**作用**: 提供类型安全，自动代码补全

---

### 2. **API服务** (`src/services/`)

#### `api.ts` - 基础配置
```typescript
// 自动添加Token
// 错误处理
// 拦截器配置
```

#### `auth.ts` - 认证服务
```typescript
login(params)       // 登录
register(params)    // 注册
getCurrentUser()    // 获取当前用户
refreshToken()      // 刷新Token
```

#### `podcast.ts` - 播客服务
```typescript
generatePodcast(params)  // 提交生成任务
getJobStatus(jobId)      // 查询任务状态
getJobResult(jobId)      // 获取任务结果
getJobList()             // 获取任务列表
deleteJob(jobId)         // 删除任务
```

#### `user.ts` - 用户服务
```typescript
getUserQuota()          // 获取配额
getSubscription()       // 获取订阅信息
getUserProfile()        // 获取用户资料
```

---

### 3. **页面组件** (`src/pages/`)

#### `User/Login/index.tsx` - 登录注册页面
**功能**:
- ✅ 登录表单（邮箱 + 密码）
- ✅ 注册表单（邮箱 + 密码 + 确认密码）
- ✅ 表单验证
- ✅ Token保存
- ✅ 自动跳转
- ✅ 错误处理

**使用示例**:
```typescript
// 登录成功后自动:
// 1. 保存access_token和refresh_token到localStorage
// 2. 跳转到首页 (/)
```

#### `Podcast/Generate/index.tsx` - 播客生成页面
**功能**:
- ✅ 脚本输入（5000字限制）
- ✅ 双说话人配置
- ✅ 音色选择（4种音色）
- ✅ BGM配置（可选）
- ✅ 实时进度显示
- ✅ 状态轮询（每2秒）
- ✅ 自动跳转到结果页

**输入格式**:
```
小星：大家好！
深蓝：欢迎收听本期节目。
```

---

## ⚠️ 需要补充的文件

### 1. 环境变量配置

**文件**: `.env.development`
```bash
# 开发环境API地址
API_URL=http://localhost:8000

# 应用名称
APP_NAME=AI播客生成平台
```

**文件**: `.env.production`
```bash
# 生产环境API地址
API_URL=https://your-domain.com

APP_NAME=AI播客生成平台
```

---

### 2. 路由配置

**文件**: `config/routes.ts`

```typescript
export default [
  // 公开路由（无需登录）
  {
    path: '/user',
    layout: false,
    routes: [
      { 
        path: '/user/login', 
        component: './User/Login',
        name: '登录'
      },
    ],
  },
  
  // 受保护路由（需要登录）
  {
    path: '/',
    component: '../layouts/BasicLayout',
    routes: [
      { 
        path: '/', 
        redirect: '/dashboard' 
      },
      { 
        path: '/dashboard', 
        component: './Dashboard',
        name: '仪表板'
      },
      { 
        path: '/podcast',
        name: '播客管理',
        routes: [
          { 
            path: '/podcast/generate', 
            component: './Podcast/Generate',
            name: '生成播客'
          },
          { 
            path: '/podcast/list', 
            component: './Podcast/List',
            name: '任务列表'
          },
          { 
            path: '/podcast/result/:id', 
            component: './Podcast/Result',
            name: '查看结果'
          },
        ],
      },
      { 
        path: '/settings', 
        component: './Settings',
        name: '设置'
      },
    ],
  },
];
```

---

## 🚀 如何使用

### 步骤1: 启动后端服务

```bash
# 终端1: API服务
uvicorn services.api.main:app --reload --port 8000

# 终端2: Celery Worker
celery -A services.worker.celery_app worker --loglevel=info --pool=solo
```

---

### 步骤2: 启动前端服务

```bash
# 进入前端目录
cd services/frontend/zjw-app

# 安装依赖（首次）
npm install

# 启动开发服务器
npm start
```

访问: http://localhost:8000 或 http://localhost:3000

---

### 步骤3: 测试流程

#### A. 注册新用户
1. 访问登录页面
2. 切换到"注册"标签
3. 输入邮箱和密码
4. 点击"注册"
5. 自动切换到登录标签

#### B. 登录
1. 在"登录"标签输入邮箱密码
2. 点击"登录"
3. 成功后自动跳转到仪表板

#### C. 生成播客
1. 访问 `/podcast/generate`
2. 输入脚本（格式: `说话人：内容`）
3. 配置说话人名称和音色
4. 点击"开始生成播客"
5. 等待进度完成
6. 自动跳转到结果页面

---

## 🔧 关键功能说明

### 自动Token管理

所有API请求自动包含Token（在`api.ts`中配置）:

```typescript
// 请求拦截器自动添加Token
request.interceptors.request.use((url, options) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    return {
      url,
      options: {
        ...options,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${token}`,
        },
      },
    };
  }
  return { url, options };
});
```

---

### 任务状态轮询

生成页面自动轮询任务状态:

```typescript
// 每2秒轮询一次
const interval = setInterval(async () => {
  const status = await getJobStatus(jobId);
  setProgress(status.progress);
  
  if (status.status === 'complete') {
    // 跳转到结果页
  }
}, 2000);
```

---

## 📝 待创建的其他页面

虽然已创建核心功能，以下页面建议在Ant Design Pro模板基础上修改：

1. **Dashboard** (`src/pages/Dashboard/index.tsx`)
   - 数据概览
   - 配额使用图表
   - 最近任务列表

2. **Podcast/List** (`src/pages/Podcast/List/index.tsx`)
   - 任务列表表格
   - 状态筛选
   - 批量操作

3. **Podcast/Result** (`src/pages/Podcast/Result/index.tsx`)
   - 播放器
   - 下载按钮
   - 任务详情

4. **Settings** (`src/pages/Settings/index.tsx`)
   - 个人信息
   - 密码修改
   - 订阅管理

---

## 🎨 样式说明

### Login页面样式特点

- **渐变背景**: 紫色科技感渐变
- **居中卡片**: 白色卡片浮动效果
- **响应式**: 移动端自适应
- **动画**: 按钮loading状态

**自定义样式** (`index.module.css`):
```css
.container {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
```

---

## 🐛 常见问题

### Q1: TypeScript错误 - 找不到'umi'模块

**解决**: Ant Design Pro项目中，`umi`是内置的，确保:
```bash
npm install
```

### Q2: API调用401未授权

**解决**: 检查Token是否保存:
```javascript
localStorage.getItem('access_token')
```

### Q3: CORS错误

**解决**: 后端已配置CORS，确保:
```python
# services/api/main.py
allow_origins=["*"]
```

---

## ✅ 检查清单

使用前端前，确认:

- [ ] 后端API正在运行 (localhost:8000)
- [ ] Celery Worker正在运行
- [ ] npm依赖已安装
- [ ] 路由已配置
- [ ] 环境变量已创建
- [ ] 能访问Swagger文档 (localhost:8000/docs)

---

## 📞 需要帮助？

如有问题，检查:
1. 浏览器控制台错误
2. 网络请求是否成功
3. Token是否正确保存
4. 后端日志输出

**提示**: 使用浏览器开发者工具 (F12) 查看网络请求和控制台日志！

---

## 🎉 完成！

您现在拥有:
- ✅ 完整的登录/注册页面
- ✅ 功能完整的播客生成页面
- ✅ 所有API服务封装
- ✅ TypeScript类型定义
- ✅ 自动Token管理
- ✅ 状态轮询机制

**开始使用您的AI播客平台！** 🚀
