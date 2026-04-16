"""
CloudWhisper · 云心私语
Configuration management using Pydantic Settings.
Supports .env files and environment variables.
"""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─────────────────────────────────────────────
    # Application
    # ─────────────────────────────────────────────
    app_name: str = "CloudWhisper"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # ─────────────────────────────────────────────
    # LLM Providers — Multi-model routing
    # Set one of these API keys to enable a provider
    # ─────────────────────────────────────────────
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    anthropic_api_key: str | None = None
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    anthropic_model: str = "claude-3-5-haiku-20241022"

    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-chat"

    # Default provider (openai | anthropic | deepseek)
    default_llm_provider: Literal["openai", "anthropic", "deepseek"] = "openai"

    # ─────────────────────────────────────────────
    # Storage
    # ─────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = False  # Set to true if Redis is available

    database_url: str = "sqlite:///./cloudwhisper.db"
    vector_store_enabled: bool = False  # Set to true if Qdrant/Milvus is available
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "cloudwhisper_memories"

    # ─────────────────────────────────────────────
    # Safety & Moderation
    # ─────────────────────────────────────────────
    safety_enabled: bool = True
    crisis_keywords: list[str] = [
        "自杀", "自残", "不想活", "活着没意思", "suicide", "kill myself",
        "结束生命", "一了百了",
    ]
    crisis_response: str = (
        "我真的很在乎你。请记住，你并不孤单。\n"
        "如果你感到无法承受，建议你联系身边信任的人，"
        "或拨打心理援助热线：北京市心理危机干预中心 010-82951332。"
    )

    # ─────────────────────────────────────────────
    # Proactive Messaging
    # ─────────────────────────────────────────────
    proactive_enabled: bool = True
    proactive_max_per_day: int = 5
    proactive_active_hours_start: int = 8   # 8 AM
    proactive_active_hours_end: int = 23     # 11 PM
    proactive_timezone: str = "Asia/Shanghai"

    # ─────────────────────────────────────────────
    # API Server
    # ─────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_cors_origins: list[str] = ["*"]

    # ─────────────────────────────────────────────
    # Memory System
    # ─────────────────────────────────────────────
    memory_short_term_max: int = 50      # Max messages in short-term (current session)
    memory_episodic_days: int = 14       # Keep episodic summaries for N days
    memory_long_term_batch: int = 100    # Batch size for long-term vector storage


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
