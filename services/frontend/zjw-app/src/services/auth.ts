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
