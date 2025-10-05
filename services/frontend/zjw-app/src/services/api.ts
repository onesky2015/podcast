import { extend } from 'umi-request';
import { message } from 'antd';

// 创建请求实例
const request = extend({
  prefix: '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
  errorHandler: (error: any) => {
    const { response } = error;
    if (response && response.status) {
      const { status, url } = response;
      message.error(`请求错误 ${status}: ${url}`);
    }
    throw error;
  },
});

// 请求拦截器 - 添加Token
(request as any).interceptors.request.use((url: string, options: any) => {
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
(request as any).interceptors.response.use(async (response: any) => {
  if (response.status === 401) {
    message.error('未授权，请重新登录');
    localStorage.removeItem('access_token');
    window.location.href = '/user/login';
  }
  return response;
});

export default request;
