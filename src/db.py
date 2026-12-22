"""Amazon RDS MySQL client with rotation-aware cache invalidation, backoff retry, and CRUD."""

import logging
import time
from typing import Any, Callable, Dict, List, Optional, TypeVar

import pymysql
from pymysql.cursors import DictCursor

from cloudwatch_logger import CloudWatchStructuredLogger
from config import Config
from secret_cache import SecretCacheManager

logger = logging.getLogger(__name__)
T = TypeVar("T")

MYSQL_ACCESS_DENIED_ERROR = 1045


class DatabaseClient:
    """Executes RDS MySQL queries using cached secrets and retries with backoff on 1045."""

    def __init__(
        self,
        cache_manager: SecretCacheManager,
        connector: Optional[Callable[..., Any]] = None,
        max_attempts: int = Config.DB_RETRY_MAX_ATTEMPTS,
        backoff_seconds: float = Config.DB_RETRY_BACKOFF_SECONDS,
        sleep_fn: Optional[Callable[[float], None]] = None,
        cw_logger: Optional[CloudWatchStructuredLogger] = None,
    ) -> None:
        self.cache_manager = cache_manager
        self._connector = connector or pymysql.connect
        self.max_attempts = max(1, max_attempts)
        self.backoff_seconds = max(0.0, backoff_seconds)
        self._sleep = sleep_fn or time.sleep
        self._cw_logger = cw_logger or CloudWatchStructuredLogger()

    def _open_connection(self, creds: Dict[str, Any]) -> Any:
        return self._connector(
            host=creds["host"],
            port=int(creds.get("port", Config.DB_DEFAULT_PORT)),
            user=creds["username"],
            password=creds["password"],
            database=creds.get("dbname", Config.DB_DEFAULT_NAME),
            connect_timeout=Config.DB_CONNECT_TIMEOUT,
            cursorclass=DictCursor,
            autocommit=False,
        )

    @staticmethod
    def _is_auth_error(exc: Exception) -> bool:
        return (
            isinstance(exc, pymysql.err.OperationalError)
            and bool(exc.args)
            and exc.args[0] == MYSQL_ACCESS_DENIED_ERROR
        )

    def execute_with_retry(self, operation: Callable[[Any], T]) -> T:
        """Run a DB operation; on MySQL 1045, invalidate cache, wait with backoff, and retry."""
        last_error: Optional[Exception] = None
        for attempt in range(self.max_attempts):
            creds = self.cache_manager.get_secret(force_refresh=False)
            conn = None
            try:
                conn = self._open_connection(creds)
                result = operation(conn)
                conn.commit()
                return result
            except Exception as exc:
                if conn is not None:
                    try:
                        conn.rollback()
                    except Exception:
                        pass

                has_more_attempts = attempt + 1 < self.max_attempts
                if has_more_attempts and self._is_auth_error(exc):
                    delay = self.backoff_seconds * (2 ** attempt)
                    structured = self._cw_logger.emit(
                        "APP_MYSQL_1045_RETRY",
                        {
                            "error_code": MYSQL_ACCESS_DENIED_ERROR,
                            "attempt": attempt + 1,
                            "max_attempts": self.max_attempts,
                            "backoff_seconds": delay,
                            "secret_name": self.cache_manager.secret_name,
                        },
                    )
                    logger.warning(
                        "%s | MySQL error 1045 (Access denied) on attempt %d/%d; "
                        "invalidating secret cache, backing off %.2fs, and retrying with AWSCURRENT.",
                        structured,
                        attempt + 1,
                        self.max_attempts,
                        delay,
                    )
                    if delay > 0:
                        self._sleep(delay)
                    self.cache_manager.invalidate()
                    last_error = exc
                    continue

                if self._is_auth_error(exc):
                    structured = self._cw_logger.emit(
                        "APP_MYSQL_1045_EXHAUSTED",
                        {
                            "error_code": MYSQL_ACCESS_DENIED_ERROR,
                            "max_attempts": self.max_attempts,
                            "secret_name": self.cache_manager.secret_name,
                        },
                    )
                    logger.error(
                        "%s | MySQL error 1045 persisted after %d attempts; aborting.",
                        structured,
                        self.max_attempts,
                    )
                raise
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        assert last_error is not None
        raise last_error

    def health_check(self) -> Dict[str, Any]:
        """Run a lightweight query to verify RDS connectivity."""

        def _op(conn: Any) -> Dict[str, Any]:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1 AS ok, VERSION() AS mysql_version")
                return dict(cursor.fetchone())

        return self.execute_with_retry(_op)

    def init_schema(self) -> None:
        """Create the sample items table if it does not exist."""

        def _op(conn: Any) -> None:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS items (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        name VARCHAR(120) NOT NULL,
                        description TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                    )
                    """
                )

        self.execute_with_retry(_op)

    def list_items(self) -> List[Dict[str, Any]]:
        """Return all items ordered by id descending."""

        def _op(conn: Any) -> List[Dict[str, Any]]:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, name, description, created_at, updated_at FROM items ORDER BY id DESC"
                )
                return list(cursor.fetchall())

        return self.execute_with_retry(_op)

    def get_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        """Return a single item by id, or None if not found."""

        def _op(conn: Any) -> Optional[Dict[str, Any]]:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, name, description, created_at, updated_at FROM items WHERE id = %s",
                    (item_id,),
                )
                row = cursor.fetchone()
                return dict(row) if row else None

        return self.execute_with_retry(_op)

    def create_item(self, name: str, description: str = "") -> Dict[str, Any]:
        """Insert a new item and return the created record."""

        def _op(conn: Any) -> Dict[str, Any]:
            with conn.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO items (name, description) VALUES (%s, %s)",
                    (name, description),
                )
                new_id = cursor.lastrowid
                cursor.execute(
                    "SELECT id, name, description, created_at, updated_at FROM items WHERE id = %s",
                    (new_id,),
                )
                return dict(cursor.fetchone())

        return self.execute_with_retry(_op)

    def update_item(self, item_id: int, name: str, description: str = "") -> Optional[Dict[str, Any]]:
        """Update an existing item and return it, or None if not found."""

        def _op(conn: Any) -> Optional[Dict[str, Any]]:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE items SET name = %s, description = %s WHERE id = %s",
                    (name, description, item_id),
                )
                if cursor.rowcount == 0:
                    return None
                cursor.execute(
                    "SELECT id, name, description, created_at, updated_at FROM items WHERE id = %s",
                    (item_id,),
                )
                row = cursor.fetchone()
                return dict(row) if row else None

        return self.execute_with_retry(_op)

    def delete_item(self, item_id: int) -> bool:
        """Delete an item by id; return True if a row was deleted."""

        def _op(conn: Any) -> bool:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM items WHERE id = %s", (item_id,))
                return cursor.rowcount > 0

        return self.execute_with_retry(_op)
