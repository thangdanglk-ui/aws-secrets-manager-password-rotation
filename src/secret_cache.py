"""Secret caching wrapper built on aws-secretsmanager-caching."""

import json
import logging
import threading
import time
from typing import Any, Dict, Optional

import boto3
from aws_secretsmanager_caching import SecretCache, SecretCacheConfig

from config import Config

logger = logging.getLogger(__name__)


class SecretCacheManager:
    """Reads database credentials via aws-secretsmanager-caching with rotation invalidation."""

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
        self._cache: Optional[SecretCache] = None
        self._has_cached: bool = False
        self._last_fetched_at: Optional[float] = None
        self.total_reads: int = 0
        self.refreshes: int = 0

    def _get_cache(self) -> SecretCache:
        if self._cache is None:
            if self._client is None:
                # Uses EC2 LabInstanceProfile via IMDSv2 when running on AWS EC2.
                self._client = boto3.client("secretsmanager", region_name=self.region_name)
            cache_config = SecretCacheConfig(
                secret_refresh_interval=self.ttl_seconds,
                default_version_stage="AWSCURRENT",
            )
            self._cache = SecretCache(config=cache_config, client=self._client)
        return self._cache

    def is_cache_valid(self) -> bool:
        """Return True if a secret has been loaded into the cache and not invalidated."""
        with self._lock:
            return self._has_cached

    def get_secret(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Return parsed secret dict from aws-secretsmanager-caching (or refresh AWSCURRENT)."""
        with self._lock:
            cache = self._get_cache()
            self.total_reads += 1

            if force_refresh:
                self.refreshes += 1
                logger.info(
                    "Forcing refresh of secret '%s' via aws-secretsmanager-caching",
                    self.secret_name,
                )
                cache.refresh_secret_now(self.secret_name)

            secret_string = cache.get_secret_string(self.secret_name)
            if not secret_string:
                raise ValueError(f"Secret '{self.secret_name}' has empty SecretString")

            self._has_cached = True
            self._last_fetched_at = time.time()
            return dict(json.loads(secret_string))

    def invalidate(self) -> None:
        """Invalidate and immediately refresh the cached secret to fetch AWSCURRENT."""
        with self._lock:
            logger.info("Invalidating cached secret '%s'", self.secret_name)
            self._has_cached = False
            if self._cache is not None:
                self._cache.refresh_secret_now(self.secret_name)
                self._has_cached = True
                self._last_fetched_at = time.time()
                self.refreshes += 1

    def get_stats(self) -> Dict[str, Any]:
        """Return non-sensitive cache metadata and counters."""
        with self._lock:
            return {
                "secret_name": self.secret_name,
                "region_name": self.region_name,
                "ttl_seconds": self.ttl_seconds,
                "cache_valid": self._has_cached,
                "total_reads": self.total_reads,
                "refreshes": self.refreshes,
                "last_fetched_at": self._last_fetched_at,
            }
