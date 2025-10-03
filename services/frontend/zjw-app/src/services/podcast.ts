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
  return request<API.JobStatusResponse>('/api/v1/jobs/' + jobId + '/status', {
    method: 'GET',
  });
}

// 获取任务结果
export async function getJobResult(jobId: string) {
  return request<API.JobResultResponse>('/api/v1/jobs/' + jobId, {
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
  return request('/api/v1/jobs/' + jobId, {
    method: 'DELETE',
  });
}
