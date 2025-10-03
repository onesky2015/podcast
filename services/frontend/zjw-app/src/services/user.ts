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
