"""Thread-safe secret caching client wrapper for AWS Secrets Manager."""

import json
import logging
import threading
import time
from typing import Any, Dict, Optional

import boto3

from config import Config

logger = logging.getLogger(__name__)


class SecretCacheManager:
    """Caches database credentials in memory with TTL and rotation invalidation."""

    def __init__(
        self,
        secret_name: str = Config.SECRET_NAME,
        region_name: str = Config.AWS_REGION,
        ttl_seconds: int = Config.SECRET_CACHE_TTL_SECONDS,
        secrets_client: Optional[Any] = None,
    ) -> None:
        self.secret_name = secret_name
        self.region_name = region_name
        self.ttl_seconds = ttl_seconds
        self._client = secrets_client
        self._lock = threading.RLock()
        self._cached_secret: Optional[Dict[str, Any]] = None
        self._expires_at: float = 0.0
        self._last_fetched_at: Optional[float] = None
        self.cache_hits: int = 0
        self.cache_misses: int = 0
        self.refreshes: int = 0

    def _get_client(self) -> Any:
        if self._client is None:
            # Uses EC2 LabInstanceProfile via IMDSv2 when running on AWS EC2.
            self._client = boto3.client("secretsmanager", region_name=self.region_name)
        return self._client

    def is_cache_valid(self) -> bool:
        """Return True if a cached secret exists and has not expired."""
        with self._lock:
            return self._cached_secret is not None and time.monotonic() < self._expires_at

    def get_secret(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Return parsed secret dict from cache or fetch AWSCURRENT from Secrets Manager."""
        with self._lock:
            if not force_refresh and self._cached_secret is not None and time.monotonic() < self._expires_at:
                self.cache_hits += 1
                return dict(self._cached_secret)

            self.cache_misses += 1
            if force_refresh:
                self.refreshes += 1

            logger.info("Fetching secret '%s' from AWS Secrets Manager (region=%s)", self.secret_name, self.region_name)
            response = self._get_client().get_secret_value(SecretId=self.secret_name)
            secret_string = response.get("SecretString")
            if not secret_string:
                raise ValueError(f"Secret '{self.secret_name}' has empty SecretString")

            parsed = json.loads(secret_string)
            now = time.monotonic()
            self._cached_secret = parsed
            self._expires_at = now + self.ttl_seconds
            self._last_fetched_at = time.time()
            return dict(parsed)

    def invalidate(self) -> None:
        """Clear the cached secret so the next read fetches AWSCURRENT."""
        with self._lock:
            logger.info("Invalidating cached secret '%s'", self.secret_name)
            self._cached_secret = None
            self._expires_at = 0.0

    def get_stats(self) -> Dict[str, Any]:
        """Return non-sensitive cache metadata and hit/miss counters."""
        with self._lock:
            return {
                "secret_name": self.secret_name,
                "region_name": self.region_name,
                "ttl_seconds": self.ttl_seconds,
                "cache_valid": self.is_cache_valid(),
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "refreshes": self.refreshes,
                "last_fetched_at": self._last_fetched_at,
            }
