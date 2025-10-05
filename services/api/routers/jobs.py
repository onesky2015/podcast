# services/api/routers/jobs.py
"""
任务管理路由：播客生成任务的提交、查询和结果检索
"""
from typing import List
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload

from packages.shared_models.database.models import User, Job, Subscription
from packages.shared_models.database.session import get_db
from packages.shared_models.schemas.job import (
    JobSubmission,
    JobStatusResponse,
    JobResultResponse,
)
from services.api.dependencies.auth import get_current_active_user, check_quota
from services.worker.clients.redis_client import redis_client
from services.worker.celery_app import celery_app


router = APIRouter(prefix="/api/v1/jobs", tags=["任务"])


@router.post("/generate", response_model=JobStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_podcast_generation(
    submission: JobSubmission,
    current_user: User = Depends(get_current_active_user),
    subscription: Subscription = Depends(check_quota),
    db: AsyncSession = Depends(get_db)
):
    """
    提交播客生成任务
    
    需要认证，会检查配额
    任务异步执行，返回job_id用于查询状态
    """
    # 生成任务ID
    job_id = str(uuid4())
    
    # 1. 创建数据库记录
    new_job = Job(
        id=job_id,
        user_id=current_user.id,
        status="pending"
    )
    db.add(new_job)
    await db.commit()
    
    # 2. 初始化Redis状态
    await redis_client.connect()
    await redis_client.set_job_status(
        job_id=job_id,
        status="pending",
        progress=0.0,
        detail_message="任务已提交，等待处理..."
    )
    
    # 3. 提交到Celery队列
    task_payload = {
        "job_id": job_id,
        "script": submission.script,
        "speaker_map": submission.speaker_map,
        "config": submission.config.model_dump() if submission.config else {}
    }
    
    # 使用Celery发送任务
    celery_app.send_task(
        'services.worker.tasks.generate_podcast_task',
        args=[task_payload]
    )
    
    return JobStatusResponse(
        job_id=job_id,
        status="pending",
        progress=0.0,
        detail_message="任务已提交到队列"
    )


@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """
    查询任务状态（从Redis读取，高速）
    
    用于客户端轮询
    """
    await redis_client.connect()
    status_data = await redis_client.get_job_status(job_id)
    
    if not status_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在或已过期"
        )
    
    return JobStatusResponse(**status_data)


@router.get("/{job_id}", response_model=JobResultResponse)
async def get_job_result(
    job_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取任务最终结果（从PostgreSQL读取）
    
    包含result_url、duration等完整信息
    """
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    # 验证权限
    if job.user_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权访问此任务"
        )
    
    # 将字符串转换为字面量类型
    from typing import cast, Literal
    job_status = cast(Literal['pending', 'processing', 'complete', 'failed'], job.status)
    
    return JobResultResponse(
        job_id=str(job.id),
        status=job_status,
        progress=100.0 if job.status == "complete" else 0.0,
        detail_message=job.error_message or "",
        result_url=job.result_url,
        duration_sec=job.duration_sec,
        created_at=job.created_at
    )


@router.get("/", response_model=List[JobResultResponse])
async def list_my_jobs(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
):
    """
    获取当前用户的任务列表
    
    支持分页查询
    """
    result = await db.execute(
        select(Job)
        .where(Job.user_id == current_user.id)
        .order_by(desc(Job.created_at))
        .offset(skip)
        .limit(limit)
    )
    jobs = result.scalars().all()
    
    from typing import cast, Literal
    
    return [
        JobResultResponse(
            job_id=str(job.id),
            status=cast(Literal['pending', 'processing', 'complete', 'failed'], job.status),
            progress=100.0 if job.status == "complete" else 0.0,
            detail_message=job.error_message or "",
            result_url=job.result_url,
            duration_sec=job.duration_sec,
            created_at=job.created_at
        )
        for job in jobs
    ]


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    删除任务记录
    
    注意：不会删除GCS中的文件
    """
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    # 验证权限
    if job.user_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权删除此任务"
        )
    
    await db.delete(job)
    await db.commit()
    
    # 删除Redis状态
    await redis_client.connect()
    await redis_client.delete_job_status(job_id)
