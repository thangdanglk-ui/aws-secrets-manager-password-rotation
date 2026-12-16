"""Amazon RDS MySQL client with rotation-aware cache invalidation and CRUD."""

import logging
from typing import Any, Callable, Dict, List, Optional, TypeVar

import pymysql
from pymysql.cursors import DictCursor

from config import Config
from secret_cache import SecretCacheManager

logger = logging.getLogger(__name__)
T = TypeVar("T")

MYSQL_ACCESS_DENIED_ERROR = 1045


class DatabaseClient:
    """Executes RDS MySQL queries using cached secrets and retries once on rotation."""

    def __init__(
        self,
        cache_manager: SecretCacheManager,
        connector: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.cache_manager = cache_manager
        self._connector = connector or pymysql.connect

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
        """Run a DB operation; on MySQL 1045, invalidate cache, refresh secret, and retry once."""
        last_error: Optional[Exception] = None
        for attempt in range(2):
            creds = self.cache_manager.get_secret(force_refresh=(attempt == 1))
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
                if attempt == 0 and self._is_auth_error(exc):
                    logger.warning(
                        "MySQL error 1045 (Access denied) detected; invalidating secret cache and retrying once."
                    )
                    self.cache_manager.invalidate()
                    last_error = exc
                    continue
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
