"""End-to-end test suite for all 5 Flask endpoint groups (/health, /db-check, /init-db, /cache/invalidate, /items).

Usage:
  1. Automated unit/integration suite (local or CI, no AWS required):
       python -m unittest discover -s src/tests -v
  2. Live E2E test on EC2 against real AWS Secrets Manager + RDS MySQL (single terminal):
       cd src && python3 tests/test_e2e_endpoints.py --spawn-server
  3. Live E2E test against an already-running Flask process:
       cd src && python3 tests/test_e2e_endpoints.py --base-url http://127.0.0.1:8080
"""

import argparse
import json
import logging
import os
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

from werkzeug.serving import make_server

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from db import DatabaseClient
from secret_cache import SecretCacheManager

logger = logging.getLogger("e2e_endpoints")


class StatefulFakeCursor:
    """In-memory MySQL cursor supporting schema init, health check, and items CRUD."""

    def __init__(self, store: Dict[str, Any]) -> None:
        self._store = store
        self._last_rows: List[Dict[str, Any]] = []
        self.rowcount: int = 0
        self.lastrowid: int = 0

    def __enter__(self) -> "StatefulFakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, sql: str, params: Optional[Tuple[Any, ...]] = None) -> int:
        normalized = " ".join(sql.strip().split()).upper()
        items: Dict[int, Dict[str, Any]] = self._store.setdefault("items", {})

        if normalized.startswith("SELECT 1 AS OK"):
            self._last_rows = [{"ok": 1, "mysql_version": "8.0.46-fake-e2e"}]
            self.rowcount = 1
        elif normalized.startswith("CREATE TABLE IF NOT EXISTS ITEMS"):
            self._store["initialized"] = True
            self._last_rows = []
            self.rowcount = 0
        elif normalized.startswith("INSERT INTO ITEMS"):
            assert params is not None
            next_id = self._store.get("next_id", 1)
            self._store["next_id"] = next_id + 1
            record = {
                "id": next_id,
                "name": params[0],
                "description": params[1],
                "created_at": "2026-12-22T00:00:00Z",
                "updated_at": "2026-12-22T00:00:00Z",
            }
            items[next_id] = record
            self.lastrowid = next_id
            self.rowcount = 1
            self._last_rows = []
        elif normalized.startswith("SELECT ID, NAME, DESCRIPTION") and "WHERE ID = %S" in normalized:
            assert params is not None
            item_id = int(params[0])
            rec = items.get(item_id)
            self._last_rows = [dict(rec)] if rec else []
            self.rowcount = len(self._last_rows)
        elif normalized.startswith("SELECT ID, NAME, DESCRIPTION") and "ORDER BY ID DESC" in normalized:
            ordered = [dict(items[k]) for k in sorted(items.keys(), reverse=True)]
            self._last_rows = ordered
            self.rowcount = len(ordered)
        elif normalized.startswith("UPDATE ITEMS SET"):
            assert params is not None
            name, description, item_id = params[0], params[1], int(params[2])
            if item_id in items:
                items[item_id]["name"] = name
                items[item_id]["description"] = description
                items[item_id]["updated_at"] = "2026-12-22T00:01:00Z"
                self.rowcount = 1
            else:
                self.rowcount = 0
            self._last_rows = []
        elif normalized.startswith("DELETE FROM ITEMS WHERE ID = %S"):
            assert params is not None
            item_id = int(params[0])
            if item_id in items:
                del items[item_id]
                self.rowcount = 1
            else:
                self.rowcount = 0
            self._last_rows = []
        else:
            raise AssertionError(f"Unexpected SQL in fake cursor: {sql}")

        return self.rowcount

    def fetchone(self) -> Optional[Dict[str, Any]]:
        return self._last_rows[0] if self._last_rows else None

    def fetchall(self) -> List[Dict[str, Any]]:
        return list(self._last_rows)


class StatefulFakeConnection:
    """In-memory connection wrapper around a shared store."""

    def __init__(self, store: Dict[str, Any]) -> None:
        self._store = store

    def cursor(self) -> StatefulFakeCursor:
        return StatefulFakeCursor(self._store)

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        pass


class E2EFakeSecretsClient:
    """Secrets Manager mock compatible with aws-secretsmanager-caching."""

    def __init__(self, password: str = "e2e-pass-v1") -> None:
        self.password = password
        self.describe_calls = 0
        self.get_value_calls = 0

    def describe_secret(self, SecretId: str, **_kwargs) -> Dict[str, Any]:
        self.describe_calls += 1
        vid = f"v-{self.get_value_calls + 1}"
        return {
            "ARN": f"arn:aws:secretsmanager:us-east-1:224981522404:secret:{SecretId}",
            "Name": SecretId,
            "VersionIdsToStages": {vid: ["AWSCURRENT"]},
        }

    def get_secret_value(
        self, SecretId: str, VersionId: str = "v-1", VersionStage: str = "AWSCURRENT", **_kwargs
    ) -> Dict[str, Any]:
        self.get_value_calls += 1
        payload = {
            "username": "admin",
            "password": self.password,
            "host": "rds.internal.local",
            "port": 3306,
            "dbname": "appdb",
        }
        return {
            "ARN": f"arn:aws:secretsmanager:us-east-1:224981522404:secret:{SecretId}",
            "Name": SecretId,
            "VersionId": VersionId,
            "VersionStages": [VersionStage],
            "SecretString": json.dumps(payload),
        }


def run_e2e_flow(
    request_fn: Callable[[str, str, Optional[Dict[str, Any]]], Tuple[int, Dict[str, Any]]],
    log_output: bool = False,
) -> None:
    """Execute full E2E assertions across all 5 Flask endpoint groups."""

    def _step(label: str, status: int, body: Dict[str, Any]) -> None:
        if log_output:
            logger.info("[PASS] %-32s -> HTTP %d | %s", label, status, json.dumps(body, default=str))

    # 1. GET /health
    code, body = request_fn("GET", "/health", None)
    assert code == 200 and body.get("status") == "ok", f"/health failed: {code} {body}"
    assert "cache" in body and "secret_name" in body["cache"], f"/health missing cache stats: {body}"
    _step("1. GET /health", code, body)

    # 2. POST /init-db
    code, body = request_fn("POST", "/init-db", None)
    assert code == 200 and body.get("status") == "initialized", f"/init-db failed: {code} {body}"
    _step("2. POST /init-db", code, body)

    # 3. GET /db-check
    code, body = request_fn("GET", "/db-check", None)
    assert code == 200 and body.get("status") == "connected", f"/db-check failed: {code} {body}"
    assert body.get("db", {}).get("ok") == 1, f"/db-check unexpected db payload: {body}"
    _step("3. GET /db-check", code, body)

    # 4. POST /cache/invalidate
    code, body = request_fn("POST", "/cache/invalidate", None)
    assert code == 200 and body.get("status") == "invalidated", f"/cache/invalidate failed: {code} {body}"
    assert body.get("cache", {}).get("refreshes", 0) >= 1, f"/cache/invalidate did not refresh: {body}"
    _step("4. POST /cache/invalidate", code, body)

    # 5. /items validation + full CRUD cycle
    code, body = request_fn("POST", "/items", {"name": "   "})
    assert code == 400 and body.get("status") == "bad_request", f"POST /items validation failed: {code} {body}"
    _step("5a. POST /items (400 validation)", code, body)

    code, body = request_fn(
        "POST",
        "/items",
        {"name": "W3-E2E-Item", "description": "Created by test_e2e_endpoints.py"},
    )
    assert code == 201 and "item" in body, f"POST /items create failed: {code} {body}"
    item_id = body["item"]["id"]
    _step(f"5b. POST /items (id={item_id})", code, body)

    code, body = request_fn("GET", "/items", None)
    assert code == 200 and body.get("count", 0) >= 1, f"GET /items list failed: {code} {body}"
    assert any(it["id"] == item_id for it in body["items"]), f"Created item {item_id} missing from list"
    _step("5c. GET /items", code, {"count": body["count"]})

    code, body = request_fn("GET", f"/items/{item_id}", None)
    assert code == 200 and body.get("item", {}).get("name") == "W3-E2E-Item", f"GET /items/{item_id} failed: {code} {body}"
    _step(f"5d. GET /items/{item_id}", code, body)

    code, body = request_fn(
        "PUT",
        f"/items/{item_id}",
        {"name": "W3-E2E-Item-Updated", "description": "Updated in E2E flow"},
    )
    assert code == 200 and body.get("item", {}).get("name") == "W3-E2E-Item-Updated", (
        f"PUT /items/{item_id} failed: {code} {body}"
    )
    _step(f"5e. PUT /items/{item_id}", code, body)

    code, body = request_fn("DELETE", f"/items/{item_id}", None)
    assert code == 200 and body.get("status") == "deleted", f"DELETE /items/{item_id} failed: {code} {body}"
    _step(f"5f. DELETE /items/{item_id}", code, body)

    code, body = request_fn("GET", f"/items/{item_id}", None)
    assert code == 404 and body.get("status") == "not_found", (
        f"GET deleted /items/{item_id} expected 404, got: {code} {body}"
    )
    _step(f"5g. GET /items/{item_id} (404 after delete)", code, body)


class TestEndToEndFlaskEndpoints(unittest.TestCase):
    """Automated E2E test traversing Flask -> DatabaseClient -> SecretCacheManager."""

    def test_full_e2e_across_all_five_endpoint_groups(self) -> None:
        fake_secrets = E2EFakeSecretsClient("w3-secret-pass")
        store: Dict[str, Any] = {}
        cache = SecretCacheManager(
            secret_name="rds-db-credentials-app",
            ttl_seconds=300,
            secrets_client=fake_secrets,
        )
        db = DatabaseClient(
            cache_manager=cache,
            connector=lambda **_kwargs: StatefulFakeConnection(store),
        )
        app = create_app(cache_manager=cache, db_client=db)
        client = app.test_client()

        def _client_requester(
            method: str, path: str, payload: Optional[Dict[str, Any]]
        ) -> Tuple[int, Dict[str, Any]]:
            resp = client.open(path, method=method, json=payload)
            return resp.status_code, resp.get_json()

        run_e2e_flow(_client_requester, log_output=False)
        self.assertTrue(store.get("initialized"))
        self.assertEqual(store.get("items"), {})


def _make_http_requester(
    base_url: str,
) -> Callable[[str, str, Optional[Dict[str, Any]]], Tuple[int, Dict[str, Any]]]:
    base = base_url.rstrip("/")

    def _http_request(
        method: str, path: str, payload: Optional[Dict[str, Any]]
    ) -> Tuple[int, Dict[str, Any]]:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            return err.code, json.loads(raw) if raw else {"error": str(err)}

    return _http_request


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Run end-to-end verification of all 5 Flask endpoint groups on EC2."
    )
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8080",
        help="Target base URL of a running Flask server (default: http://127.0.0.1:8080).",
    )
    parser.add_argument(
        "--spawn-server",
        action="store_true",
        help="Start the Flask server in-process on an ephemeral local port against live AWS Secrets Manager + RDS.",
    )
    args = parser.parse_args()

    server = None
    server_thread = None
    target_url = args.base_url

    try:
        if args.spawn_server:
            app = create_app()
            server = make_server("127.0.0.1", 0, app)
            port = server.server_port
            target_url = f"http://127.0.0.1:{port}"
            server_thread = threading.Thread(target=server.serve_forever, daemon=True)
            server_thread.start()
            time.sleep(0.2)
            logger.info("Spawned live Flask server at %s", target_url)

        logger.info("=== STARTING WEEK 3 E2E FLASK ENDPOINT VERIFICATION (%s) ===", target_url)
        run_e2e_flow(_make_http_requester(target_url), log_output=True)
        logger.info("=== ALL 5 ENDPOINT GROUPS PASSED E2E VERIFICATION ===")
    finally:
        if server is not None:
            server.shutdown()


if __name__ == "__main__":
    main()
