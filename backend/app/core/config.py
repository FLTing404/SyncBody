"""
SyncBody 核心配置
集中管理所有环境变量和应用设置
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ====== 应用基础 ======
    APP_NAME: str = "SyncBody"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"

    # ====== 路径配置 ======
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DATA_DIR: Path = DATA_DIR / "raw"
    PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
    SQLITE_DIR: Path = DATA_DIR / "sqlite"
    CHROMA_DIR: Path = DATA_DIR / "chroma"

    # ====== 数据库 ======
    SQLITE_PATH: str = str(SQLITE_DIR / "syncbody.db")

    # ====== LLM 配置 ======
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_BASE_URL: str = ""          # DeepSeek 等兼容接口用
    LLM_MODEL: str = "claude-sonnet-4-20250514"
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.7

    # ====== Agent 配置 ======
    AGENT_MEMORY_K: int = 10  # 对话记忆轮数
    RAG_TOP_K: int = 5  # RAG 检索文档数

    # ====== Embedding 配置 ======
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    # 也可以使用本地模型: "sentence-transformers/all-MiniLM-L6-v2"

    # ====== 服务器 ======
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # ====== 健康参数默认值 ======
    DEFAULT_DAILY_CALORIES: int = 2000
    DEFAULT_PROTEIN_G: int = 60
    DEFAULT_WEEKLY_EXERCISE_MIN: int = 150
    CALORIE_DEFICIT_FOR_WEIGHT_LOSS: int = 500  # 每日热量缺口

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
