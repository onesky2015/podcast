# services/worker/tasks.py
"""
Celery任务定义 - 重构后的播客生成任务
使用真正的Celery替代threading模拟
"""
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import shutil

from celery import Task
from sqlalchemy import select, update

from services.worker.celery_app import celery_app
from services.worker.clients.redis_client import redis_client
from services.worker.clients.gcs_client import get_gcs_client
from packages.shared_models.database.models import Job, Subscription
from packages.shared_models.database.session import AsyncSessionLocal

# 确保AsyncSessionLocal是可调用的session工厂
if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from packages.shared_models.database.models import Base
    from configs.settings import api_settings
    engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
    AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

from packages.shared_models.schemas.job import JobTaskPayload
from configs.settings import api_settings

# 导入原有的音频处理逻辑
from services.worker.task import (
    parse_script,
    tts_one,
    ffmpeg_lufs_two_pass,
)

# TTS客户端将在函数内部初始化
TTS_CLIENT = None


class DatabaseTask(Task):
    """支持异步数据库操作的Celery任务基类"""
    
    _db_session = None
    
    @property
    def db_session(self):
        # 确保AsyncSessionLocal已初始化且可调用
        global AsyncSessionLocal
        if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
            from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
            from packages.shared_models.database.models import Base
            from configs.settings import api_settings
            engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
            AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
        if self._db_session is None:
            self._db_session = AsyncSessionLocal()
        return self._db_session


async def update_redis_status_async(
    job_id: str,
    status: str,
    progress: float,
    detail: str = ""
) -> None:
    """异步更新Redis任务状态"""
    # 连接Redis（如果需要，根据客户端实现调整）
    await redis_client.connect()
    await redis_client.set_job_status(
        job_id=job_id,
        status=status,
        progress=progress,
        detail_message=detail
    )


async def update_db_job_async(
    job_id: str,
    status: str,
    result_url: Optional[str] = None,
    duration_sec: Optional[float] = None,
    error_message: Optional[str] = None,
    tts_chars_used: Optional[int] = None
) -> None:
    """异步更新PostgreSQL任务记录"""
    # Ensure AsyncSessionLocal is initialized and callable
    global AsyncSessionLocal
    if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from packages.shared_models.database.models import Base
        from configs.settings import api_settings
        engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
        AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

    async with AsyncSessionLocal() as db:
        stmt = (
            update(Job)
            .where(Job.id == job_id)
            .values(
                status=status,
                result_url=result_url,
                duration_sec=duration_sec,
                error_message=error_message,
                tts_chars_used=tts_chars_used,
                completed_at=datetime.utcnow() if status in ["complete", "failed"] else None,
                started_at=datetime.utcnow() if status == "processing" else Job.started_at
            )
        )
        await db.execute(stmt)
        await db.commit()


async def update_subscription_quota_async(user_id: str, chars_used: int) -> None:
    """异步更新用户订阅配额"""
    global AsyncSessionLocal
    if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from packages.shared_models.database.models import Base
        from configs.settings import api_settings
        engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
        AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
    async with AsyncSessionLocal() as db:
        stmt = (
            update(Subscription)
            .where(Subscription.user_id == user_id)
            .values(tts_used_chars=Subscription.tts_used_chars + chars_used)
        )
        await db.execute(stmt)
        await db.commit()


@celery_app.task(
    bind=True,
    base=DatabaseTask,
    name='services.worker.tasks.generate_podcast_task',
    max_retries=3,
    default_retry_delay=60
)
def generate_podcast_task(self, job_payload: Dict[str, Any]):
    """
    播客生成主任务（Celery版本）
    
    Args:
        job_payload: 任务负载数据（JobTaskPayload的dict形式）
    
    Returns:
        任务结果字典
    """
    # 将dict转换为Pydantic模型
    payload = JobTaskPayload(**job_payload)
    job_id = payload.job_id
    
    # 运行异步任务
    return asyncio.run(_generate_podcast_async(self, payload))


async def _generate_podcast_async(task: Task, payload: JobTaskPayload) -> Dict[str, Any]:
    """
    异步播客生成逻辑
    
    这是重构后的核心函数，集成了：
    1. Redis状态更新
    2. PostgreSQL持久化
    3. GCS文件上传
    4. 配额管理
    """
    job_id = payload.job_id
    start_time = datetime.utcnow()
    
    # 创建临时目录
    temp_dir = Path(f"/tmp/podcast_jobs/{job_id}")
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    raw_wav_path = temp_dir / "podcast_raw.wav"
    lufs_wav_path = temp_dir / "podcast_lufs.wav"
    mp3_out_path = temp_dir / "podcast_final.mp3"
    
    total_chars_used = 0
    
    try:
        # 1. 更新初始状态
        await update_redis_status_async(job_id, "processing", 5.0, "开始处理...")
        await update_db_job_async(job_id, "processing")
        
        # 2. 文案解析
        await update_redis_status_async(job_id, "processing", 10.0, "解析文案...")
        lines = payload.script.splitlines()
        blocks = parse_script(lines)
        
        if not blocks:
            raise ValueError("文案解析结果为空")
        
        # 3. TTS生成和音频时间线构建
        from pydub import AudioSegment
        
        full = AudioSegment.silent(duration=0)
        num_turns = sum(1 for k, o in blocks if k == "turn")
        
        for idx, (kind, obj) in enumerate(blocks, start=1):
            progress = 10.0 + (idx / len(blocks)) * 70.0
            await update_redis_status_async(
                job_id, "processing", progress,
                f"生成音频片段 {idx}/{len(blocks)}..."
            )
            
            if kind == "turn":
                text = getattr(obj, "text", "").strip()
                if not text:
                    continue
                
                # 统计字符数
                total_chars_used += len(text)
                
                # 获取音色
                speaker = getattr(obj, "speaker", None)
                speaker_key = str(speaker) if speaker is not None else ""
                voice = payload.speaker_map.get(speaker_key, payload.config.DEFAULT_VOICE)
                
                # TTS调用 - 初始化客户端
                from services.worker.task import CLIENT
                wav_bytes, mime = tts_one(CLIENT, text, voice, payload.config)
                
                if wav_bytes:
                    import io
                    seg = AudioSegment.from_file(io.BytesIO(wav_bytes), format="wav")
                    seg = seg.set_channels(1).set_frame_rate(24000)
                    full = full.append(seg, crossfade=0)
        
        if len(full) == 0:
            raise ValueError("生成的音频为空")
        
        # 4. 导出原始音频
        await update_redis_status_async(job_id, "processing", 85.0, "导出音频...")
        full.export(raw_wav_path, format="wav")
        
        # 5. LUFS归一化
        await update_redis_status_async(job_id, "processing", 90.0, "响度标准化...")
        ffmpeg_lufs_two_pass(raw_wav_path, lufs_wav_path, payload.config)
        
        # 6. 转换为MP3
        await update_redis_status_async(job_id, "processing", 95.0, "编码MP3...")
        import subprocess
        result = subprocess.run([
            "ffmpeg", "-y", "-i", str(lufs_wav_path),
            "-codec:a", "libmp3lame", "-b:a", "192k",
            str(mp3_out_path)
        ], check=True, capture_output=True)
        
        duration_sec = len(full) / 1000.0
        
        # 7. 上传到GCS
        await update_redis_status_async(job_id, "processing", 98.0, "上传文件...")
        from services.worker.clients.gcs_client import GCSClient
        gcs_client = GCSClient()
        result_url = gcs_client.upload_file(
            local_path=mp3_out_path,
            blob_name=f"podcasts/{job_id}/final.mp3",
            content_type="audio/mpeg",
            make_public=True
        )
        
        # 8. 更新数据库和Redis - 完成
        await update_redis_status_async(job_id, "complete", 100.0, "任务完成")
        await update_db_job_async(
            job_id=job_id,
            status="complete",
            result_url=result_url,
            duration_sec=duration_sec,
            tts_chars_used=total_chars_used
        )
        
        # 9. 更新用户配额（从Job获取user_id）
        # Ensure AsyncSessionLocal is initialized and callable
        global AsyncSessionLocal
        if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
            from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
            from packages.shared_models.database.models import Base
            from configs.settings import api_settings
            engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
            AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(Job).where(Job.id == job_id))
            job = result.scalar_one()
            await update_subscription_quota_async(str(job.user_id), total_chars_used)
        
        return {
            "job_id": job_id,
            "status": "complete",
            "result_url": result_url,
            "duration_sec": duration_sec,
            "tts_chars_used": total_chars_used,
            "processing_time": (datetime.utcnow() - start_time).total_seconds()
        }
    
    except Exception as e:
        error_msg = f"任务失败: {str(e)}"
        
        # 更新失败状态
        await update_redis_status_async(job_id, "failed", 0.0, error_msg)
        await update_db_job_async(
            job_id=job_id,
            status="failed",
            error_message=error_msg
        )
        
        # 重新抛出异常以触发Celery重试机制
        raise
    
    finally:
        # 清理临时文件
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)


@celery_app.task(name='services.worker.tasks.cleanup_expired_jobs')
def cleanup_expired_jobs():
    """
    定时清理过期任务（Beat定时任务）
    
    删除24小时前完成的任务的临时文件和Redis缓存
    """
    return asyncio.run(_cleanup_expired_jobs_async())


async def _cleanup_expired_jobs_async():
    """异步清理逻辑"""
    from datetime import timedelta

    # Ensure AsyncSessionLocal is initialized and callable
    global AsyncSessionLocal
    if AsyncSessionLocal is None or not callable(AsyncSessionLocal):
        from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
        from packages.shared_models.database.models import Base
        from configs.settings import api_settings
        engine = create_async_engine(api_settings.DATABASE_URL, future=True, echo=False)
        AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

    cutoff_time = datetime.utcnow() - timedelta(hours=24)
    
    async with AsyncSessionLocal() as db:
        # 查询24小时前完成的任务
        result = await db.execute(
            select(Job).where(
                Job.status.in_(["complete", "failed"]),
                Job.completed_at < cutoff_time
            )
        )
        jobs = result.scalars().all()
        
        cleaned_count = 0
        for job in jobs:
            # 删除Redis状态
            await redis_client.delete_job_status(str(job.id))
            cleaned_count += 1
        
        return {
            "cleaned_jobs": cleaned_count,
            "cutoff_time": cutoff_time.isoformat()
        }
