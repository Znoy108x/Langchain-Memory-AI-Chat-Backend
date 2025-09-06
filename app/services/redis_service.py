import redis
import json
import logging
from typing import Any, Optional, Union, Dict, List
from ..config import get_settings

logger = logging.getLogger(__name__)

class RedisService:
    """Centralized Redis service for connection management and common operations."""
    _instance = None
    _client = None
    _settings = None
    
    def __new__(cls):
        """Singleton pattern to ensure single Redis connection."""
        if cls._instance is None:
            cls._instance = super(RedisService, cls).__new__(cls)
            cls._settings = get_settings()
            cls._client = cls._initialize_connection()
        return cls._instance
    
    @classmethod
    def _initialize_connection(cls) -> Optional[redis.Redis]:
        """Initialize Redis connection with error handling."""
        try:
            client = redis.from_url(
                cls._settings.REDIS_URL, 
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            client.ping()
            logger.info("Successfully connected to Redis")
            return client
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            return None
    
    @property
    def client(self) -> Optional[redis.Redis]:
        """Get Redis client instance."""
        return self._client
    
    @property
    def is_connected(self) -> bool:
        """Check if Redis is connected."""
        if not self._client:
            return False
        try:
            self._client.ping()
            return True
        except Exception:
            return False
    
    def get(self, key: str) -> Optional[str]:
        """Get value by key."""
        if not self.is_connected:
            logger.warning("Redis not connected, cannot get key")
            return None
        
        try:
            return self._client.get(key)
        except Exception as e:
            logger.error(f"Error getting key {key}: {e}")
            return None
    
    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        """Set key-value pair with optional expiration."""
        if not self.is_connected:
            logger.warning("Redis not connected, cannot set key")
            return False
        
        try:
            return self._client.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"Error setting key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key."""
        if not self.is_connected:
            logger.warning("Redis not connected, cannot delete key")
            return False
        
        try:
            return bool(self._client.delete(key))
        except Exception as e:
            logger.error(f"Error deleting key {key}: {e}")
            return False
redis_service = RedisService()