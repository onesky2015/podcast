from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Dict, Set,List
 
# 定义项目根目录，用于文件查找
BASE_DIR = Path(__file__).resolve().parent.parent

class PodcastSettings(BaseSettings):
    """
    播客生成系统的核心业务配置。
    这些配置将由 API 接收，并传递给 Worker 任务。
    """
    # 播客音频标准
    LUFS_I: float = -16.0     # EBU R128 集成响度目标
    LUFS_LRA: float = 11.0    # 响度范围
    LUFS_TP: float = -1.5     # 真实峰值上限 (True Peak)
    
    # BGM 控制
    BGM_GAIN_DB: float = -24.0  # BGM 整体降低 (dB)
    BGM_FADE_MS: int = 800      # BGM 淡入淡出时长 (ms)
    
    # TTS 配置
    MODEL: str = "gemini-2.5-pro-preview-tts"
    DEFAULT_VOICE: str = "zephyr"
    MAX_TURN_CHARS: int = 1000 # 文本切块长度
    
    # 资源搜索目录 (Worker 进程中使用，生产环境应指向 GCS)
    AUDIO_SEARCH_DIRS: List[Path] = [BASE_DIR / "assets" / "bgm", BASE_DIR / "assets" / "sfx"]
    
    model_config = SettingsConfigDict(extra='ignore')


class APISettings(BaseSettings):
    """
    FastAPI 服务网关的运行配置。
    """
    # 通用 API 配置
    model_config = SettingsConfigDict(env_file=(BASE_DIR / '.env'), extra='ignore')

    GEMINI_API_KEY: str = ""
    
    # === 数据库配置 ===
    # 完整数据库URL（优先级最高）
    DATABASE_URL: str = ""
    
    # 或者使用组件配置
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_NAME: str = "podcast_saas"
    
    # 数据库连接池配置
    DB_ECHO: bool = False  # 开发环境设为True可打印SQL
    DB_POOL_DISABLED: bool = False  # Serverless环境设为True
    DB_AUTO_CREATE_TABLES: bool = True  # 开发环境自动创建表
    
    # === Redis配置 ===
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    REDIS_MAX_CONNECTIONS: int = 50
    
    # === Celery配置 ===
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    
    # 任务队列名称
    TASK_QUEUE_NAME: str = "podcast_jobs"
    
    # === JWT认证配置 ===
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # === 云存储配置 ===
    # Google Cloud Storage
    GCS_BUCKET_NAME: str = "podcast-results"
    GCS_BUCKET_URL: str = "https://storage.googleapis.com/podcast-results/"
    GCS_PROJECT_ID: str = ""
    GCS_CREDENTIALS_PATH: str = ""  # 服务账号JSON密钥路径

# 实例化配置对象
podcast_settings = PodcastSettings()
api_settings = APISettings()
