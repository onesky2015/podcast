# 🚀 Ant Design Pro 快速集成指南

## ✅ 方案1选择：Ant Design Pro

您选择了最快速和专业的方案！以下是完整的集成步骤。

---

## 📦 第1步：下载Ant Design Pro

### 方法A：使用官方脚手架（推荐）

```bash
# 进入frontend目录
cd services/frontend

# 使用官方脚手架创建项目
npm create umi@latest
# 或
yarn create umi

# 选择配置：
# ? Pick Umi App Template › Ant Design Pro
# ? Pick Npm Client › npm
# ? Pick Npm Registry › taobao (中国用户推荐)
```

### 方法B：直接克隆模板

```bash
cd services/frontend

# 克隆Ant Design Pro模板
git clone --depth=1 https://github.com/ant-design/ant-design-pro.git antd-pro-temp
mv antd-pro-temp/* ./
mv antd-pro-temp/.* ./ 2>/dev/null
rm -rf antd-pro-temp

# 安装依赖
npm install
```

---

## 🔧 第2步：配置API连接

### 创建API配置文件

**文件：`src/services/api.ts`**

```typescript
import { extend } from 'umi-request';
import { message } from 'antd';

// 创建请求实例
const request = extend({
  prefix: 'http://localhost:8000',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
  errorHandler: (error: any) => {
    const { response } = error;
    if (response && response.status) {
      const errorText = response.statusText;
      const { status, url } = response;

      message.error(`请求错误 ${status}: ${url}`);
    }
    throw error;
  },
});

// 请求拦截器 - 添加Token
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

// 响应拦截器
request.interceptors.response.use(async (response) => {
  const data = await response.clone().json();
  if (response.status === 401) {
    message.error('未授权，请重新登录');
    localStorage.removeItem('access_token');
    window.location.href = '/user/login';
  }
  return response;
});

export default request;
```

---

## 🔐 第3步：集成认证系统

### 创建认证服务

**文件：`src/services/auth.ts`**

```typescript
import request from './api';

export interface LoginParams {
  email: string;
  password: string;
}

export interface RegisterParams {
  email: string;
  password: string;
}

// 登录
export async function login(params: LoginParams) {
  return request<API.LoginResult>('/api/v1/auth/login', {
    method: 'POST',
    data: params,
  });
}

// 注册
export async function register(params: RegisterParams) {
  return request<API.CurrentUser>('/api/v1/auth/register', {
    method: 'POST',
    data: params,
  });
}

// 获取当前用户
export async function getCurrentUser() {
  return request<API.CurrentUser>('/api/v1/auth/me', {
    method: 'GET',
  });
}

// 刷新Token
export async function refreshToken() {
  const refreshToken = localStorage.getItem('refresh_token');
  return request<API.LoginResult>('/api/v1/auth/refresh', {
    method: 'POST',
    data: { refresh_token: refreshToken },
  });
}
```

---

## 🎙️ 第4步：播客服务集成

**文件：`src/services/podcast.ts`**

```typescript
import request from './api';

export interface PodcastGenerateParams {
  script: string;
  speaker_map: Record<string, string>;
  config?: {
    bgm_id?: string;
    bgm_volume?: number;
  };
}

// 提交播客生成任务
export async function generatePodcast(params: PodcastGenerateParams) {
  return request<API.JobResponse>('/api/v1/jobs/generate', {
    method: 'POST',
    data: params,
  });
}

// 查询任务状态
export async function getJobStatus(jobId: string) {
  return request<API.JobStatusResponse>(`/api/v1/jobs/${jobId}/status`, {
    method: 'GET',
  });
}

// 获取任务结果
export async function getJobResult(jobId: string) {
  return request<API.JobResultResponse>(`/api/v1/jobs/${jobId}`, {
    method: 'GET',
  });
}

// 获取任务列表
export async function getJobList(params?: { page?: number; limit?: number }) {
  return request<API.JobListResponse>('/api/v1/jobs/', {
    method: 'GET',
    params,
  });
}

// 删除任务
export async function deleteJob(jobId: string) {
  return request(`/api/v1/jobs/${jobId}`, {
    method: 'DELETE',
  });
}
```

---

## 📊 第5步：用户服务集成

**文件：`src/services/user.ts`**

```typescript
import request from './api';

// 获取用户配额
export async function getUserQuota() {
  return request<API.QuotaResponse>('/api/v1/users/me/quota', {
    method: 'GET',
  });
}

// 获取订阅信息
export async function getSubscription() {
  return request<API.SubscriptionResponse>('/api/v1/users/me/subscription', {
    method: 'GET',
  });
}

// 获取用户资料
export async function getUserProfile() {
  return request<API.UserProfile>('/api/v1/users/me/profile', {
    method: 'GET',
  });
}
```

---

## 🎨 第6步：配置环境变量

**文件：`.env.development`**

```bash
# API地址
API_URL=http://localhost:8000

# 应用配置
APP_NAME=AI播客生成平台
```

**文件：`.env.production`**

```bash
# 生产环境API地址
API_URL=https://your-domain.com

APP_NAME=AI播客生成平台
```

---

## 🔄 第7步：修改登录页面

**文件：`src/pages/User/Login/index.tsx`**

添加或修改登录逻辑：

```typescript
import { login } from '@/services/auth';
import { message } from 'antd';
import { history } from 'umi';

const handleSubmit = async (values: API.LoginParams) => {
  try {
    const response = await login(values);
    
    // 保存Token
    localStorage.setItem('access_token', response.access_token);
    localStorage.setItem('refresh_token', response.refresh_token);
    
    message.success('登录成功！');
    
    // 跳转到首页
    history.push('/');
  } catch (error) {
    message.error('登录失败，请检查邮箱和密码');
  }
};
```

---

## 📱 第8步：创建播客生成页面

**文件：`src/pages/Podcast/Generate/index.tsx`**

```typescript
import React, { useState } from 'react';
import { Card, Form, Input, Button, Select, message, Progress } from 'antd';
import { generatePodcast, getJobStatus } from '@/services/podcast';

const { TextArea } = Input;
const { Option } = Select;

const PodcastGenerate: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [jobId, setJobId] = useState<string>('');

  const onFinish = async (values: any) => {
    setLoading(true);
    try {
      const response = await generatePodcast({
        script: values.script,
        speaker_map: {
          [values.speaker1_name]: values.speaker1_voice,
          [values.speaker2_name]: values.speaker2_voice,
        },
      });

      setJobId(response.job_id);
      message.success('任务已提交！');

      // 开始轮询状态
      pollJobStatus(response.job_id);
    } catch (error) {
      message.error('提交失败');
      setLoading(false);
    }
  };

  const pollJobStatus = async (id: string) => {
    const interval = setInterval(async () => {
      try {
        const status = await getJobStatus(id);
        setProgress(status.progress);

        if (status.status === 'complete') {
          clearInterval(interval);
          setLoading(false);
          message.success('生成完成！');
          // 跳转到结果页面
          window.location.href = `/podcast/result/${id}`;
        } else if (status.status === 'failed') {
          clearInterval(interval);
          setLoading(false);
          message.error('生成失败');
        }
      } catch (error) {
        clearInterval(interval);
        setLoading(false);
      }
    }, 2000);
  };

  return (
    <Card title="生成播客">
      <Form form={form} layout="vertical" onFinish={onFinish}>
        <Form.Item
          name="script"
          label="播客脚本"
          rules={[{ required: true, message: '请输入脚本' }]}
        >
          <TextArea
            rows={10}
            placeholder="小星：大家好！&#10;深蓝：欢迎收听本期节目。"
          />
        </Form.Item>

        <Form.Item
          name="speaker1_name"
          label="说话人1名称"
          rules={[{ required: true }]}
        >
          <Input placeholder="例如：小星" />
        </Form.Item>

        <Form.Item
          name="speaker1_voice"
          label="说话人1音色"
          rules={[{ required: true }]}
        >
          <Select>
            <Option value="zephyr">Zephyr (女声)</Option>
            <Option value="puck">Puck (男声)</Option>
            <Option value="charon">Charon (男声)</Option>
            <Option value="kore">Kore (女声)</Option>
          </Select>
        </Form.Item>

        <Form.Item
          name="speaker2_name"
          label="说话人2名称"
          rules={[{ required: true }]}
        >
          <Input placeholder="例如：深蓝" />
        </Form.Item>

        <Form.Item
          name="speaker2_voice"
          label="说话人2音色"
          rules={[{ required: true }]}
        >
          <Select>
            <Option value="puck">Puck (男声)</Option>
            <Option value="zephyr">Zephyr (女声)</Option>
            <Option value="charon">Charon (男声)</Option>
            <Option value="kore">Kore (女声)</Option>
          </Select>
        </Form.Item>

        <Form.Item>
          <Button type="primary" htmlType="submit" loading={loading} block>
            {loading ? '生成中...' : '开始生成'}
          </Button>
        </Form.Item>

        {loading && (
          <Progress
            percent={Math.round(progress)}
            status="active"
            strokeColor={{
              '0%': '#108ee9',
              '100%': '#87d068',
            }}
          />
        )}
      </Form>
    </Card>
  );
};

export default PodcastGenerate;
```

---

## 🚀 第9步：启动项目

```bash
# 确保在 services/frontend 目录
cd services/frontend

# 安装依赖（如果还没安装）
npm install

# 启动开发服务器
npm start

# 浏览器自动打开：http://localhost:8000
```

---

## 📋 第10步：配置路由

**文件：`config/routes.ts`**

添加新路由：

```typescript
export default [
  {
    path: '/user',
    layout: false,
    routes: [
      { path: '/user/login', component: './User/Login' },
      { path: '/user/register', component: './User/Register' },
    ],
  },
  {
    path: '/',
    component: '../layouts/BasicLayout',
    routes: [
      { path: '/', redirect: '/dashboard' },
      { path: '/dashboard', component: './Dashboard' },
      { 
        path: '/podcast',
        routes: [
          { path: '/podcast/generate', component: './Podcast/Generate' },
          { path: '/podcast/list', component: './Podcast/List' },
          { path: '/podcast/result/:id', component: './Podcast/Result' },
        ],
      },
      { path: '/settings', component: './Settings' },
    ],
  },
];
```

---

## ✅ 验证清单

- [ ] Ant Design Pro项目创建成功
- [ ] 依赖安装完成
- [ ] API服务正在运行（localhost:8000后端）
- [ ] 前端启动成功（localhost:8000前端）
- [ ] 登录功能正常
- [ ] 播客生成页面显示正常
- [ ] API调用成功

---

## 🎨 可选：美化主题

**文件：`config/config.ts`**

```typescript
export default {
  // ... 其他配置
  theme: {
    // 主色调
    'primary-color': '#00d9ff',
    // 成功色
    'success-color': '#52c41a',
    // 警告色
    'warning-color': '#faad14',
    // 错误色
    'error-color': '#f5222d',
    // 字体大小
    'font-size-base': '14px',
    // 边框圆角
    'border-radius-base': '4px',
  },
};
```

---

## 📞 需要帮助？

如果遇到问题：

1. **端口冲突**：后端API在8000，前端默认也是8000
   - 修改前端端口：`npm start -- --port 3000`

2. **CORS错误**：后端需要配置CORS
   - 已在FastAPI中配置 `allow_origins=["*"]`

3. **API连接失败**：检查后端是否运行
   - 访问：http://localhost:8000/health

---

## 🎉 完成！

您现在拥有一个专业的前后端分离SaaS平台：

- ✅ 现代化的Ant Design Pro界面
- ✅ 完整的用户认证系统
- ✅ 播客生成功能
- ✅ 任务管理和监控
- ✅ 响应式设计

**开始使用：**
1. 启动后端：`uvicorn services.api.main:app --reload`
2. 启动前端：`cd services/frontend && npm start`
3. 访问：http://localhost:8000（或3000）

享受您的专业SaaS平台！🚀
