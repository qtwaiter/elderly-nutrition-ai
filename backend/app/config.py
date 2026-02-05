"""
应用配置管理
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""

    # 应用基础配置
    APP_NAME: str = "AI养老食堂菜谱营养风险评估系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=False, env="DEBUG")
    
    # 安全配置
    SECRET_KEY: str = Field(default="change-me-in-production-secret-key-2025", env="SECRET_KEY")

    # 服务器配置
    HOST: str = Field(default="0.0.0.0", env="HOST")
    PORT: int = Field(default=8000, env="PORT")

    # 数据目录 - 使用相对路径支持跨平台
    DATA_DIR: str = Field(default="data", env="DATA_DIR")
    UPLOAD_DIR: str = Field(default="data/uploads", env="UPLOAD_DIR")
    OUTPUT_DIR: str = Field(default="data/outputs", env="OUTPUT_DIR")

    # 数据库配置
    DATABASE_URL: str = Field(default="sqlite:///app.db", env="DATABASE_URL")

    # 默认大模型配置
    DEFAULT_LLM_PROVIDER: str = Field(default="deepseek", env="DEFAULT_LLM_PROVIDER")
    DEFAULT_LLM_API_KEY: Optional[str] = Field(default=None, env="DEFAULT_LLM_API_KEY")
    DEFAULT_LLM_MODEL: str = Field(default="deepseek-chat", env="DEFAULT_LLM_MODEL")
    DEFAULT_LLM_BASE_URL: Optional[str] = Field(default=None, env="DEFAULT_LLM_BASE_URL")

    # 内置大模型配置模板
    BUILTIN_PROVIDERS: dict = {
        "deepseek": {
            "name": "DeepSeek",
            "base_url": "https://api.deepseek.com/v1",
            "models": ["deepseek-chat", "deepseek-coder"],
            "default_model": "deepseek-chat"
        },
        "kimi": {
            "name": "Kimi (Moonshot)",
            "base_url": "https://api.moonshot.cn/v1",
            "models": ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k"],
            "default_model": "moonshot-v1-32k"
        },
        "qwen": {
            "name": "通义千问 (Qwen)",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "models": ["qwen-turbo", "qwen-plus", "qwen-max"],
            "default_model": "qwen-turbo"
        },
        "openai": {
            "name": "OpenAI",
            "base_url": "https://api.openai.com/v1",
            "models": ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"],
            "default_model": "gpt-3.5-turbo"
        },
        "custom": {
            "name": "自定义",
            "base_url": "",
            "models": [],
            "default_model": ""
        }
    }

    # CORS配置
    CORS_ORIGINS: List[str] = ["*"]

    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: List[str] = [".xlsx", ".xls", ".docx", ".md", ".txt"]

    class Config:
        env_file = ".env"
        case_sensitive = True


# 全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例"""
    return settings
