# packages/shared_models/schemas/job.py
from __future__ import annotations
from datetime import datetime
from typing import Dict, Optional, Literal
from pydantic import BaseModel, Field

# 如果你把 PodcastSettings 放在 packages.shared_models.schemas.config 里：
from .config import PodcastSettings

# —— 提交体：脚本文本 + 说话人→音色 + 可选运行配置 ——
class JobSubmission(BaseModel):
    script: str = Field(..., description="原始文案内容")
    speaker_map: Dict[str, str] = Field(default_factory=dict, description="说话人名称到预设音色ID的映射")
    config: Optional[PodcastSettings] = None

# —— 状态响应：前端需要 progress / detail_message；created_at 给默认 —— 
class JobStatusResponse(BaseModel):
    job_id: str
    status: Literal["pending", "processing", "complete", "failed"] = "pending"
    progress: float = 0.0
    detail_message: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

# —— 结果响应：在状态的基础上多 result_url / duration_sec —— 
class JobResultResponse(JobStatusResponse):
    result_url: Optional[str] = None
    duration_sec: Optional[float] = None

    
class JobTaskPayload(BaseModel):
    """
    Worker 任务队列中传递的数据负载 (内部使用)
    """
    job_id: str
    script: str
    speaker_map: Dict[str, str]
    config: PodcastSettings
