"""
src/storage/redis_cache.py — Redis cache for short-term memory
Optional: provides fast in-memory caching for session data.
"""

import json
import logging
from typing import Any

import redis.asyncio as redis

from src.config import get_settings

logger = logging.getLogger(__name__)


class RedisCache:
    """
    Async Redis cache for CloudWhisper session data.
    Falls back gracefully when Redis is unavailable.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self._client: redis.Redis | None = None
        self._connected = False

    async def connect(self) -> bool:
        """Connect to Redis. Returns True if successful."""
        if not self.settings.redis_enabled:
            logger.info("Redis is disabled in settings")
            return False
        try:
            self._client = redis.from_url(self.settings.redis_url, decode_responses=True)
            await self._client.ping()
            self._connected = True
            logger.info("Connected to Redis")
            return True
        except Exception as e:
            logger.warning(f"Redis connection failed: {e} — continuing without cache")
            self._connected = False
            return False

    async def get(self, key: str) -> Any | None:
        """Get a value from cache."""
        if not self._connected or not self._client:
            return None
        try:
            val = await self._client.get(key)
            if val:
                return json.loads(val)
        except Exception as e:
            logger.error(f"Redis get error: {e}")
        return None

    async def set(
        self, key: str, value: Any, ttl: int = 3600
    ) -> bool:
        """Set a value in cache with TTL (default: 1 hour)."""
        if not self._connected or not self._client:
            return False
        try:
            await self._client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.error(f"Redis set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete a key from cache."""
        if not self._connected or not self._client:
            return False
        try:
            await self._client.delete(key)
            return True
        except Exception:
            return False

    async def close(self) -> None:
        """Close Redis connection."""
        if self._client:
            await self._client.close()
