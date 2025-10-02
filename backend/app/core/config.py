"""
Configuration management for the Intelligent Proxy Rotator.
"""

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import BaseSettings, Field, validator


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # API Configuration
    API_HOST: str = Field(default="0.0.0.0", env="API_HOST")
    API_PORT: int = Field(default=8000, env="API_PORT")
    API_WORKERS: int = Field(default=1, env="API_WORKERS")
    
    # Proxy Pool Configuration
    MAX_POOL_SIZE: int = Field(default=1000, env="MAX_POOL_SIZE")
    MAX_CONCURRENT_CHECKS: int = Field(default=50, env="MAX_CONCURRENT_CHECKS")
    HEALTH_CHECK_INTERVAL: int = Field(default=30, env="HEALTH_CHECK_INTERVAL")
    PROXY_TIMEOUT: int = Field(default=10, env="PROXY_TIMEOUT")
    
    # Ban Detection Configuration
    BAN_DETECTION_THRESHOLD: float = Field(default=0.7, env="BAN_DETECTION_THRESHOLD")
    MAX_CONSECUTIVE_FAILURES: int = Field(default=5, env="MAX_CONSECUTIVE_FAILURES")
    CIRCUIT_BREAKER_THRESHOLD: int = Field(default=10, env="CIRCUIT_BREAKER_THRESHOLD")
    
    # Security Configuration
    API_KEY_HEADER: str = Field(default="X-API-Key", env="API_KEY_HEADER")
    ALLOWED_API_KEYS: List[str] = Field(default_factory=list, env="ALLOWED_API_KEYS")
    RATE_LIMIT_REQUESTS: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    RATE_LIMIT_WINDOW: int = Field(default=60, env="RATE_LIMIT_WINDOW")
    
    # Redis Configuration (for caching and rate limiting)
    REDIS_URL: Optional[str] = Field(default=None, env="REDIS_URL")
    REDIS_HOST: str = Field(default="localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(default=6379, env="REDIS_PORT")
    REDIS_DB: int = Field(default=0, env="REDIS_DB")
    REDIS_PASSWORD: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    
    # Database Configuration
    DATABASE_URL: Optional[str] = Field(default=None, env="DATABASE_URL")
    
    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = Field(default="json", env="LOG_FORMAT")
    
    # Monitoring Configuration
    ENABLE_METRICS: bool = Field(default=True, env="ENABLE_METRICS")
    METRICS_PORT: int = Field(default=9090, env="METRICS_PORT")
    
    # Test URLs for health checking
    TEST_URLS: List[str] = Field(
        default=[
            "https://httpbin.org/ip",
            "https://httpbin.org/headers",
            "https://www.google.com",
            "https://api.github.com"
        ],
        env="TEST_URLS"
    )
    
    # User agents for health checking
    USER_AGENTS: List[str] = Field(
        default=[
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        ],
        env="USER_AGENTS"
    )
    
    @validator('ALLOWED_API_KEYS', pre=True)
    def parse_api_keys(cls, v):
        """Parse API keys from environment variable."""
        if isinstance(v, str):
            return [key.strip() for key in v.split(',') if key.strip()]
        return v
    
    @validator('TEST_URLS', pre=True)
    def parse_test_urls(cls, v):
        """Parse test URLs from environment variable."""
        if isinstance(v, str):
            return [url.strip() for url in v.split(',') if url.strip()]
        return v
    
    @validator('USER_AGENTS', pre=True)
    def parse_user_agents(cls, v):
        """Parse user agents from environment variable."""
        if isinstance(v, str):
            return [ua.strip() for ua in v.split('|') if ua.strip()]
        return v
    
    @property
    def redis_url_computed(self) -> str:
        """Compute Redis URL from individual components if not provided."""
        if self.REDIS_URL:
            return self.REDIS_URL
        
        auth = ""
        if self.REDIS_PASSWORD:
            auth = f":{self.REDIS_PASSWORD}@"
        
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()