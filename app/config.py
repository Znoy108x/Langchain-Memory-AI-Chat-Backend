from pydantic_settings import BaseSettings
from functools import lru_cache
import os

class Settings(BaseSettings):
    # OpenAI Configuration
    OPENAI_API_KEY: str = ""
    # MongoDB Configuration
    MONGO_URI: str = ""
    MONGO_DB: str = ""
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379/0"  # Default Redis URL
    # LLM Configuration
    LLM_MODEL: str = ""
    LLM_TEMPERATURE: float = 0.4
    MAX_TOKEN_LIMIT: int = 1000
    SYSTEM_PROMPT: str = "You are a helpful AI assistant. Be concise and helpful in your responses."
    # Application Configuration
    LATEST_MESSAGE_SIZE: int = 15
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: list = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        
@lru_cache
def get_settings():
    return Settings()