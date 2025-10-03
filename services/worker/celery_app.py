# services/worker/celery_app.py
"""
Celery应用配置
替换threading模拟，实现真正的分布式任务队列
"""
from celery import Celery
from configs.settings import api_settings

# 创建Celery应用实例
celery_app = Celery(
    'podcast_worker',
    broker=api_settings.CELERY_BROKER_URL,
    backend=api_settings.CELERY_RESULT_BACKEND,
    include=['services.worker.tasks']  # 自动发现任务
)

# Celery配置
celery_app.conf.update(
    # 序列化
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    
    # 时区
    timezone='Asia/Shanghai',
    enable_utc=True,
    
    # 任务结果设置
    result_expires=86400,  # 结果24小时后过期
    result_backend_transport_options={'master_name': 'mymaster'},
    
    # 任务执行设置
    task_acks_late=True,  # 任务完成后确认
    task_reject_on_worker_lost=True,  # Worker丢失时重新排队
    
    # 并发设置
    worker_prefetch_multiplier=1,  # 每次只预取1个任务
    worker_max_tasks_per_child=50,  # Worker处理50个任务后重启
    
    # 任务路由
    task_routes={
        'services.worker.tasks.generate_podcast_task': {
            'queue': 'podcast_generation',
            'routing_key': 'podcast.generate',
        },
    },
    
    # 任务优先级
    task_queue_max_priority=10,
    task_default_priority=5,
    
    # 重试设置
    task_autoretry_for=(Exception,),
    task_max_retries=3,
    task_default_retry_delay=60,  # 60秒后重试
    
    # 监控
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Beat定时任务配置（可选）
celery_app.conf.beat_schedule = {
    # 示例：每天清理过期任务
    'cleanup-expired-jobs': {
        'task': 'services.worker.tasks.cleanup_expired_jobs',
        'schedule': 86400.0,  # 每24小时执行一次
    },
}


@celery_app.task(bind=True)
def debug_task(self):
    """测试任务"""
    print(f'Request: {self.request!r}')
    return {'status': 'ok', 'worker': self.request.hostname}
