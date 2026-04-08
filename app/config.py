# app/config.py
# Konfigurasi sistem menggunakan pydantic-settings
"""
Modul Configuration
===================
Menguruskan semua configuration settings daripada environment variables.
Menggunakan pydantic-settings untuk validation dan type safety.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """
    Kelas Settings untuk menguruskan konfigurasi aplikasi.
    Nilai boleh di-override melalui environment variables atau .env file.
    """
    
    # Application Settings
    app_name: str = Field(default="API Threat Detection System", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=True, alias="DEBUG")
    
    # Server Settings
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    
    # Telegram Settings
    telegram_bot_token: str = Field(
        default="your_bot_token_here",
        alias="TELEGRAM_BOT_TOKEN"
    )
    telegram_chat_id: str = Field(
        default="your_chat_id_here",
        alias="TELEGRAM_CHAT_ID"
    )
    
    # Detection Settings
    anomaly_threshold: float = Field(default=-0.5, alias="ANOMALY_THRESHOLD")
    model_path: str = Field(default="data/models/isolation_forest.joblib", alias="MODEL_PATH")
    
    # Log Settings
    log_storage_path: str = Field(default="data/logs", alias="LOG_STORAGE_PATH")
    max_log_entries: int = Field(default=10000, alias="MAX_LOG_ENTRIES")
    
    # Database Settings (MySQL)
    database_url: str = Field(
        default="mysql+pymysql://root:password@localhost:3306/atds_db",
        alias="DATABASE_URL"
    )
    
    # JWT Settings
    secret_key: str = Field(
        default="your-super-secret-key-change-in-production-make-it-long-and-random",
        alias="SECRET_KEY"
    )
    access_token_expire_minutes: int = Field(default=1440, alias="ACCESS_TOKEN_EXPIRE_MINUTES")  # 24 hours
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
        "protected_namespaces": ()  # Allow 'model_' prefix in field names
    }


@lru_cache()
def get_settings() -> Settings:
    """
    Mendapatkan settings instance dengan caching.
    Menggunakan lru_cache untuk elak reload settings setiap kali.
    """
    return Settings()


# Export settings instance untuk mudah digunakan
settings = get_settings()
