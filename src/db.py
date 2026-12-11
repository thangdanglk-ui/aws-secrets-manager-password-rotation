"""Database connection helper with rotation-aware cache invalidation."""

from typing import Any

from secret_cache import SecretCacheManager


def get_db_connection(cache_manager: SecretCacheManager) -> Any:
    """Open a MySQL connection using cached credentials, retrying once on auth error.

    TODO (Week 2):
    1. Fetch credentials via cache_manager.get_secret().
    2. Connect to Amazon RDS MySQL (port 3306) using PyMySQL.
    3. On MySQL error 1045 (Access denied after rotation), call
       cache_manager.invalidate(), fetch fresh AWSCURRENT credentials, and retry once.
    """
    raise NotImplementedError(
        "Week 2: Implement PyMySQL connection with rotation-aware retry."
    )
