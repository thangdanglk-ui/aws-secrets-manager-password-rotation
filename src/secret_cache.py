"""Secret caching client wrapper for AWS Secrets Manager."""

import time
from typing import Any, Dict, Optional

from config import Config


class SecretCacheManager:
    """Manages in-memory caching of database credentials with TTL and invalidation."""

    def __init__(
        self,
        secret_name: str = Config.SECRET_NAME,
        region_name: str = Config.AWS_REGION,
        ttl_seconds: int = Config.SECRET_CACHE_TTL_SECONDS,
    ) -> None:
        self.secret_name = secret_name
        self.region_name = region_name
        self.ttl_seconds = ttl_seconds
        self._cached_secret: Optional[Dict[str, Any]] = None
        self._expires_at: float = 0.0

    def is_cache_valid(self) -> bool:
        """Return True if a cached secret exists and has not expired."""
        return self._cached_secret is not None and time.monotonic() < self._expires_at

    def get_secret(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Return secret dict from cache or fetch from AWS Secrets Manager.

        TODO (Week 2): Integrate boto3 Secrets Manager client / aws-secretsmanager-caching
        using EC2 LabInstanceProfile credentials.
        """
        if not force_refresh and self.is_cache_valid():
            return self._cached_secret  # type: ignore[return-value]

        raise NotImplementedError(
            "Week 2: Implement Secrets Manager GetSecretValue fetch and cache update."
        )

    def invalidate(self) -> None:
        """Clear the cached secret so the next read fetches AWSCURRENT."""
        self._cached_secret = None
        self._expires_at = 0.0
