"""
Application configuration.

Uses environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Application configuration"""
    
    # Flask settings
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 5000
    
    # API settings
    API_PREFIX: str = "/api"
    
    # Exchange settings
    DEFAULT_EXCHANGE: str = "binance"
    REQUEST_TIMEOUT: int = 30  # seconds
    
    # Rate limiting (for future use)
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Caching (for future use with Redis/database)
    CACHE_ENABLED: bool = False
    CACHE_TTL: int = 60  # seconds
    
    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables"""
        return cls(
            DEBUG=os.getenv("FLASK_DEBUG", "true").lower() == "true",
            HOST=os.getenv("FLASK_HOST", "0.0.0.0"),
            PORT=int(os.getenv("FLASK_PORT", "5000")),
            API_PREFIX=os.getenv("API_PREFIX", "/api"),
            DEFAULT_EXCHANGE=os.getenv("DEFAULT_EXCHANGE", "binance"),
            REQUEST_TIMEOUT=int(os.getenv("REQUEST_TIMEOUT", "30")),
        )


# Global config instance
config = Config.from_env()
