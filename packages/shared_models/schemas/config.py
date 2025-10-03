from pydantic import BaseModel, Field
from typing import List

class PodcastSettings(BaseModel):
    """
    播客生成设置 (从 settings.py 迁移的核心配置)
    """
    LUFS_I: float = Field(-16.0)
    LUFS_LRA: float = Field(11.0)
    LUFS_TP: float = Field(-1.5)
    BGM_GAIN_DB: float = Field(-24.0)
    BGM_FADE_MS: int = Field(800)
    MODEL: str = Field("gemini-2.5-pro-preview-tts")
    DEFAULT_VOICE: str = Field("zephyr")
    MAX_TURN_CHARS: int = Field(1000)
