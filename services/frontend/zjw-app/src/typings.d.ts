declare namespace API {
  // 登录响应
  export interface LoginResult {
    access_token: string;
    refresh_token: string;
    token_type: string;
    expires_in: number;
  }

  // 当前用户
  export interface CurrentUser {
    id: string;
    email: string;
    is_active: boolean;
    created_at: string;
  }

  // 任务响应
  export interface JobResponse {
    job_id: string;
    status: string;
    progress: number;
    detail_message: string;
  }

  // 任务状态响应
  export interface JobStatusResponse {
    job_id: string;
    status: 'pending' | 'processing' | 'complete' | 'failed';
    progress: number;
    detail_message: string;
  }

  // 任务结果响应
  export interface JobResultResponse {
    job_id: string;
    status: string;
    progress: number;
    detail_message: string;
    result_url?: string;
    duration_sec?: number;
    created_at?: string;
  }

  // 任务列表响应
  export interface JobListResponse {
    jobs: JobResultResponse[];
    total: number;
    page: number;
    limit: number;
  }

  // 配额响应
  export interface QuotaResponse {
    tts_quota_chars: number;
    tts_used_chars: number;
    quota_remaining: number;
    quota_percentage_used: number;
    tier: string;
  }

  // 订阅响应
  export interface SubscriptionResponse {
    tier: string;
    status: string;
    start_date?: string;
    end_date?: string;
  }

  // 用户资料
  export interface UserProfile {
    id: string;
    email: string;
    created_at: string;
  }

  // 登录参数
  export interface LoginParams {
    email: string;
    password: string;
  }

  // 注册参数
  export interface RegisterParams {
    email: string;
    password: string;
  }
}
