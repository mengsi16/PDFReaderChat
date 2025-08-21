"""
应用配置
"""

from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional
import os
from pathlib import Path
from functools import lru_cache

# Project Root Directory (项目根目录)
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    """App settings"""
    app_name: str = "PDFReader"
    app_version: str = "2.0"
    debug: bool = True
    persistence_backend: str = "sqlite"
    
    # CORS配置 - 支持前端开发环境
    cors_origins: list[str] = [
        "http://localhost:5173", 
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]
    
    # Directories (默认放在 backend 目录下，避免污染项目根目录)
    processed_documents_dir: str = str(BASE_DIR / "backend" / "processed_documents")
    upload_dir: str = str(BASE_DIR / "backend" / "uploads")
    sessions_dir: str = str(BASE_DIR / "backend" / "data" / "sessions")
    logs_dir: str = str(BASE_DIR / "backend" / "logs")  # 新增日志目录
    
    # Database
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'backend' / 'data' / 'pdfreader.db'}"
    
    # Logging配置
    log_level: str = "INFO"
    log_max_entries: int = 10000  # 数据库最大存储日志条数
    log_retention_days: int = 7   # 日志文件保留天数
    
    # 模型配置
    default_temperature: float = 0.7
    default_max_tokens: int = 2000
    
    # 使用Pydantic v2配置
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        case_sensitive=True,
        extra='ignore'  # 忽略额外的环境变量
    )

@lru_cache()
def get_settings():
    return Settings()