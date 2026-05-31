"""
Configuration settings for Ghana Power Outage Tracker
"""

import os
from typing import List
from pydantic import BaseSettings

class Settings(BaseSettings):
    """Application settings"""

    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./power_tracker.db")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # API
    api_v1_prefix: str = "/api/v1"

    # CORS
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:8000",
    ]

    # Quorum settings
    outage_quorum_threshold: int = int(os.getenv("OUTAGE_QUORUM_THRESHOLD", "5"))
    restore_quorum_threshold: int = int(os.getenv("RESTORE_QUORUM_THRESHOLD", "5"))
    quorum_time_window_minutes: int = int(os.getenv("QUORUM_TIME_WINDOW_MINUTES", "10"))

    # Rate limiting
    rate_limit_requests: int = int(os.getenv("RATE_LIMIT_REQUESTS", "10"))
    rate_limit_window_seconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "300"))

    # Alert settings
    alert_cooldown_minutes: int = int(os.getenv("ALERT_COOLDOWN_MINUTES", "30"))

    # Simulator settings
    simulator_max_reports_per_minute: int = int(os.getenv("SIMULATOR_MAX_REPORTS_PER_MINUTE", "100"))

    # Email settings (for future use)
    smtp_server: str = os.getenv("SMTP_SERVER", "")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")

    # SMS settings (for future use)
    sms_api_key: str = os.getenv("SMS_API_KEY", "")
    sms_api_secret: str = os.getenv("SMS_API_SECRET", "")

    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings()